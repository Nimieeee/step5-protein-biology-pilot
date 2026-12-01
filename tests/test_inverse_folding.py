from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.scorers.inverse_folding import (
    load_manifest,
    native_predictions,
    random_predictions,
    score_cases,
    score_manifest,
)


def test_native_control_passes(inverse_manifest):
    path, cases = inverse_manifest
    records = score_manifest(path, native_predictions(cases), control="native")
    assert len(records) == len(cases)
    assert all(row["sequence_recovery"] == 1.0 for row in records)
    assert all(row["valid_alphabet"] for row in records)
    assert all(row["length_accuracy"] for row in records)
    assert all(row["exact_match"] for row in records)


def test_seeded_random_control_fails(inverse_manifest):
    path, cases = inverse_manifest
    predictions = random_predictions(cases, seed=7)
    records = score_manifest(path, predictions, control="random")
    assert all(row["valid_alphabet"] for row in records)
    assert all(row["length_accuracy"] for row in records)
    assert all(not row["exact_match"] for row in records)
    assert all(row["sequence_recovery"] < 1.0 for row in records)


def test_invalid_and_missing_predictions_are_explicit_failures(inverse_manifest):
    _, cases = inverse_manifest
    reference = cases[0]["reference_sequence"]
    invalid = reference[:3] + "-X" + reference[5:]
    records = score_cases(cases[:1], {"case_a": invalid})
    row = records[0]
    assert row["status"] == "invalid_prediction"
    assert not row["valid_alphabet"]
    assert row["length_accuracy"]
    assert row["sequence_recovery"] == pytest.approx(18 / len(reference))
    assert not row["exact_match"]

    missing = score_cases(cases[:1], {})[0]
    assert missing["status"] == "missing_prediction"
    assert missing["sequence_recovery"] == 0.0
    assert not missing["valid_alphabet"]
    assert not missing["length_accuracy"]
    assert not missing["exact_match"]


def test_wrong_length_and_unknown_case(inverse_manifest):
    _, cases = inverse_manifest
    row = score_cases(cases[:1], {"case_a": "ACD"})[0]
    assert row["status"] == "ok"
    assert not row["length_accuracy"]
    assert row["sequence_recovery"] == pytest.approx(3 / len(cases[0]["reference_sequence"]))
    with pytest.raises(ValueError, match="unknown case_ids"):
        score_cases(cases[:1], {"unknown": "ACD"})


def test_manifest_validation_and_cli(inverse_manifest, tmp_path):
    path, _ = inverse_manifest
    assert len(load_manifest(path)) == 2
    output = tmp_path / "native.json"
    from src.scorers.inverse_folding import main

    assert main([str(path), "--control", "native", "--output", str(output)]) == 0
    records = json.loads(output.read_text())
    assert len(records) == 2
    assert all(record["exact_match"] for record in records)
