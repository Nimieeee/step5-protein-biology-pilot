"""Score fixed-backbone inverse-folding sequence predictions.

CLI: python -m src.scorers.inverse_folding MANIFEST --predictions FILE --output FILE
Controls: --control native or --control random (with --seed).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping

import numpy as np
from Bio import SeqIO

from .common import (
    STANDARD_AMINO_ACIDS,
    load_json,
    normalize_sequence,
    require_unique_ids,
    resolve_path,
    write_records,
)


def load_manifest(path: str | Path) -> list[dict[str, Any]]:
    data = load_json(path)
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list):
        raise ValueError("Manifest must be an object containing a 'cases' list")
    cases = data["cases"]
    require_unique_ids(cases, "case_id", "case")
    base_dir = Path(path).resolve().parent
    validated: list[dict[str, Any]] = []
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("Each case must be an object")
        case_id = case["case_id"]
        reference = normalize_sequence(case.get("reference_sequence"))
        if not reference:
            reference_path = case.get("reference_sequence_path")
            if not isinstance(reference_path, str) or not reference_path:
                raise ValueError(f"Case {case_id!r} needs reference_sequence or reference_sequence_path")
            sequence_path = resolve_path(base_dir, reference_path)
            records = list(SeqIO.parse(sequence_path, "fasta"))
            if len(records) != 1:
                raise ValueError(f"Expected one FASTA record for case {case_id!r}: {sequence_path}")
            reference = normalize_sequence(str(records[0].seq))
        if not reference or not set(reference) <= STANDARD_AMINO_ACIDS:
            raise ValueError(f"Case {case_id!r} has an invalid reference_sequence")
        backbone_value = case.get("backbone_path")
        if not isinstance(backbone_value, str) or not backbone_value:
            raise ValueError(f"Case {case_id!r} must specify backbone_path")
        backbone_path = resolve_path(base_dir, backbone_value)
        if not backbone_path.is_file():
            raise FileNotFoundError(f"Backbone for case {case_id!r} not found: {backbone_path}")
        validated.append({**case, "reference_sequence": reference, "backbone_path": backbone_path})
    return validated


def load_predictions(path: str | Path) -> dict[str, Any]:
    predictions = load_json(path)
    if not isinstance(predictions, dict):
        raise ValueError("Predictions JSON must map case_id to predicted_sequence")
    return predictions


def native_predictions(cases: list[dict[str, Any]]) -> dict[str, str]:
    """Return the reference sequences as a positive control."""
    return {case["case_id"]: normalize_sequence(case["reference_sequence"]) for case in cases}


def random_predictions(
    cases: list[dict[str, Any]], seed: int = 0, alphabet: str | None = None
) -> dict[str, str]:
    """Sample independent uniform sequences without excluding native matches by construction."""
    allowed = alphabet or "".join(sorted(STANDARD_AMINO_ACIDS))
    if not allowed or not set(allowed) <= STANDARD_AMINO_ACIDS:
        raise ValueError("Random-control alphabet must contain standard amino acids only")
    rng = np.random.default_rng(seed)
    return {
        case["case_id"]: "".join(rng.choice(list(allowed), size=len(case["reference_sequence"])))
        for case in cases
    }


def score_cases(
    cases: list[dict[str, Any]],
    predictions: Mapping[str, Any],
    control: str = "model",
) -> list[dict[str, Any]]:
    """Score every manifest case; absent predictions are failures, not dropped rows."""
    case_ids = {case["case_id"] for case in cases}
    unexpected = set(predictions) - case_ids
    if unexpected:
        raise ValueError(f"Predictions contain unknown case_ids: {sorted(unexpected)}")

    records: list[dict[str, Any]] = []
    for case in cases:
        case_id = case["case_id"]
        reference = normalize_sequence(case["reference_sequence"])
        if not reference or not set(reference) <= STANDARD_AMINO_ACIDS:
            raise ValueError(f"Case {case_id!r} has an invalid reference_sequence")
        raw_prediction = predictions.get(case_id)
        predicted = normalize_sequence(raw_prediction)
        missing = case_id not in predictions
        valid_alphabet = bool(predicted) and set(predicted) <= STANDARD_AMINO_ACIDS
        length_accuracy = predicted is not None and len(predicted) == len(reference)
        matches = (
            sum(observed == expected for observed, expected in zip(predicted, reference))
            if predicted is not None
            else 0
        )
        recovery = matches / len(reference)
        exact_match = predicted == reference
        if missing:
            status = "missing_prediction"
            error = "No prediction supplied for case"
        elif not valid_alphabet:
            status = "invalid_prediction"
            error = "Prediction is empty or contains non-standard amino-acid symbols"
        else:
            status = "ok"
            error = None
        records.append(
            {
                "task": "inverse_folding",
                "control": control,
                "case_id": case_id,
                "status": status,
                "reference_length": len(reference),
                "predicted_length": len(predicted) if predicted is not None else None,
                "n_matches": matches,
                "sequence_recovery": recovery,
                "valid_alphabet": valid_alphabet,
                "length_accuracy": length_accuracy,
                "exact_match": exact_match,
                "error": error,
            }
        )
    return records


def score_manifest(
    manifest_path: str | Path,
    predictions: Mapping[str, Any] | str | Path,
    control: str = "model",
) -> list[dict[str, Any]]:
    cases = load_manifest(manifest_path)
    if isinstance(predictions, (str, Path)):
        predictions = load_predictions(predictions)
    if not isinstance(predictions, Mapping):
        raise ValueError("predictions must be a mapping or a predictions JSON path")
    return score_cases(cases, predictions, control=control)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--predictions", type=Path, help="JSON mapping case_id to sequence")
    source.add_argument("--control", choices=("native", "random"), help="Run a built-in control")
    parser.add_argument("--seed", type=int, default=0, help="Random-control seed")
    parser.add_argument("--output", type=Path, default=Path("results/inverse_folding_results.csv"))
    args = parser.parse_args(argv)

    try:
        cases = load_manifest(args.manifest)
        if args.control == "native":
            predictions = native_predictions(cases)
        elif args.control == "random":
            predictions = random_predictions(cases, seed=args.seed)
        else:
            predictions = load_predictions(args.predictions)
        records = score_cases(cases, predictions, control=args.control or "model")
        output = write_records(records, args.output)
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    summary = {
        "output": str(output),
        "n_cases": len(records),
        "mean_sequence_recovery": float(np.mean([row["sequence_recovery"] for row in records]))
        if records
        else None,
        "n_exact_matches": sum(row["exact_match"] for row in records),
    }
    print(json.dumps(summary, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
