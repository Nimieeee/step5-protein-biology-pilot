#!/usr/bin/env python3
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def save_variant(scores: Path, output: Path) -> None:
    data = pd.read_csv(scores)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(data["set_id"], data["spearman"], color="#2563eb")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.axhline(data["spearman"].mean(), color="#dc2626", linestyle="--", label=f"Mean = {data['spearman'].mean():.3f}")
    ax.set_ylabel("Spearman correlation")
    ax.set_xlabel("Variant set")
    ax.set_title("Step 5 variant-ranking pilot")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "variant_ranking.png", dpi=200)
    fig.savefig(output / "variant_ranking.svg")
    plt.close(fig)


def save_docking(scores: Path, output: Path) -> None:
    data = pd.read_csv(scores)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    values = pd.to_numeric(data["heavy_atom_rmsd"], errors="coerce")
    plot_values = values.fillna(1.0)
    colors = ["#dc2626" if pd.isna(value) else "#2563eb" for value in values]
    bars = ax.bar(data["case_id"], plot_values, color=colors)
    for bar, value in zip(bars, values):
        if pd.isna(value):
            bar.set_hatch("//")
            ax.text(bar.get_x() + bar.get_width() / 2, 1.15, "invalid", ha="center", va="bottom", fontsize=7, color="#dc2626")
    ax.axhline(2, color="black", linestyle="--", label="Success threshold = 2 A")
    ax.set_yscale("symlog", linthresh=2)
    ax.set_ylabel("Ligand RMSD (angstrom)")
    ax.set_xlabel("PoseBusters case")
    ax.set_title("Step 5 blind-docking pilot")
    ax.tick_params(axis="x", rotation=90)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "docking_rmsd.png", dpi=200)
    fig.savefig(output / "docking_rmsd.svg")
    plt.close(fig)


def save_inverse(scores: Path, output: Path) -> None:
    data = pd.read_csv(scores)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(data["case_id"], data["sequence_recovery"], color="#0891b2")
    ax.axhline(data["sequence_recovery"].mean(), color="#dc2626", linestyle="--", label=f"Mean = {data['sequence_recovery'].mean():.3f}")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Native sequence recovery")
    ax.set_xlabel("Inverse-folding case")
    ax.set_title("Step 5 fixed-backbone inverse folding")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "inverse_folding_recovery.png", dpi=200)
    fig.savefig(output / "inverse_folding_recovery.svg")
    plt.close(fig)


def save_molence(scores: Path, output: Path) -> None:
    data = pd.read_csv(scores)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(data["case_id"], data["ca_rmsd"], color="#7c3aed")
    ax.axhline(2, color="black", linestyle="--", label="Success threshold = 2 A")
    ax.axhline(data["ca_rmsd"].median(), color="#dc2626", linestyle="--", label=f"Median = {data['ca_rmsd'].median():.2f} A")
    ax.set_ylabel("Mol-1 C-alpha RMSD (angstrom)")
    ax.set_xlabel("Inverse-folding case")
    ax.set_title("Mol-1 structural validation of Step 5 sequences")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "molence_inverse_folding_rmsd.png", dpi=200)
    fig.savefig(output / "molence_inverse_folding_rmsd.svg")
    plt.close(fig)


def save_docking_comparison(step5_path: Path, molence_path: Path, output: Path) -> None:
    step5 = pd.read_csv(step5_path).set_index("case_id")
    molence = pd.read_csv(molence_path)
    molence = molence[molence["status"] == "ok"].set_index("case_id")
    case_ids = molence.index.tolist()
    x = np.arange(len(case_ids))
    width = 0.38
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.bar(x - width / 2, step5.loc[case_ids, "heavy_atom_rmsd"], width, label="Step 5", color="#2563eb")
    ax.bar(x + width / 2, molence.loc[case_ids, "heavy_atom_rmsd"], width, label="Mol-1", color="#7c3aed")
    ax.axhline(2, color="black", linestyle="--", label="Success threshold = 2 A")
    ax.set_yscale("symlog", linthresh=2)
    ax.set_ylabel("Ligand RMSD (angstrom)")
    ax.set_xlabel("Valid PoseBusters case")
    ax.set_title("Step 5 versus Mol-1 blind docking", pad=28)
    ax.set_xticks(x)
    ax.set_xticklabels(case_ids, rotation=45)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3, frameon=False)
    fig.tight_layout()
    fig.savefig(output / "docking_comparison.png", dpi=200)
    fig.savefig(output / "docking_comparison.svg")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scores", default=str(ROOT / "runs/S5PB-PILOT-001/scores"))
    parser.add_argument("--output", default=str(ROOT / "figures"))
    args = parser.parse_args()
    scores = Path(args.scores)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    variant = scores / "variant_ranking_model.csv"
    docking = scores / "docking_model.csv"
    inverse = scores / "inverse_folding_model.csv"
    molence = scores / "molence_inverse_folding.csv"
    molence_docking = scores / "molence_docking_final.csv"
    if not molence_docking.exists():
        molence_docking = scores / "molence_docking.csv"
    if variant.exists():
        save_variant(variant, output)
    if docking.exists():
        save_docking(docking, output)
    if inverse.exists():
        save_inverse(inverse, output)
    if molence.exists():
        save_molence(molence, output)
    if docking.exists() and molence_docking.exists():
        save_docking_comparison(docking, molence_docking, output)
    print(f"Figures written to {output}")


if __name__ == "__main__":
    main()
