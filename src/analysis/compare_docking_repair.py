#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis.summarize import wilson_interval

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--repair", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    baseline = pd.read_csv(args.baseline).set_index("case_id")
    repair = pd.read_csv(args.repair).set_index("case_id")
    merged = baseline[["heavy_atom_rmsd", "success", "chemical_valid", "physical_valid"]].join(
        repair[["heavy_atom_rmsd", "success", "chemical_valid", "physical_valid"]],
        how="inner",
        lsuffix="_baseline",
        rsuffix="_repair",
    )
    merged["difference_repair_minus_baseline"] = merged["heavy_atom_rmsd_repair"] - merged["heavy_atom_rmsd_baseline"]
    valid = merged.dropna(subset=["heavy_atom_rmsd_baseline", "heavy_atom_rmsd_repair"])
    differences = valid["difference_repair_minus_baseline"].to_numpy()
    rng = np.random.default_rng(17)
    bootstrap = rng.choice(differences, size=(10000, len(differences)), replace=True).mean(axis=1) if len(differences) else []
    summary = {
        "n_cases": len(merged),
        "n_paired_scored_cases": len(valid),
        "baseline_successes": int(merged["success_baseline"].fillna(False).astype(bool).sum()),
        "repair_successes": int(merged["success_repair"].fillna(False).astype(bool).sum()),
        "baseline_success_wilson_95": wilson_interval(int(merged["success_baseline"].fillna(False).astype(bool).sum()), len(merged)),
        "repair_success_wilson_95": wilson_interval(int(merged["success_repair"].fillna(False).astype(bool).sum()), len(merged)),
        "baseline_median_rmsd": float(valid["heavy_atom_rmsd_baseline"].median()) if len(valid) else None,
        "repair_median_rmsd": float(valid["heavy_atom_rmsd_repair"].median()) if len(valid) else None,
        "median_difference_repair_minus_baseline": float(np.median(differences)) if len(differences) else None,
        "bootstrap_95_mean_difference": np.percentile(bootstrap, [2.5, 97.5]).tolist() if len(differences) else None,
        "repair_wins_lower_rmsd": int((differences < 0).sum()),
        "baseline_wins_lower_rmsd": int((differences > 0).sum()),
        "ties": int((differences == 0).sum()),
        "baseline_chemical_valid": int(merged["chemical_valid_baseline"].fillna(False).astype(bool).sum()),
        "repair_chemical_valid": int(merged["chemical_valid_repair"].fillna(False).astype(bool).sum()),
        "baseline_physical_valid": int(merged["physical_valid_baseline"].fillna(False).astype(bool).sum()),
        "repair_physical_valid": int(merged["physical_valid_repair"].fillna(False).astype(bool).sum()),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2) + "\n")
    merged.reset_index().to_csv(output.with_suffix(".csv"), index=False)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
