#!/usr/bin/env python3
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", default="runs/S5PB-PILOT-001")
    args = parser.parse_args()
    run_dir = ROOT / args.run_dir
    output_dir = run_dir / "molence/inverse_folding/submissions"
    predictions = json.loads((run_dir / "inverse_folding/predictions.json").read_text())
    cases = json.loads((ROOT / "datasets/manifests/inverse_folding.json").read_text())["cases"]
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    combined = []
    for case in cases:
        case_id = case["case_id"]
        sequence = predictions[case_id]
        fasta = output_dir / f"{case_id}.fasta"
        fasta.write_text(f">{case_id}\n{sequence}\n")
        job = {
            "name": case_id,
            "sequences": [
                {"proteinChain": {"sequence": sequence, "count": 1}}
            ],
        }
        job_path = output_dir / f"{case_id}.json"
        job_path.write_text(json.dumps([job], indent=2) + "\n")
        combined.append(job)
        rows.append(
            {
                "case_id": case_id,
                "sequence_length": len(sequence),
                "fasta_path": str(fasta.relative_to(ROOT)),
                "json_path": str(job_path.relative_to(ROOT)),
                "backbone_path": case["backbone_path"],
                "expected_molence_cif": f"{case_id}.cif",
            }
        )
    (output_dir / "all_10_jobs.json").write_text(json.dumps(combined, indent=2) + "\n")
    with (output_dir / "submission_manifest.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"output": str(output_dir), "n_sequences": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
