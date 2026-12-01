"""Score ordered protein-variant rankings.

Predictions are best-first: rank 1 is the variant predicted to have the highest
experimental score. Top-10 enrichment is recall at k, where k=min(10, n_variants).
Experimental ties at the cutoff are ordered by variant_id for reproducibility.

CLI: python -m src.scorers.variant_ranking MANIFEST --predictions FILE --output FILE
Controls: --control experimental_order or --control random (with --seed).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Mapping

import numpy as np
from scipy.stats import spearmanr

from .common import load_json, require_unique_ids, resolve_path, write_records

_MISSING = object()


def _finite_score(value: Any, set_id: str, variant_id: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Variant {variant_id!r} in set {set_id!r} needs a numeric experimental_score")
    score = float(value)
    if not math.isfinite(score):
        raise ValueError(f"Variant {variant_id!r} in set {set_id!r} has a non-finite experimental_score")
    return score


def load_manifest(path: str | Path) -> list[dict[str, Any]]:
    data = load_json(path)
    if not isinstance(data, dict) or not isinstance(data.get("sets"), list):
        raise ValueError("Manifest must be an object containing a 'sets' list")
    sets = data["sets"]
    require_unique_ids(sets, "set_id", "set")
    validated: list[dict[str, Any]] = []
    base_dir = Path(path).resolve().parent
    for item in sets:
        if not isinstance(item, dict):
            raise ValueError("Each set must be an object")
        set_id = item["set_id"]
        wild_type = item.get("wild_type_sequence")
        variants = item.get("variants")
        if (not isinstance(wild_type, str) or not wild_type.strip()) or not isinstance(variants, list):
            input_path = item.get("input_path")
            reference_path = item.get("reference_path")
            if not isinstance(input_path, str) or not isinstance(reference_path, str):
                raise ValueError(f"Set {set_id!r} needs inline variants or input_path and reference_path")
            agent_input = load_json(resolve_path(base_dir, input_path))
            reference = load_json(resolve_path(base_dir, reference_path))
            wild_type = agent_input.get("wild_type_sequence")
            variants = agent_input.get("variants")
            labels = {entry["variant_id"]: entry["score"] for entry in reference.get("labels", [])}
            if not isinstance(variants, list):
                raise ValueError(f"Set {set_id!r} input has no variants list")
            variants = [
                {**variant, "experimental_score": labels.get(variant.get("variant_id"))}
                for variant in variants
            ]
        if not isinstance(wild_type, str) or not wild_type.strip():
            raise ValueError(f"Set {set_id!r} must have a non-empty wild_type_sequence")
        if not isinstance(variants, list) or not variants:
            raise ValueError(f"Set {set_id!r} must contain a non-empty variants list")
        require_unique_ids(variants, "variant_id", "variant")
        clean_variants: list[dict[str, Any]] = []
        for variant in variants:
            if not isinstance(variant, dict):
                raise ValueError("Each variant must be an object")
            variant_id = variant["variant_id"]
            sequence = variant.get("sequence")
            if not isinstance(sequence, str) or not sequence.strip():
                raise ValueError(f"Variant {variant_id!r} in set {set_id!r} needs a sequence")
            clean_variants.append(
                {
                    **variant,
                    "experimental_score": _finite_score(
                        variant.get("experimental_score"), set_id, variant_id
                    ),
                }
            )
        validated.append({**item, "variants": clean_variants})
    return validated


def load_predictions(path: str | Path) -> dict[str, Any]:
    predictions = load_json(path)
    if not isinstance(predictions, dict):
        raise ValueError("Predictions JSON must map set_id to an ordered list of variant_ids")
    return predictions


def experimental_order_predictions(sets: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Return the experimental ordering as a positive control."""
    return {
        item["set_id"]: [
            variant["variant_id"]
            for variant in sorted(
                item["variants"], key=lambda entry: (-entry["experimental_score"], entry["variant_id"])
            )
        ]
        for item in sets
    }


def random_predictions(
    sets: list[dict[str, Any]], seed: int = 0
) -> dict[str, list[str]]:
    """Return an independent uniform permutation for every set."""
    rng = np.random.default_rng(seed)
    return {
        item["set_id"]: rng.permutation([variant["variant_id"] for variant in item["variants"]]).tolist()
        for item in sets
    }


def _score_set(item: dict[str, Any], ranking: Any, control: str) -> dict[str, Any]:
    set_id = item["set_id"]
    variants = item["variants"]
    variant_ids = [variant["variant_id"] for variant in variants]
    valid_permutation = (
        isinstance(ranking, (list, tuple))
        and all(isinstance(variant_id, str) for variant_id in ranking)
        and len(ranking) == len(variant_ids)
        and len(set(ranking)) == len(ranking)
        and set(ranking) == set(variant_ids)
    )
    missing = ranking is _MISSING
    base = {
        "task": "variant_ranking",
        "control": control,
        "case_id": set_id,
        "set_id": set_id,
        "status": "missing_prediction" if missing else ("ok" if valid_permutation else "invalid_prediction"),
        "n_variants": len(variant_ids),
        "valid_permutation": valid_permutation,
        "spearman": None,
        "positive_spearman": False,
        "top_k": min(10, len(variant_ids)),
        "top_10_enrichment": None,
        "error": None,
    }
    if not valid_permutation:
        base["error"] = (
            "No prediction supplied for set"
            if missing
            else "Prediction must be a permutation containing every variant_id exactly once"
        )
        return base

    scores = np.asarray([variant["experimental_score"] for variant in variants], dtype=float)
    predicted_ranks = np.empty(len(variant_ids), dtype=float)
    for rank, variant_id in enumerate(ranking, start=1):
        # Larger values must mean better predictions to correlate positively
        # with larger experimental scores; rank 1 is best-first.
        predicted_ranks[variant_ids.index(variant_id)] = len(variant_ids) - rank + 1
    if len(variant_ids) >= 2 and np.ptp(scores) > 0:
        correlation = float(spearmanr(scores, predicted_ranks).statistic)
        if math.isfinite(correlation):
            base["spearman"] = correlation
            base["positive_spearman"] = correlation > 0
    if base["spearman"] is None:
        base["status"] = "undefined_metric"
        base["error"] = "Spearman is undefined for fewer than two variants or constant scores"

    experimental_top = {
        variant["variant_id"]
        for variant in sorted(variants, key=lambda entry: (-entry["experimental_score"], entry["variant_id"]))[
            : base["top_k"]
        ]
    }
    predicted_top = set(ranking[: base["top_k"]])
    base["top_10_enrichment"] = len(experimental_top & predicted_top) / base["top_k"]
    return base


def score_cases(
    sets: list[dict[str, Any]],
    predictions: Mapping[str, Any],
    control: str = "model",
) -> list[dict[str, Any]]:
    set_ids = {item["set_id"] for item in sets}
    unexpected = set(predictions) - set_ids
    if unexpected:
        raise ValueError(f"Predictions contain unknown set_ids: {sorted(unexpected)}")
    return [_score_set(item, predictions.get(item["set_id"], _MISSING), control) for item in sets]


def score_manifest(
    manifest_path: str | Path,
    predictions: Mapping[str, Any] | str | Path,
    control: str = "model",
) -> list[dict[str, Any]]:
    sets = load_manifest(manifest_path)
    if isinstance(predictions, (str, Path)):
        predictions = load_predictions(predictions)
    if not isinstance(predictions, Mapping):
        raise ValueError("predictions must be a mapping or a predictions JSON path")
    return score_cases(sets, predictions, control=control)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--predictions", type=Path, help="JSON mapping set_id to ordered variant_ids")
    source.add_argument("--control", choices=("experimental_order", "random"))
    parser.add_argument("--seed", type=int, default=0, help="Random-control seed")
    parser.add_argument("--output", type=Path, default=Path("results/variant_ranking_results.csv"))
    args = parser.parse_args(argv)

    try:
        sets = load_manifest(args.manifest)
        if args.control == "experimental_order":
            predictions = experimental_order_predictions(sets)
        elif args.control == "random":
            predictions = random_predictions(sets, seed=args.seed)
        else:
            predictions = load_predictions(args.predictions)
        records = score_cases(sets, predictions, control=args.control or "model")
        output = write_records(records, args.output)
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    correlations = [row["spearman"] for row in records if row["spearman"] is not None]
    summary = {
        "output": str(output),
        "n_sets": len(records),
        "n_valid_permutations": sum(row["valid_permutation"] for row in records),
        "mean_spearman": float(np.mean(correlations)) if correlations else None,
        "mean_top_10_enrichment": float(
            np.mean([row["top_10_enrichment"] for row in records if row["top_10_enrichment"] is not None])
        )
        if any(row["top_10_enrichment"] is not None for row in records)
        else None,
    }
    print(json.dumps(summary, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
