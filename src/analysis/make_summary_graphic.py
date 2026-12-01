#!/usr/bin/env python3
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/social_visuals"

MODELS = ["Step 5", "Step 5 Preview", "Mol-1"]
COLORS = ["#2563eb", "#7c3aed", "#059669"]


def panel(ax, title, values, ylabel, ylim, note, labels, colors):
    x = np.arange(len(values))
    bars = ax.bar(x, values, color=colors, width=0.62)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_title(title, fontsize=12, fontweight="bold", loc="left")
    ax.set_ylabel(ylabel, fontsize=9)
    ax.set_ylim(*ylim)
    ax.set_xlabel(note, fontsize=8, labelpad=8, color="#4b5563")
    ax.grid(axis="y", alpha=0.2)
    for bar, value in zip(bars, values):
        label = f"{value:.1f}%" if "%" in ylabel else f"{value:.3f}"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + (ylim[1] - ylim[0]) * 0.03,
            label,
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )


def main() -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle(
        "Step 5 vs Step 5 Preview vs Mol-1: protein-modelling pilot",
        fontsize=18,
        fontweight="bold",
        y=0.98,
    )

    panel(
        axes[0, 0],
        "A. Inverse-folding recovery",
        [10.68, 12.34],
        "Native sequence recovery (%)",
        (0, 15),
        "n = 10 backbones",
        MODELS[:2],
        COLORS[:2],
    )
    panel(
        axes[0, 1],
        "B. Structural match after Mol-1 refolding",
        [0.0, 10.0],
        "Structures within 2 Å (%)",
        (0, 15),
        "n = 10 sequences; 50 structures",
        MODELS[:2],
        COLORS[:2],
    )
    panel(
        axes[1, 0],
        "C. Variant-effect ranking",
        [0.1881, 0.2400],
        "Spearman correlation",
        (0, 0.30),
        "n = 10 sets × 50 variants",
        MODELS[:2],
        COLORS[:2],
    )
    panel(
        axes[1, 1],
        "D. Blind docking success",
        [0.0, 0.0, 55.6],
        "Successful poses (%)",
        (0, 65),
        "Step 5/Preview n = 20; Mol-1 n = 18 valid",
        MODELS,
        COLORS,
    )

    fig.text(
        0.01,
        0.01,
        "Exploratory pilot. Original subagent checkpoints were not independently verified. "
        "Mol-1 was used only as a specialised validator/baseline.",
        fontsize=8,
        color="#4b5563",
    )
    fig.tight_layout(rect=[0, 0.05, 1, 0.95])
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "00_model_comparison_summary.png", dpi=220, bbox_inches="tight")
    fig.savefig(OUT / "00_model_comparison_summary.svg", bbox_inches="tight")
    plt.close(fig)
    print(f"Summary graphic written to {OUT}")


if __name__ == "__main__":
    main()
