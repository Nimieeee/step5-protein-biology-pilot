#!/usr/bin/env python3
import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np
from Bio.PDB import MMCIFParser, PDBParser

ROOT = Path(__file__).resolve().parents[2]


def load_structure(path: Path):
    parser = MMCIFParser(QUIET=True) if path.suffix.lower() in {".cif", ".mmcif"} else PDBParser(QUIET=True)
    return parser.get_structure(path.stem, str(path))


def ca_coordinates(structure, chain_id: str):
    model = next(structure.get_models())
    chain = model[chain_id] if chain_id in model else next(model.get_chains())
    atoms = [atom for atom in chain.get_atoms() if atom.get_id() == "CA"]
    return np.asarray([atom.coord for atom in atoms], dtype=float)


def aligned_rmsd(reference: np.ndarray, predicted: np.ndarray) -> float:
    reference_centered = reference - reference.mean(axis=0)
    predicted_centered = predicted - predicted.mean(axis=0)
    left, _, right = np.linalg.svd(predicted_centered.T @ reference_centered)
    rotation = left @ right
    if np.linalg.det(rotation) < 0:
        left[:, -1] *= -1
        rotation = left @ right
    difference = predicted_centered @ rotation - reference_centered
    return float(np.sqrt(np.mean(np.sum(difference * difference, axis=1))))


def read_confidence(path: Path) -> dict:
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    if isinstance(data, list):
        data = data[0] if data else {}
    return {
        key: data.get(key)
        for key in ("plddt", "ptm", "iptm", "ranking_score", "has_clash", "gpde", "num_recycles")
        if key in data
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--per-sample-output")
    args = parser.parse_args()

    manifest = json.loads((ROOT / "datasets/manifests/inverse_folding.json").read_text())["cases"]
    raw_dir = Path(args.raw_dir)
    case_rows = []
    sample_rows = []

    for case in manifest:
        case_id = case["case_id"]
        prediction_dir = raw_dir / case_id / "seed_101" / "predictions"
        cif_files = sorted(prediction_dir.glob(f"{case_id}_sample_*.cif"))
        if not cif_files:
            case_rows.append({"case_id": case_id, "status": "missing_prediction", "ca_rmsd": ""})
            continue

        reference = load_structure(ROOT / case["backbone_path"])
        reference_atoms = ca_coordinates(reference, case["chain_id"])
        samples = []
        for cif_path in cif_files:
            match = re.search(r"_sample_(\d+)\.cif$", cif_path.name)
            if not match:
                continue
            sample_index = int(match.group(1))
            confidence_path = prediction_dir / f"{case_id}_summary_confidence_sample_{sample_index}.json"
            confidence = read_confidence(confidence_path)
            try:
                predicted = load_structure(cif_path)
                predicted_atoms = ca_coordinates(predicted, case["chain_id"])
                if len(reference_atoms) != len(predicted_atoms):
                    raise ValueError(f"CA count mismatch: {len(reference_atoms)} versus {len(predicted_atoms)}")
                rmsd = aligned_rmsd(reference_atoms, predicted_atoms)
                status = "ok"
            except Exception as exc:
                rmsd = None
                status = "scoring_error"
                confidence["error"] = str(exc)
            row = {
                "case_id": case_id,
                "sample_index": sample_index,
                "status": status,
                "ca_rmsd": rmsd,
                "success": rmsd is not None and rmsd < 2.0,
                "predicted_path": str(cif_path),
                **confidence,
            }
            samples.append(row)
            sample_rows.append(row)

        valid_samples = [row for row in samples if row["status"] == "ok"]
        if not valid_samples:
            case_rows.append({"case_id": case_id, "status": "no_valid_samples", "n_samples": len(samples)})
            continue

        def rank_key(row):
            if row.get("ranking_score") is not None:
                return float(row["ranking_score"])
            return float(row.get("plddt") or 0.0)

        top_sample = max(valid_samples, key=rank_key)
        best_sample = min(valid_samples, key=lambda row: row["ca_rmsd"])
        case_rows.append(
            {
                "case_id": case_id,
                "status": "ok",
                "n_samples": len(samples),
                "top_sample": top_sample["sample_index"],
                "ca_rmsd": top_sample["ca_rmsd"],
                "success": top_sample["ca_rmsd"] < 2.0,
                "plddt": top_sample.get("plddt"),
                "ptm": top_sample.get("ptm"),
                "iptm": top_sample.get("iptm"),
                "ranking_score": top_sample.get("ranking_score"),
                "has_clash": top_sample.get("has_clash"),
                "best_sample": best_sample["sample_index"],
                "best_ca_rmsd": best_sample["ca_rmsd"],
                "best_success": best_sample["ca_rmsd"] < 2.0,
                "top_predicted_path": top_sample["predicted_path"],
            }
        )

    write_csv(Path(args.output), case_rows)
    if args.per_sample_output:
        write_csv(Path(args.per_sample_output), sample_rows)
    print(json.dumps({"output": args.output, "n_cases": len(case_rows), "n_samples": len(sample_rows)}, indent=2))


if __name__ == "__main__":
    main()
