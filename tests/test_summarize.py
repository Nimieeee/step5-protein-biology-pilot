from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from src.analysis.summarize import (
    bootstrap_interval,
    load_records,
    main,
    summarize,
    wilson_interval,
)
from src.scorers.common import write_records


def test_wilson_intervals():
    assert wilson_interval(0, 0) is None
    assert wilson_interval(0, 10) == pytest.approx([0.0, 0.2775328], abs=1e-6)
    assert wilson_interval(10, 10) == pytest.approx([0.7224672, 1.0], abs=1e-6)
    interval = wilson_interval(7, 10)
    assert 0.7 > interval[0]
    assert 0.7 < interval[1]
    with pytest.raises(ValueError):
        wilson_interval(11, 10)


def test_bootstrap_is_deterministic_and_handles_small_samples():
    values = [1.0, 2.0, 3.0, 4.0, 100.0]
    first = bootstrap_interval(values, statistic="mean", n_resamples=200, seed=4)
    second = bootstrap_interval(values, statistic="mean", n_resamples=200, seed=4)
    assert first == second
    assert first[0] < 22.0 < first[1]
    assert bootstrap_interval([2.0], statistic="median", n_resamples=10) == [2.0, 2.0]
    assert bootstrap_interval([]) is None


def test_aggregate_csv_and_json_outputs(tmp_path, capsys):
    input_dir = tmp_path / "scores"
    input_dir.mkdir()
    inverse_rows = [
        {
            "task": "inverse_folding",
            "control": "model",
            "case_id": "if_1",
            "status": "ok",
            "sequence_recovery": 0.5,
            "valid_alphabet": True,
            "length_accuracy": True,
            "exact_match": False,
        },
        {
            "task": "inverse_folding",
            "control": "model",
            "case_id": "if_2",
            "status": "invalid_prediction",
            "sequence_recovery": 0.0,
            "valid_alphabet": False,
            "length_accuracy": False,
            "exact_match": False,
        },
    ]
    write_records(inverse_rows, input_dir / "inverse.csv")

    variant_json = {
        "set_a": {
            "task": "variant_ranking",
            "control": "model",
            "status": "ok",
            "spearman": 0.6,
            "valid_permutation": True,
            "positive_spearman": True,
            "top_10_enrichment": 0.8,
        },
        "set_b": {
            "task": "variant_ranking",
            "control": "model",
            "status": "ok",
            "spearman": -0.2,
            "valid_permutation": True,
            "positive_spearman": False,
            "top_10_enrichment": 0.4,
        },
    }
    (input_dir / "variants.json").write_text(json.dumps(variant_json), encoding="utf-8")

    docking_rows = [
        {
            "task": "docking",
            "control": "model",
            "case_id": "dock_1",
            "status": "ok",
            "heavy_atom_rmsd": 1.0,
            "success": True,
            "chemical_valid": True,
            "physical_valid": True,
        },
        {
            "task": "docking",
            "control": "model",
            "case_id": "dock_2",
            "status": "ok",
            "heavy_atom_rmsd": 3.0,
            "success": False,
            "chemical_valid": True,
            "physical_valid": True,
        },
    ]
    write_records(docking_rows, input_dir / "docking.json")

    output = tmp_path / "results" / "master_results.csv"
    master, summary = summarize([input_dir], output, n_resamples=200, seed=1)
    assert master == output
    assert summary["n_files"] == 3
    assert summary["n_cases"] == 6
    with output.open(newline="", encoding="utf-8") as handle:
        master_rows = list(csv.DictReader(handle))
    assert len(master_rows) == 6
    assert {row["case_id"] for row in master_rows} == {"if_1", "if_2", "set_a", "set_b", "dock_1", "dock_2"}

    groups = {group["task"]: group for group in summary["groups"]}
    assert groups["inverse_folding"]["proportions"]["valid_alphabet"]["proportion"] == 0.5
    assert groups["inverse_folding"]["proportions"]["valid_alphabet"]["wilson_95"] is not None
    assert groups["variant_ranking"]["spearman"]["mean"] == pytest.approx(0.2)
    assert len(groups["variant_ranking"]["spearman"]["bootstrap_95_mean"]) == 2
    assert groups["docking"]["median_rmsd"]["median"] == 2.0
    assert len(groups["docking"]["median_rmsd"]["bootstrap_95_median"]) == 2

    assert main([str(input_dir), "--output", str(output), "--bootstrap", "50"]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["n_cases"] == 6


def test_missing_boolean_counts_as_failure_and_duplicates_are_rejected(tmp_path):
    rows = [
        {"task": "docking", "case_id": "a", "success": True, "heavy_atom_rmsd": 1.0},
        {"task": "docking", "case_id": "b", "success": None, "heavy_atom_rmsd": None},
    ]
    path = tmp_path / "docking.json"
    write_records(rows, path)
    _, summary = summarize([path], tmp_path / "master.csv", n_resamples=20)
    proportion = summary["groups"][0]["proportions"]["success"]
    assert proportion["n"] == 2
    assert proportion["n_missing"] == 1
    assert proportion["proportion"] == 0.5

    duplicate = tmp_path / "duplicate.json"
    write_records([rows[0]], duplicate)
    with pytest.raises(ValueError, match="Duplicate result"):
        load_records([path, duplicate], tmp_path / "other.csv")


def test_discovery_skips_master_and_summary_files(tmp_path):
    write_records([{"task": "docking", "case_id": "a", "success": True}], tmp_path / "cases.csv")
    write_records([{"task": "docking", "case_id": "b", "success": True}], tmp_path / "master_results.csv")
    (tmp_path / "summary.json").write_text("{}", encoding="utf-8")
    records, n_files = load_records([tmp_path], tmp_path / "master_results.csv")
    assert n_files == 1
    assert [row["case_id"] for row in records] == ["a"]
