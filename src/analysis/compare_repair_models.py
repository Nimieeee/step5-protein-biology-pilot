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
    parser.add_argument("--step5", required=True)
    parser.add_argument("--preview", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    step5 = pd.read_csv(args.step5).set_index("case_id")
    preview = pd.read_csv(args.preview).set_index("case_id")
    merged = step5[["heavy_atom_rmsd", "success", "chemical_valid", "physical_valid"]].join(
        preview[["heavy_atom_rmsd", "success", "chemical_valid", "physical_valid"]],
        how="inner",
        lsuffix="_step5",
        rsuffix="_preview",
    )
    valid = merged.dropna(subset=["heavy_atom_rmsd_step5", "heavy_atom_rmsd_preview"])
    differences = (valid["heavy_atom_rmsd_preview"] - valid["heavy_atom_rmsd_step5"]).to_numpy()
    rng = np.random.default_rng(17)
    bootstrap = rng.choice(differences, size=(10000, len(differences)), replace=True).mean(axis=1) if len(differences) else []
    summary = {
        "n_cases": len(merged),
        "n_paired_scored_cases": len(valid),
        "step5_successes": int(merged["success_step5"].fillna(False).astype(bool).sum()),
        "preview_successes": int(merged["success_preview"].fillna(False).astype(bool).sum()),
        "step5_success_wilson_95": wilson_interval(int(merged["success_step5"].fillna(False).astype(bool).sum()), len(merged)),
        "preview_success_wilson_95": wilson_interval(int(merged["success_preview"].fillna(False).astype(bool).sum()), len(merged)),
        "step5_median_rmsd": float(valid["heavy_atom_rmsd_step5"].median()) if len(valid) else None,
        "preview_median_rmsd": float(valid["heavy_atom_rmsd_preview"].median()) if len(valid) else None,
        "median_difference_preview_minus_step5": float(np.median(differences)) if len(differences) else None,
        "bootstrap_95_mean_difference": np.percentile(bootstrap, [2.5, 97.5]).tolist() if len(differences) else None,
        "preview_wins_lower_rmsd": int((differences < 0).sum()),
        "step5_wins_lower_rmsd": int((differences > 0).sum()),
        "ties": int((differences == 0).sum()),
        "step5_chemical_valid": int(merged["chemical_valid_step5"].fillna(False).astype(bool).sum()),
        "preview_chemical_valid": int(merged["chemical_valid_preview"].fillna(False).astype(bool).sum()),
        "step5_physical_valid": int(merged["physical_valid_step5"].fillna(False).astype(bool).sum()),
        "preview_physical_valid": int(merged["physical_valid_preview"].fillna(False).astype(bool).sum()),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2) + "\n")
    merged.reset_index().to_csv(output.with_suffix(".csv"), index=False)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
