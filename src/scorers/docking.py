"""Score ligand poses supplied in the manifest receptor coordinate frame.

RMSD is heavy-atom, receptor-aligned, and symmetry-aware. Because predictions
contain ligand SDF files only and the receptor is shared by reference and
prediction, the receptor-to-receptor transform is the identity. The scorer does
not superimpose the predicted ligand on the reference ligand, which would hide
pose errors. RDKit graph automorphisms enumerate symmetry-equivalent atom maps
in that fixed frame.

CLI: python -m src.scorers.docking MANIFEST --predictions-dir DIR --output FILE
Controls: --control native or --control shuffled (with --seed).
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

import numpy as np
from Bio.PDB import MMCIFParser, PDBParser
from rdkit import Chem
from scipy.spatial.distance import cdist
from scipy.spatial.transform import Rotation

from .common import load_json, require_unique_ids, resolve_path, write_records

_MISSING = object()
_DEFAULT_MAX_SYMMETRY_MATCHES = 100_000


def _case_sdf_path(directory: str | Path, case_id: str) -> Path:
    if not case_id or case_id in {".", ".."} or "/" in case_id or "\\" in case_id:
        raise ValueError(f"case_id must be a safe filename component: {case_id!r}")
    return Path(directory) / f"{case_id}.sdf"


def load_manifest(path: str | Path) -> list[dict[str, Any]]:
    data = load_json(path)
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list):
        raise ValueError("Manifest must be an object containing a 'cases' list")
    cases = data["cases"]
    require_unique_ids(cases, "case_id", "case")
    base_dir = Path(path).resolve().parent
    validated: list[dict[str, Any]] = []
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("Each case must be an object")
        case_id = case["case_id"]
        _case_sdf_path(base_dir, case_id)
        smiles = case.get("ligand_smiles")
        if not isinstance(smiles, str) or Chem.MolFromSmiles(smiles) is None:
            raise ValueError(f"Case {case_id!r} has invalid ligand_smiles")
        resolved = {**case}
        for key in ("receptor_path", "reference_ligand_path"):
            value = case.get(key)
            if not isinstance(value, str) or not value:
                raise ValueError(f"Case {case_id!r} must specify {key}")
            file_path = resolve_path(base_dir, value)
            if not file_path.is_file():
                raise FileNotFoundError(f"{key} for case {case_id!r} not found: {file_path}")
            resolved[key] = file_path
        validated.append(resolved)
    return validated


def read_single_sdf(path: str | Path) -> Chem.Mol:
    supplier = Chem.SDMolSupplier(str(path), removeHs=False, sanitize=True)
    molecules = list(supplier)
    if not molecules:
        raise ValueError(f"No molecule found in SDF: {path}")
    if len(molecules) != 1:
        raise ValueError(f"Expected exactly one molecule in SDF, found {len(molecules)}: {path}")
    molecule = molecules[0]
    if molecule is None:
        raise ValueError(f"RDKit could not parse or sanitize SDF: {path}")
    return molecule


def _heavy_molecule(molecule: Chem.Mol) -> Chem.Mol:
    heavy = Chem.RemoveHs(Chem.Mol(molecule))
    if heavy.GetNumAtoms() == 0:
        raise ValueError("Molecule has no heavy atoms")
    if heavy.GetNumConformers() == 0:
        raise ValueError("Molecule has no conformer")
    return heavy


def _chemical_signature(molecule: Chem.Mol) -> str:
    # Chemical graph validation must also work for SMILES-derived references,
    # which have no conformer. Coordinate requirements are checked separately.
    heavy = Chem.RemoveHs(Chem.Mol(molecule))
    if heavy.GetNumAtoms() == 0:
        raise ValueError("Molecule has no heavy atoms")
    return Chem.MolToSmiles(heavy, isomericSmiles=True)


def check_chemical_validity(molecule: Chem.Mol, ligand_smiles: str) -> tuple[bool, list[str]]:
    """Check sanitized graph identity against the manifest ligand, ignoring explicit H."""
    expected = Chem.MolFromSmiles(ligand_smiles)
    if expected is None:
        return False, ["Invalid manifest ligand_smiles"]
    try:
        signature = _chemical_signature(molecule)
        expected_signature = _chemical_signature(expected)
    except (ValueError, RuntimeError) as exc:
        return False, [str(exc)]
    reasons: list[str] = []
    if len(Chem.GetMolFrags(molecule)) != 1:
        reasons.append("Ligand is disconnected")
    if signature != expected_signature:
        reasons.append("Ligand graph does not match ligand_smiles")
    return not reasons, reasons


def _load_receptor_heavy_atoms(path: str | Path) -> np.ndarray:
    parser = MMCIFParser(QUIET=True) if Path(path).suffix.lower() in {".cif", ".mmcif"} else PDBParser(QUIET=True)
    structure = parser.get_structure("receptor", str(path))
    model = next(structure.get_models(), None)
    if model is None:
        raise ValueError(f"Receptor has no models: {path}")
    coordinates = [
        atom.coord
        for atom in model.get_atoms()
        if atom.element not in {"H", "D"} and not atom.get_id().startswith("H")
    ]
    if not coordinates:
        raise ValueError(f"Receptor has no heavy atoms: {path}")
    array = np.asarray(coordinates, dtype=float)
    if not np.isfinite(array).all():
        raise ValueError(f"Receptor has non-finite coordinates: {path}")
    return array


def check_physical_validity(
    molecule: Chem.Mol, receptor_coordinates: np.ndarray | None = None
) -> tuple[bool, list[str]]:
    """Basic finite-coordinate, bond-length, self-clash, and receptor-clash checks."""
    try:
        heavy = _heavy_molecule(molecule)
    except (ValueError, RuntimeError) as exc:
        return False, [str(exc)]
    coordinates = np.asarray(heavy.GetConformer().GetPositions(), dtype=float)
    if not np.isfinite(coordinates).all():
        return False, ["Ligand has non-finite coordinates"]

    reasons: list[str] = []
    periodic_table = Chem.GetPeriodicTable()
    for bond in heavy.GetBonds():
        begin = bond.GetBeginAtom()
        end = bond.GetEndAtom()
        distance = float(np.linalg.norm(coordinates[begin.GetIdx()] - coordinates[end.GetIdx()]))
        radius_sum = periodic_table.GetRcovalent(begin.GetAtomicNum()) + periodic_table.GetRcovalent(
            end.GetAtomicNum()
        )
        if distance < max(0.65, 0.70 * radius_sum) or distance > min(2.6, 1.35 * radius_sum + 0.20):
            reasons.append(f"Implausible bond length {distance:.3f} A for bond {bond.GetIdx()}")
            break

    if not reasons:
        distances = np.linalg.norm(coordinates[:, None, :] - coordinates[None, :, :], axis=2)
        topological = Chem.GetDistanceMatrix(heavy)
        for begin in range(heavy.GetNumAtoms()):
            for end in range(begin + 1, heavy.GetNumAtoms()):
                if topological[begin, end] <= 3:
                    continue
                vdw_sum = periodic_table.GetRvdw(heavy.GetAtomWithIdx(begin).GetAtomicNum()) + periodic_table.GetRvdw(
                    heavy.GetAtomWithIdx(end).GetAtomicNum()
                )
                if distances[begin, end] < max(0.60, 0.55 * vdw_sum):
                    reasons.append(f"Severe internal clash between atoms {begin} and {end}")
                    break
            if reasons:
                break

    if not reasons and receptor_coordinates is not None and len(receptor_coordinates):
        receptor_distances = cdist(coordinates, np.asarray(receptor_coordinates, dtype=float))
        if float(receptor_distances.min()) < 0.50:
            reasons.append("Severe ligand-receptor atom overlap")
    return not reasons, reasons


def receptor_aligned_heavy_atom_rmsd(
    reference_molecule: Chem.Mol,
    predicted_molecule: Chem.Mol,
    receptor_coordinates: np.ndarray | None = None,
    max_symmetry_matches: int = _DEFAULT_MAX_SYMMETRY_MATCHES,
) -> tuple[float, int]:
    """Return fixed-frame RMSD and the number of RDKit symmetry mappings considered.

    Both molecules are expressed in the same receptor frame. Centering both on
    the receptor leaves RMSD unchanged and makes the shared frame explicit.
    """
    if max_symmetry_matches < 1:
        raise ValueError("max_symmetry_matches must be positive")
    reference = _heavy_molecule(reference_molecule)
    predicted = _heavy_molecule(predicted_molecule)
    if reference.GetNumAtoms() != predicted.GetNumAtoms():
        raise ValueError("Reference and predicted heavy-atom counts differ")
    reference_coordinates = np.asarray(reference.GetConformer().GetPositions(), dtype=float)
    predicted_coordinates = np.asarray(predicted.GetConformer().GetPositions(), dtype=float)
    if not np.isfinite(reference_coordinates).all() or not np.isfinite(predicted_coordinates).all():
        raise ValueError("Cannot compute RMSD with non-finite coordinates")
    if receptor_coordinates is not None and len(receptor_coordinates):
        origin = np.asarray(receptor_coordinates, dtype=float).mean(axis=0)
        reference_coordinates = reference_coordinates - origin
        predicted_coordinates = predicted_coordinates - origin

    matches = predicted.GetSubstructMatches(
        reference,
        uniquify=False,
        useChirality=False,
        maxMatches=max_symmetry_matches + 1,
    )
    if not matches:
        raise ValueError("No RDKit heavy-atom graph mapping found")
    if len(matches) > max_symmetry_matches:
        raise ValueError(
            f"Symmetry mapping exceeded {max_symmetry_matches} matches; increase the limit explicitly"
        )
    match_indices = np.asarray(matches, dtype=int)
    squared_distances = np.sum(
        (reference_coordinates[None, :, :] - predicted_coordinates[match_indices]) ** 2, axis=2
    )
    best = float(np.sqrt(np.min(squared_distances.sum(axis=1)) / reference.GetNumAtoms()))
    return best, len(matches)


def shuffle_pose(
    molecule: Chem.Mol,
    rng: np.random.Generator,
    translation_distance: float = 5.0,
) -> Chem.Mol:
    """Rigidly rotate about the ligand centroid, translate, and reorder atoms.

    Internal geometry and chemical validity are preserved while the pose moves
    well beyond the 2 A success threshold, including for symmetric ligands.
    """
    if translation_distance <= 0:
        raise ValueError("translation_distance must be positive")
    shuffled = Chem.Mol(molecule)
    if shuffled.GetNumConformers() == 0:
        raise ValueError("Molecule has no conformer")
    rotation = Rotation.random(random_state=rng).as_matrix()
    for conformer in shuffled.GetConformers():
        coordinates = np.asarray(conformer.GetPositions(), dtype=float)
        if not np.isfinite(coordinates).all():
            raise ValueError("Molecule has non-finite coordinates")
        centroid = coordinates.mean(axis=0)
        coordinates = (coordinates - centroid) @ rotation.T + centroid
        conformer.SetPositions(coordinates)
    direction = rng.normal(size=3)
    if np.linalg.norm(direction) == 0:
        direction = np.asarray([0.0, 0.0, 1.0])
    translation = direction / np.linalg.norm(direction) * translation_distance
    for conformer in shuffled.GetConformers():
        conformer.SetPositions(np.asarray(conformer.GetPositions(), dtype=float) + translation)
    order = rng.permutation(shuffled.GetNumAtoms()).tolist()
    return Chem.RenumberAtoms(shuffled, order)


def create_native_pose_controls(
    cases: list[dict[str, Any]], output_dir: str | Path
) -> dict[str, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for case in cases:
        destination = _case_sdf_path(output_dir, case["case_id"])
        shutil.copyfile(case["reference_ligand_path"], destination)
        paths[case["case_id"]] = destination
    return paths


def create_shuffled_pose_controls(
    cases: list[dict[str, Any]],
    output_dir: str | Path,
    seed: int = 0,
    translation_distance: float = 5.0,
) -> dict[str, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    paths: dict[str, Path] = {}
    for case in cases:
        molecule = read_single_sdf(case["reference_ligand_path"])
        shuffled = shuffle_pose(molecule, rng, translation_distance=translation_distance)
        destination = _case_sdf_path(output_dir, case["case_id"])
        writer = Chem.SDWriter(str(destination))
        try:
            writer.write(shuffled)
        finally:
            writer.close()
        paths[case["case_id"]] = destination
    return paths


def _base_record(case_id: str, control: str) -> dict[str, Any]:
    return {
        "task": "docking",
        "control": control,
        "case_id": case_id,
        "status": "ok",
        "heavy_atom_rmsd": None,
        "success": False,
        "chemical_valid": False,
        "physical_valid": False,
        "symmetry_aware": False,
        "symmetry_match_count": 0,
        "atom_count": None,
        "rmsd_threshold": 2.0,
        "error": None,
    }


def score_cases(
    cases: list[dict[str, Any]],
    pose_paths: Mapping[str, str | Path],
    control: str = "model",
    rmsd_threshold: float = 2.0,
) -> list[dict[str, Any]]:
    if not math.isfinite(rmsd_threshold) or rmsd_threshold <= 0:
        raise ValueError("rmsd_threshold must be a positive finite number")
    records: list[dict[str, Any]] = []
    for case in cases:
        case_id = case["case_id"]
        record = _base_record(case_id, control)
        record["rmsd_threshold"] = rmsd_threshold
        try:
            receptor = _load_receptor_heavy_atoms(case["receptor_path"])
            reference = read_single_sdf(case["reference_ligand_path"])
            reference_chemical, reference_reasons = check_chemical_validity(reference, case["ligand_smiles"])
            reference_physical, reference_physical_reasons = check_physical_validity(reference, receptor)
            if not reference_chemical or not reference_physical:
                record["status"] = "invalid_reference"
                record["error"] = "; ".join(reference_reasons + reference_physical_reasons)
                records.append(record)
                continue
        except (OSError, ValueError, RuntimeError) as exc:
            record["status"] = "invalid_reference"
            record["error"] = str(exc)
            records.append(record)
            continue

        pose_path = pose_paths.get(case_id, _MISSING)
        if pose_path is _MISSING or not Path(pose_path).is_file():
            record["status"] = "missing_prediction"
            record["error"] = "No prediction SDF supplied for case"
            records.append(record)
            continue
        try:
            predicted = read_single_sdf(pose_path)
            record["atom_count"] = _heavy_molecule(predicted).GetNumAtoms()
            chemical_valid, chemical_reasons = check_chemical_validity(predicted, case["ligand_smiles"])
            physical_valid, physical_reasons = check_physical_validity(predicted, receptor)
            record["chemical_valid"] = chemical_valid
            record["physical_valid"] = physical_valid
            reasons = chemical_reasons + physical_reasons
            if chemical_valid:
                try:
                    rmsd, match_count = receptor_aligned_heavy_atom_rmsd(reference, predicted, receptor)
                    record["heavy_atom_rmsd"] = rmsd
                    record["symmetry_match_count"] = match_count
                    record["symmetry_aware"] = match_count > 1
                except (ValueError, RuntimeError) as exc:
                    reasons.append(str(exc))
            record["success"] = bool(
                chemical_valid
                and physical_valid
                and record["heavy_atom_rmsd"] is not None
                and record["heavy_atom_rmsd"] <= rmsd_threshold
            )
            if reasons:
                record["status"] = "invalid_prediction"
                record["error"] = "; ".join(reasons)
            records.append(record)
        except (OSError, ValueError, RuntimeError) as exc:
            record["status"] = "invalid_prediction"
            record["error"] = str(exc)
            records.append(record)
    return records


def score_manifest(
    manifest_path: str | Path,
    predictions_dir: str | Path,
    control: str = "model",
    rmsd_threshold: float = 2.0,
) -> list[dict[str, Any]]:
    cases = load_manifest(manifest_path)
    predictions_dir = Path(predictions_dir)
    if not predictions_dir.is_dir():
        raise FileNotFoundError(f"Predictions directory not found: {predictions_dir}")
    pose_paths = {case["case_id"]: _case_sdf_path(predictions_dir, case["case_id"]) for case in cases}
    return score_cases(cases, pose_paths, control=control, rmsd_threshold=rmsd_threshold)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--predictions-dir", type=Path, help="Directory containing {case_id}.sdf files")
    source.add_argument("--control", choices=("native", "shuffled"))
    parser.add_argument("--control-output-dir", type=Path, help="Optional directory in which to retain control SDFs")
    parser.add_argument("--seed", type=int, default=0, help="Shuffled-control seed")
    parser.add_argument("--rmsd-threshold", type=float, default=2.0)
    parser.add_argument("--output", type=Path, default=Path("results/docking_results.csv"))
    args = parser.parse_args(argv)

    try:
        cases = load_manifest(args.manifest)
        if args.control:
            with tempfile.TemporaryDirectory(prefix="protein-docking-control-") as temporary_dir:
                control_dir = args.control_output_dir or Path(temporary_dir)
                if args.control == "native":
                    pose_paths = create_native_pose_controls(cases, control_dir)
                else:
                    pose_paths = create_shuffled_pose_controls(cases, control_dir, seed=args.seed)
                records = score_cases(
                    cases,
                    pose_paths,
                    control=args.control,
                    rmsd_threshold=args.rmsd_threshold,
                )
        else:
            records = score_manifest(
                args.manifest,
                args.predictions_dir,
                rmsd_threshold=args.rmsd_threshold,
            )
        output = write_records(records, args.output)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    rmsds = [row["heavy_atom_rmsd"] for row in records if row["heavy_atom_rmsd"] is not None]
    summary = {
        "output": str(output),
        "n_cases": len(records),
        "n_successes": sum(row["success"] for row in records),
        "median_heavy_atom_rmsd": float(np.median(rmsds)) if rmsds else None,
    }
    print(json.dumps(summary, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
