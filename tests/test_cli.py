from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from src.scorers.inverse_folding import native_predictions
from src.scorers.variant_ranking import experimental_order_predictions

ROOT = Path(__file__).resolve().parents[1]


def _run(module: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", module, *arguments],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_all_cli_entry_points_end_to_end(
    inverse_manifest, variant_manifest, docking_manifest, tmp_path
):
    inverse_path, inverse_cases = inverse_manifest
    variant_path, variant_sets = variant_manifest
    docking_path, _, predictions_dir = docking_manifest
    scores = tmp_path / "scores"
    scores.mkdir()

    inverse_predictions = tmp_path / "inverse_predictions.json"
    inverse_predictions.write_text(json.dumps(native_predictions(inverse_cases)), encoding="utf-8")
    inverse_output = scores / "inverse.csv"
    result = _run(
        "src.scorers.inverse_folding",
        str(inverse_path),
        "--predictions",
        str(inverse_predictions),
        "--output",
        str(inverse_output),
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["n_exact_matches"] == 2

    variant_predictions = tmp_path / "variant_predictions.json"
    variant_predictions.write_text(
        json.dumps(experimental_order_predictions(variant_sets)), encoding="utf-8"
    )
    variant_output = scores / "variants.json"
    result = _run(
        "src.scorers.variant_ranking",
        str(variant_path),
        "--predictions",
        str(variant_predictions),
        "--output",
        str(variant_output),
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["mean_spearman"] == 1.0

    docking_output = scores / "docking.csv"
    result = _run(
        "src.scorers.docking",
        str(docking_path),
        "--predictions-dir",
        str(predictions_dir),
        "--output",
        str(docking_output),
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["n_successes"] == 1

    master = tmp_path / "results" / "master_results.csv"
    result = _run(
        "src.analysis.summarize",
        str(scores),
        "--output",
        str(master),
        "--bootstrap",
        "50",
    )
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["n_cases"] == 5
    assert master.is_file()


def test_control_clis_produce_failing_controls(
    inverse_manifest, variant_manifest, docking_manifest, tmp_path
):
    inverse_path, _ = inverse_manifest
    variant_path, _ = variant_manifest
    docking_path, _, _ = docking_manifest

    result = _run(
        "src.scorers.inverse_folding",
        str(inverse_path),
        "--control",
        "random",
        "--seed",
        "7",
        "--output",
        str(tmp_path / "random_inverse.json"),
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["n_exact_matches"] == 0

    result = _run(
        "src.scorers.variant_ranking",
        str(variant_path),
        "--control",
        "random",
        "--seed",
        "4",
        "--output",
        str(tmp_path / "random_variants.json"),
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["mean_spearman"] < 0

    result = _run(
        "src.scorers.docking",
        str(docking_path),
        "--control",
        "shuffled",
        "--seed",
        "3",
        "--output",
        str(tmp_path / "shuffled_docking.json"),
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["n_successes"] == 0
