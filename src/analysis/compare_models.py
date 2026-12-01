#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis.summarize import wilson_interval

ROOT = Path(__file__).resolve().parents[2]


def bootstrap_mean_difference(values, n_resamples=10000, seed=17):
    array = np.asarray(values, dtype=float)
    array = array[np.isfinite(array)]
    if array.size == 0:
        return None
    if array.size == 1:
        return [float(array[0]), float(array[0])]
    rng = np.random.default_rng(seed)
    estimates = rng.choice(array, size=(n_resamples, array.size), replace=True).mean(axis=1)
    return np.percentile(estimates, [2.5, 97.5]).tolist()


def compare_inverse(step5_path: Path, preview_path: Path):
    step5 = pd.read_csv(step5_path).set_index("case_id")
    preview = pd.read_csv(preview_path).set_index("case_id")
    merged = step5[["sequence_recovery"]].join(preview[["sequence_recovery"]], suffixes=("_step5", "_preview"), how="inner")
    merged["difference_preview_minus_step5"] = merged["sequence_recovery_preview"] - merged["sequence_recovery_step5"]
    differences = merged["difference_preview_minus_step5"].to_numpy()
    return {
        "n_paired_cases": len(merged),
        "step5_mean_recovery": float(merged["sequence_recovery_step5"].mean()),
        "preview_mean_recovery": float(merged["sequence_recovery_preview"].mean()),
        "mean_difference_preview_minus_step5": float(differences.mean()),
        "bootstrap_95_mean_difference": bootstrap_mean_difference(differences),
        "preview_wins": int((differences > 0).sum()),
        "step5_wins": int((differences < 0).sum()),
        "ties": int((differences == 0).sum()),
    }, merged.reset_index()


def compare_variant(step5_path: Path, preview_path: Path):
    step5 = pd.read_csv(step5_path).set_index("case_id")
    preview = pd.read_csv(preview_path).set_index("case_id")
    merged = step5[["spearman"]].join(preview[["spearman"]], suffixes=("_step5", "_preview"), how="inner")
    merged["difference_preview_minus_step5"] = merged["spearman_preview"] - merged["spearman_step5"]
    differences = merged["difference_preview_minus_step5"].to_numpy()
    return {
        "n_paired_sets": len(merged),
        "step5_mean_spearman": float(merged["spearman_step5"].mean()),
        "preview_mean_spearman": float(merged["spearman_preview"].mean()),
        "mean_difference_preview_minus_step5": float(differences.mean()),
        "bootstrap_95_mean_difference": bootstrap_mean_difference(differences),
        "preview_wins": int((differences > 0).sum()),
        "step5_wins": int((differences < 0).sum()),
        "ties": int((differences == 0).sum()),
    }, merged.reset_index()


def compare_docking(step5_path: Path, preview_path: Path):
    step5 = pd.read_csv(step5_path).set_index("case_id")
    preview = pd.read_csv(preview_path).set_index("case_id")
    merged = step5[["heavy_atom_rmsd", "success", "chemical_valid"]].join(
        preview[["heavy_atom_rmsd", "success", "chemical_valid"]],
        suffixes=("_step5", "_preview"),
        how="inner",
    )
    merged["difference_preview_minus_step5"] = merged["heavy_atom_rmsd_preview"] - merged["heavy_atom_rmsd_step5"]
    valid = merged.dropna(subset=["heavy_atom_rmsd_step5", "heavy_atom_rmsd_preview"])
    differences = valid["difference_preview_minus_step5"].to_numpy()
    return {
        "n_paired_cases": len(merged),
        "n_paired_scored_cases": len(valid),
        "step5_successes": int(merged["success_step5"].fillna(False).astype(bool).sum()),
        "preview_successes": int(merged["success_preview"].fillna(False).astype(bool).sum()),
        "step5_success_wilson_95": wilson_interval(int(merged["success_step5"].fillna(False).astype(bool).sum()), len(merged)),
        "preview_success_wilson_95": wilson_interval(int(merged["success_preview"].fillna(False).astype(bool).sum()), len(merged)),
        "step5_median_rmsd": float(valid["heavy_atom_rmsd_step5"].median()) if len(valid) else None,
        "preview_median_rmsd": float(valid["heavy_atom_rmsd_preview"].median()) if len(valid) else None,
        "median_difference_preview_minus_step5": float(np.median(differences)) if len(differences) else None,
        "bootstrap_95_mean_difference": bootstrap_mean_difference(differences),
    }, merged.reset_index()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--step5-dir", default=str(ROOT / "runs/S5PB-PILOT-001/scores"))
    parser.add_argument("--preview-dir", default=str(ROOT / "runs/S5PB-PREVIEW-PILOT-001/scores"))
    parser.add_argument("--output-dir", default=str(ROOT / "results/comparisons"))
    args = parser.parse_args()
    step5_dir = Path(args.step5_dir)
    preview_dir = Path(args.preview_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    summary = {}
    paired_tables = []
    for task, filename, function in [
        ("inverse_folding", "inverse_folding_model.csv", compare_inverse),
        ("variant_ranking", "variant_ranking_model.csv", compare_variant),
        ("docking", "docking_model.csv", compare_docking),
    ]:
        task_summary, paired = function(step5_dir / filename, preview_dir / filename)
        paired.insert(0, "task", task)
        summary[task] = task_summary
        paired_tables.append(paired)

    (output_dir / "comparison_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    pd.concat(paired_tables, ignore_index=True).to_csv(output_dir / "paired_cases.csv", index=False)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
