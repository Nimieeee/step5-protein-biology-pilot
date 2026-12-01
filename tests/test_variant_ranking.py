from __future__ import annotations

import pytest

from src.scorers.variant_ranking import (
    experimental_order_predictions,
    random_predictions,
    score_cases,
    score_manifest,
)


def test_experimental_order_control_passes(variant_manifest):
    path, sets = variant_manifest
    records = score_manifest(path, experimental_order_predictions(sets), control="experimental_order")
    assert all(row["valid_permutation"] for row in records)
    assert all(row["spearman"] == pytest.approx(1.0) for row in records)
    assert all(row["top_10_enrichment"] == 1.0 for row in records)
    assert all(row["positive_spearman"] for row in records)


def test_seeded_random_control_fails(variant_manifest):
    path, sets = variant_manifest
    records = score_manifest(path, random_predictions(sets, seed=4), control="random")
    assert all(row["valid_permutation"] for row in records)
    assert all(row["spearman"] < 0 for row in records)
    assert all(row["top_10_enrichment"] < 1.0 for row in records)
    assert all(not row["positive_spearman"] for row in records)


@pytest.mark.parametrize(
    "ranking",
    [
        ["s0_v00", "s0_v00"],
        ["s0_v00"],
        ["s0_v00", "unknown"],
        "s0_v00",
        [["s0_v00"]],
        None,
    ],
)
def test_invalid_permutations_fail(variant_manifest, ranking):
    _, sets = variant_manifest
    row = score_cases(sets[:1], {"set_0": ranking})[0]
    assert row["status"] == "invalid_prediction"
    assert not row["valid_permutation"]
    assert row["spearman"] is None
    assert row["top_10_enrichment"] is None


def test_missing_and_constant_score_handling(variant_manifest):
    _, sets = variant_manifest
    missing = score_cases(sets[:1], {})[0]
    assert missing["status"] == "missing_prediction"
    assert not missing["valid_permutation"]

    constant_set = {
        **sets[0],
        "variants": [{**variant, "experimental_score": 1.0} for variant in sets[0]["variants"]],
    }
    row = score_cases([constant_set], experimental_order_predictions([constant_set]))[0]
    assert row["valid_permutation"]
    assert row["status"] == "undefined_metric"
    assert row["spearman"] is None
    assert row["top_10_enrichment"] == 1.0
