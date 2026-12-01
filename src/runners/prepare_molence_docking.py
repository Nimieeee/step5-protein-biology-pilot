#!/usr/bin/env python3
import argparse
import csv
import json
from pathlib import Path

from Bio.Data.PDBData import protein_letters_3to1
from Bio.PDB import PDBParser

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs/S5PB-PILOT-001"


def receptor_sequences(path: Path):
    structure = PDBParser(QUIET=True).get_structure("receptor", str(path))
    model = next(structure.get_models())
    result = []
    for chain in model:
        residues = [residue for residue in chain.get_residues() if residue.id[0] == " "]
        letters = []
        for residue in residues:
            name = residue.get_resname().upper()
            if name not in protein_letters_3to1:
                raise ValueError(f"Non-standard receptor residue {name} in {path}")
            letters.append(protein_letters_3to1[name].upper())
        if letters:
            result.append((chain.id, "".join(letters)))
    if not result:
        raise ValueError(f"No standard protein residues found in {path}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--invalid-only", action="store_true")
    args = parser.parse_args()

    cases = json.loads((ROOT / "datasets/manifests/docking.json").read_text())["cases"]
    failures_path = RUN / "molence/docking/failures.json"
    failures = json.loads(failures_path.read_text()) if failures_path.exists() else {}
    if args.invalid_only:
        cases = [case for case in cases if case["case_id"] in failures]

    output_dir = RUN / "molence/docking" / ("submissions_corrected" if args.invalid_only else "submissions")
    output_dir.mkdir(parents=True, exist_ok=True)
    combined = []
    rows = []
    for case in cases:
        case_id = case["case_id"]
        receptor_path = ROOT / case["receptor_path"]
        chains = receptor_sequences(receptor_path)
        sequences = [
            {"proteinChain": {"sequence": sequence, "count": 1, "id": [chain_id]}}
            for chain_id, sequence in chains
        ]
        sequences.append({"ligand": {"ligand": case["ligand_smiles"], "count": 1}})
        job = {"name": case_id, "sequences": sequences}
        job_path = output_dir / f"{case_id}.json"
        job_path.write_text(json.dumps([job], indent=2) + "\n")
        combined.append(job)
        rows.append(
            {
                "case_id": case_id,
                "json_path": str(job_path.relative_to(ROOT)),
                "protein_chains": len(chains),
                "protein_lengths": "|".join(str(len(sequence)) for _, sequence in chains),
                "chain_ids": "|".join(chain_id for chain_id, _ in chains),
                "ligand_smiles": case["ligand_smiles"],
                "receptor_path": case["receptor_path"],
                "seed": 101,
                "model": "Mol-1",
                "msa": "Automatic",
                "templates": "Automatic",
            }
        )
    (output_dir / "all_jobs.json").write_text(json.dumps(combined, indent=2) + "\n")
    with (output_dir / "submission_manifest.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"output": str(output_dir), "n_jobs": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
