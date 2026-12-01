#!/usr/bin/env python3
import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np
from Bio.Data.PDBData import protein_letters_3to1
from Bio.PDB import MMCIFParser, PDBParser
from rdkit import Chem

from src.scorers.common import write_records
from src.scorers.docking import (
    _load_receptor_heavy_atoms,
    check_chemical_validity,
    check_physical_validity,
    read_single_sdf,
    receptor_aligned_heavy_atom_rmsd,
)

ROOT = Path(__file__).resolve().parents[2]


def read_confidence(path: Path) -> dict:
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    return {
        key: data.get(key)
        for key in ("plddt", "ptm", "iptm", "ranking_score", "has_clash", "gpde", "num_recycles")
        if key in data
    }


def ligand_atoms_from_cif(path: Path):
    structure = MMCIFParser(QUIET=True).get_structure("complex", str(path))
    model = next(structure.get_models())
    candidates = []
    for chain in model:
        residues = list(chain.get_residues())
        if not residues:
            continue
        nonstandard = [residue for residue in residues if residue.get_resname().upper() not in protein_letters_3to1]
        if len(nonstandard) == len(residues):
            candidates.append(chain)
    if len(candidates) != 1:
        raise ValueError(f"Expected one ligand chain in {path}, found {len(candidates)}")
    atoms = [atom for atom in candidates[0].get_atoms() if atom.element not in {"H", "D"}]
    if not atoms:
        raise ValueError(f"Ligand chain has no heavy atoms in {path}")
    return atoms


def receptor_ca_from_cif(path: Path):
    structure = MMCIFParser(QUIET=True).get_structure("complex", str(path))
    model = next(structure.get_models())
    chains = {}
    for chain in model:
        residues = [residue for residue in chain.get_residues() if residue.get_resname().upper() in protein_letters_3to1]
        atoms = [atom for residue in residues for atom in residue.get_atoms() if atom.get_id() == "CA"]
        if atoms:
            chains[chain.id] = np.asarray([atom.coord for atom in atoms], dtype=float)
    if not chains:
        raise ValueError(f"No receptor CA atoms found in {path}")
    return chains


def receptor_ca_from_pdb(path: Path):
    structure = PDBParser(QUIET=True).get_structure("receptor", str(path))
    model = next(structure.get_models())
    chains = {}
    for chain in model:
        residues = [residue for residue in chain.get_residues() if residue.get_resname().upper() in protein_letters_3to1]
        atoms = [atom for residue in residues for atom in residue.get_atoms() if atom.get_id() == "CA"]
        if atoms:
            chains[chain.id] = np.asarray([atom.coord for atom in atoms], dtype=float)
    if not chains:
        raise ValueError(f"No receptor CA atoms found in {path}")
    return chains


def matched_receptor_arrays(predicted: dict, reference: dict):
    if set(predicted) == set(reference):
        chain_ids = list(predicted)
    elif len(predicted) == len(reference):
        chain_ids = list(predicted)
        reference = {chain_id: reference[ref_id] for chain_id, ref_id in zip(chain_ids, reference)}
    else:
        raise ValueError(f"Receptor chain count mismatch: {len(predicted)} versus {len(reference)}")
    source = np.concatenate([predicted[chain_id] for chain_id in chain_ids], axis=0)
    target = np.concatenate([reference[chain_id] for chain_id in chain_ids], axis=0)
    return source, target


def fit_transform(source: np.ndarray, target: np.ndarray):
    if source.shape != target.shape:
        raise ValueError(f"Receptor CA shape mismatch: {source.shape} versus {target.shape}")
    source_centered = source - source.mean(axis=0)
    target_centered = target - target.mean(axis=0)
    left, _, right = np.linalg.svd(source_centered.T @ target_centered)
    rotation = left @ right
    if np.linalg.det(rotation) < 0:
        left[:, -1] *= -1
        rotation = left @ right
    translation = target.mean(axis=0) - source.mean(axis=0) @ rotation
    return rotation, translation


def transform_molecule(molecule, rotation: np.ndarray, translation: np.ndarray):
    conformer = molecule.GetConformer()
    coordinates = np.asarray(conformer.GetPositions(), dtype=float)
    transformed = coordinates @ rotation + translation
    for index, position in enumerate(transformed):
        conformer.SetAtomPosition(index, [float(value) for value in position])
    return molecule


def molecule_from_atoms(smiles: str, atoms):
    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None:
        raise ValueError("Invalid ligand SMILES")
    if molecule.GetNumAtoms() != len(atoms):
        raise ValueError(f"Ligand atom count mismatch: {molecule.GetNumAtoms()} versus {len(atoms)}")
    conformer = Chem.Conformer(molecule.GetNumAtoms())
    conformer.Set3D(True)
    for index, atom in enumerate(atoms):
        expected = molecule.GetAtomWithIdx(index).GetSymbol().upper()
        observed = atom.element.upper()
        if expected != observed:
            raise ValueError(f"Ligand atom order mismatch at {index}: {expected} versus {observed}")
        conformer.SetAtomPosition(index, [float(value) for value in atom.coord])
    molecule.RemoveAllConformers()
    molecule.AddConformer(conformer, assignId=True)
    return molecule


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--per-sample-output", required=True)
    parser.add_argument("--predictions-dir", required=True)
    args = parser.parse_args()

    cases = json.loads((ROOT / "datasets/manifests/docking.json").read_text())["cases"]
    failures_path = ROOT / "runs/S5PB-PILOT-001/molence/docking/failures.json"
    failures = json.loads(failures_path.read_text()) if failures_path.exists() else {}
    raw_dir = Path(args.raw_dir)
    predictions_dir = Path(args.predictions_dir)
    predictions_dir.mkdir(parents=True, exist_ok=True)

    case_rows = []
    sample_rows = []
    for case in cases:
        case_id = case["case_id"]
        if case_id in failures:
            failure = failures[case_id]
            if isinstance(failure, dict):
                status = failure.get("status", "failed")
                reason = failure.get("reason", "")
            else:
                status = "oom"
                reason = str(failure)
            case_rows.append({"case_id": case_id, "status": status, "success": False, "error": reason})
            continue
        prediction_dir = raw_dir / case_id / "seed_101" / "predictions"
        cif_files = sorted(prediction_dir.glob(f"{case_id}_sample_*.cif"))
        if not cif_files:
            case_rows.append({"case_id": case_id, "status": "missing_prediction", "success": False})
            continue

        reference = read_single_sdf(ROOT / case["reference_ligand_path"])
        receptor_coordinates = _load_receptor_heavy_atoms(ROOT / case["receptor_path"])
        reference_receptor_ca = receptor_ca_from_pdb(ROOT / case["receptor_path"])
        samples = []
        for cif_path in cif_files:
            match = re.search(r"_sample_(\d+)\.cif$", cif_path.name)
            if not match:
                continue
            sample_index = int(match.group(1))
            confidence_path = prediction_dir / f"{case_id}_summary_confidence_sample_{sample_index}.json"
            confidence = read_confidence(confidence_path)
            try:
                atoms = ligand_atoms_from_cif(cif_path)
                molecule = molecule_from_atoms(case["ligand_smiles"], atoms)
                predicted_receptor = receptor_ca_from_cif(cif_path)
                source_receptor, target_receptor = matched_receptor_arrays(predicted_receptor, reference_receptor_ca)
                rotation, translation = fit_transform(source_receptor, target_receptor)
                molecule = transform_molecule(molecule, rotation, translation)
                chemical_valid, chemical_reasons = check_chemical_validity(molecule, case["ligand_smiles"])
                physical_valid, physical_reasons = check_physical_validity(molecule, receptor_coordinates)
                rmsd, symmetry_matches = receptor_aligned_heavy_atom_rmsd(reference, molecule, receptor_coordinates)
                status = "ok"
                error = None
            except Exception as exc:
                molecule = None
                chemical_valid = False
                physical_valid = False
                rmsd = None
                symmetry_matches = 0
                chemical_reasons = [str(exc)]
                physical_reasons = []
                status = "scoring_error"
                error = str(exc)

            sdf_path = predictions_dir / f"{case_id}_sample_{sample_index}.sdf"
            if molecule is not None:
                writer = Chem.SDWriter(str(sdf_path))
                writer.write(molecule)
                writer.close()
            row = {
                "case_id": case_id,
                "sample_index": sample_index,
                "status": status,
                "heavy_atom_rmsd": rmsd,
                "success": rmsd is not None and rmsd <= 2.0,
                "chemical_valid": chemical_valid,
                "physical_valid": physical_valid,
                "symmetry_match_count": symmetry_matches,
                "atom_count": molecule.GetNumAtoms() if molecule is not None else None,
                "predicted_sdf": str(sdf_path) if molecule is not None else None,
                "error": error,
                "chemical_reasons": "; ".join(chemical_reasons),
                "physical_reasons": "; ".join(physical_reasons),
                **confidence,
            }
            samples.append(row)
            sample_rows.append(row)

        valid_samples = [row for row in samples if row["status"] == "ok"]
        if not valid_samples:
            case_rows.append({"case_id": case_id, "status": "no_valid_samples", "success": False, "n_samples": len(samples)})
            continue

        def rank_key(row):
            if row.get("ranking_score") is not None:
                return float(row["ranking_score"])
            return float(row.get("iptm") or 0.0)

        top_sample = max(valid_samples, key=rank_key)
        best_sample = min(valid_samples, key=lambda row: row["heavy_atom_rmsd"])
        case_rows.append(
            {
                "case_id": case_id,
                "status": "ok",
                "n_samples": len(samples),
                "top_sample": top_sample["sample_index"],
                "heavy_atom_rmsd": top_sample["heavy_atom_rmsd"],
                "success": top_sample["success"],
                "chemical_valid": top_sample["chemical_valid"],
                "physical_valid": top_sample["physical_valid"],
                "plddt": top_sample.get("plddt"),
                "ptm": top_sample.get("ptm"),
                "iptm": top_sample.get("iptm"),
                "ranking_score": top_sample.get("ranking_score"),
                "has_clash": top_sample.get("has_clash"),
                "best_sample": best_sample["sample_index"],
                "best_heavy_atom_rmsd": best_sample["heavy_atom_rmsd"],
                "best_success": best_sample["success"],
                "top_predicted_sdf": top_sample["predicted_sdf"],
            }
        )

    write_records(case_rows, args.output)
    write_records(sample_rows, args.per_sample_output)
    print(json.dumps({"output": args.output, "n_cases": len(case_rows), "n_samples": len(sample_rows)}, indent=2))


if __name__ == "__main__":
    main()
