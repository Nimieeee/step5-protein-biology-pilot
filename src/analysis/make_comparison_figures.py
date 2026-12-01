#!/usr/bin/env python3
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STEP5 = ROOT / "runs/S5PB-PILOT-001/scores"
PREVIEW = ROOT / "runs/S5PB-PREVIEW-PILOT-001/scores"
OUT = ROOT / "figures/comparisons"


def grouped_bar(step5: pd.Series, preview: pd.Series, title: str, ylabel: str, path: Path, ylim=None, threshold=None):
    labels = step5.index.tolist()
    x = np.arange(len(labels))
    width = 0.38
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.bar(x - width / 2, step5.values, width, label="Step 5", color="#2563eb")
    ax.bar(x + width / 2, preview.values, width, label="Step 5 Preview", color="#7c3aed")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    if ylim:
        ax.set_ylim(*ylim)
    if threshold is not None:
        ax.axhline(threshold, color="black", linestyle="--", label=f"Success threshold = {threshold:g} A")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path.with_suffix(".png"), dpi=200)
    fig.savefig(path.with_suffix(".svg"))
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    inverse_step5 = pd.read_csv(STEP5 / "inverse_folding_model.csv").set_index("case_id")["sequence_recovery"]
    inverse_preview = pd.read_csv(PREVIEW / "inverse_folding_model.csv").set_index("case_id")["sequence_recovery"]
    grouped_bar(inverse_step5, inverse_preview, "Inverse folding: Step 5 versus Preview", "Native sequence recovery", OUT / "inverse_folding_comparison", (0, 1.0))

    molence_step5 = pd.read_csv(STEP5 / "molence_inverse_folding.csv").set_index("case_id")
    molence_preview = pd.read_csv(PREVIEW / "molence_inverse_folding.csv").set_index("case_id")
    grouped_bar(
        molence_step5["ca_rmsd"],
        molence_preview["ca_rmsd"],
        "Mol-1 structural validation: Step 5 versus Preview",
        "C-alpha RMSD (angstrom)",
        OUT / "molence_inverse_folding_comparison",
        threshold=2,
    )

    variant_step5 = pd.read_csv(STEP5 / "variant_ranking_model.csv").set_index("case_id")["spearman"]
    variant_preview = pd.read_csv(PREVIEW / "variant_ranking_model.csv").set_index("case_id")["spearman"]
    grouped_bar(variant_step5, variant_preview, "Variant ranking: Step 5 versus Preview", "Spearman correlation", OUT / "variant_ranking_comparison")

    dock_step5 = pd.read_csv(STEP5 / "docking_model.csv").set_index("case_id")
    dock_preview = pd.read_csv(PREVIEW / "docking_model.csv").set_index("case_id")
    paired = dock_step5[["heavy_atom_rmsd"]].join(dock_preview[["heavy_atom_rmsd"]], lsuffix="_step5", rsuffix="_preview", how="inner").dropna()
    labels = paired.index.tolist()
    x = np.arange(len(labels))
    width = 0.38
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.bar(x - width / 2, paired["heavy_atom_rmsd_step5"], width, label="Step 5", color="#2563eb")
    ax.bar(x + width / 2, paired["heavy_atom_rmsd_preview"], width, label="Step 5 Preview", color="#7c3aed")
    ax.axhline(2, color="black", linestyle="--", label="Success threshold = 2 A")
    ax.set_yscale("symlog", linthresh=2)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45)
    ax.set_ylabel("Ligand RMSD (angstrom)")
    ax.set_title("Blind docking: Step 5 versus Preview on paired scored cases")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "docking_comparison.png", dpi=200)
    fig.savefig(OUT / "docking_comparison.svg")
    plt.close(fig)

    print(f"Comparison figures written to {OUT}")


if __name__ == "__main__":
    main()
