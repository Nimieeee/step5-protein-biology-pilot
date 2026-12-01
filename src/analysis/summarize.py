"""Aggregate per-case scorer CSV/JSON files and report uncertainty.

CLI: python -m src.analysis.summarize INPUT [INPUT ...] --output results/master_results.csv
Inputs may be files or directories. Directories are searched recursively for
CSV/JSON scorer outputs; master tables and summary JSON files are skipped.

Proportions use Wilson 95% intervals. Missing boolean outcomes count as failures
so every started case remains in the denominator. Spearman summaries use a
bootstrap interval for the mean correlation; RMSD summaries use a bootstrap
interval for the median.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import NormalDist
from typing import Any, Iterable

import numpy as np

from src.scorers.common import write_records

BOOLEAN_FIELDS = frozenset(
    {
        "valid_alphabet",
        "length_accuracy",
        "exact_match",
        "valid_permutation",
        "positive_spearman",
        "chemical_valid",
        "physical_valid",
        "success",
        "docking_success",
        "symmetry_aware",
    }
)
NUMERIC_FIELDS = frozenset(
    {
        "reference_length",
        "predicted_length",
        "n_matches",
        "sequence_recovery",
        "n_variants",
        "top_k",
        "spearman",
        "spearman_correlation",
        "top_10_enrichment",
        "heavy_atom_rmsd",
        "rmsd",
        "atom_count",
        "symmetry_match_count",
        "rmsd_threshold",
    }
)
TEXT_FIELDS = frozenset(
    {
        "task",
        "control",
        "case_id",
        "set_id",
        "status",
        "error",
        "source_file",
        "variant_id",
        "model_label",
    }
)
_MISSING_STRINGS = frozenset({"", "na", "n/a", "nan", "none", "null"})


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip().lower() in _MISSING_STRINGS)


def _as_bool(value: Any, field: str, source: Path) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in {0, 1}:
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "yes", "1"}:
            return True
        if normalized in {"false", "no", "0"}:
            return False
    raise ValueError(f"Invalid boolean {field}={value!r} in {source}")


def _as_float(value: Any, field: str, source: Path) -> float | None:
    if _is_missing(value):
        return None
    if isinstance(value, bool):
        raise ValueError(f"Invalid numeric {field}={value!r} in {source}")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric {field}={value!r} in {source}") from exc
    return number if math.isfinite(number) else None


def _infer_task(record: dict[str, Any]) -> str:
    if "sequence_recovery" in record:
        return "inverse_folding"
    if "spearman" in record or "spearman_correlation" in record or "valid_permutation" in record:
        return "variant_ranking"
    if "heavy_atom_rmsd" in record or "rmsd" in record or "chemical_valid" in record:
        return "docking"
    raise ValueError("Cannot infer task; each record needs a task or task-specific metric")


def _records_from_json(data: Any, source: Path) -> list[dict[str, Any]]:
    if isinstance(data, list):
        records = data
    elif isinstance(data, dict):
        for key in ("results", "cases", "records"):
            if isinstance(data.get(key), list):
                records = data[key]
                break
        else:
            if "case_id" in data or "set_id" in data:
                records = [data]
            elif data and all(isinstance(value, dict) for value in data.values()):
                records = [{"case_id": key, **value} for key, value in data.items()]
            else:
                raise ValueError(f"JSON must contain a record list or case_id mapping: {source}")
    else:
        raise ValueError(f"Unsupported JSON result structure: {source}")
    if not all(isinstance(record, dict) for record in records):
        raise ValueError(f"Every JSON result must be an object: {source}")
    return records


def _read_file(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".json":
        with path.open(encoding="utf-8") as handle:
            return _records_from_json(json.load(handle), path)
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _normalize_record(raw: dict[str, Any], source: Path) -> dict[str, Any]:
    record = dict(raw)
    case_id = record.get("case_id") or record.get("set_id")
    if _is_missing(case_id):
        raise ValueError(f"Result needs case_id or set_id: {source}")
    record["case_id"] = str(case_id)
    record["task"] = str(record.get("task") or _infer_task(record))
    record["control"] = str(record.get("control") or "model")
    record["status"] = str(record.get("status") or "ok")
    record["source_file"] = str(source.resolve())

    for field in BOOLEAN_FIELDS:
        if field in record:
            record[field] = None if _is_missing(record[field]) else _as_bool(record[field], field, source)
    for field in NUMERIC_FIELDS:
        if field in record:
            record[field] = _as_float(record[field], field, source)
    return record


def discover_files(inputs: Iterable[str | Path], output_path: str | Path) -> list[Path]:
    output = Path(output_path).resolve()
    files: set[Path] = set()
    for value in inputs:
        path = Path(value).expanduser()
        if path.is_dir():
            candidates = path.rglob("*")
        elif path.is_file():
            candidates = [path]
        else:
            raise FileNotFoundError(f"Input not found: {path}")
        for candidate in candidates:
            if not candidate.is_file() or candidate.suffix.lower() not in {".csv", ".json"}:
                continue
            if candidate.resolve() == output or candidate.name == "master_results.csv":
                continue
            if candidate.suffix.lower() == ".json" and (
                candidate.name.lower().startswith("summary") or candidate.name.lower().endswith("_summary.json")
            ):
                continue
            files.add(candidate.resolve())
    return sorted(files)


def load_records(inputs: Iterable[str | Path], output_path: str | Path) -> tuple[list[dict[str, Any]], int]:
    files = discover_files(inputs, output_path)
    records: list[dict[str, Any]] = []
    for path in files:
        records.extend(_normalize_record(raw, path) for raw in _read_file(path))
    if not records:
        raise ValueError("No per-case result records found")

    protected = TEXT_FIELDS | BOOLEAN_FIELDS | NUMERIC_FIELDS
    for field in sorted(set().union(*(record.keys() for record in records)) - protected):
        values = [record.get(field) for record in records if not _is_missing(record.get(field))]
        if not values:
            continue
        try:
            converted = [float(value) for value in values]
        except (TypeError, ValueError):
            continue
        if all(math.isfinite(value) for value in converted):
            for record in records:
                value = record.get(field)
                record[field] = None if _is_missing(value) else float(value)

    seen: set[tuple[str, str, str]] = set()
    for record in records:
        key = (record["task"], record["control"], record["case_id"])
        if key in seen:
            raise ValueError(f"Duplicate result for task/control/case: {key}")
        seen.add(key)
    return records, len(files)


def wilson_interval(successes: int, total: int, confidence: float = 0.95) -> list[float] | None:
    if total < 0 or successes < 0 or successes > total:
        raise ValueError("Wilson interval requires 0 <= successes <= total")
    if total == 0:
        return None
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between zero and one")
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    half_width = z * math.sqrt(proportion * (1 - proportion) / total + z * z / (4 * total * total)) / denominator
    return [max(0.0, center - half_width), min(1.0, center + half_width)]


def bootstrap_interval(
    values: Iterable[float],
    statistic: str = "mean",
    n_resamples: int = 2000,
    seed: int = 0,
) -> list[float] | None:
    array = np.asarray(list(values), dtype=float)
    array = array[np.isfinite(array)]
    if array.size == 0:
        return None
    if n_resamples < 1:
        raise ValueError("n_resamples must be positive")
    if statistic not in {"mean", "median"}:
        raise ValueError("statistic must be 'mean' or 'median'")
    if array.size == 1:
        value = float(array[0])
        return [value, value]
    rng = np.random.default_rng(seed)
    estimates = np.empty(n_resamples, dtype=float)
    reducer = np.mean if statistic == "mean" else np.median
    for start in range(0, n_resamples, 1000):
        stop = min(start + 1000, n_resamples)
        indices = rng.integers(0, array.size, size=(stop - start, array.size))
        estimates[start:stop] = reducer(array[indices], axis=1)
    lower, upper = np.percentile(estimates, [2.5, 97.5])
    return [float(lower), float(upper)]


def _first_present(record: dict[str, Any], fields: tuple[str, ...]) -> float | None:
    for field in fields:
        value = record.get(field)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
            return float(value)
    return None


def build_summary(records: list[dict[str, Any]], n_files: int, n_resamples: int, seed: int) -> dict[str, Any]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        grouped[(record["task"], record["control"])].append(record)

    groups: list[dict[str, Any]] = []
    for (task, control), rows in sorted(grouped.items()):
        rows = sorted(rows, key=lambda row: row["case_id"])
        status_counts = Counter(row["status"] for row in rows)
        proportions: dict[str, Any] = {}
        boolean_fields = sorted(field for field in BOOLEAN_FIELDS if any(field in row for row in rows))
        for field in boolean_fields:
            observed = [row.get(field) for row in rows if isinstance(row.get(field), bool)]
            if not observed:
                continue
            successes = sum(value is True for value in observed)
            proportions[field] = {
                "successes": successes,
                "n": len(rows),
                "n_observed": len(observed),
                "n_missing": len(rows) - len(observed),
                "proportion": successes / len(rows),
                "wilson_95": wilson_interval(successes, len(rows)),
            }

        numeric_metrics: dict[str, Any] = {}
        for field in ("sequence_recovery", "top_10_enrichment"):
            values = [float(row[field]) for row in rows if isinstance(row.get(field), (int, float))]
            if values:
                numeric_metrics[field] = {
                    "n": len(values),
                    "mean": float(np.mean(values)),
                    "median": float(np.median(values)),
                }

        spearman_values = [
            value
            for row in rows
            if (value := _first_present(row, ("spearman", "spearman_correlation"))) is not None
        ]
        spearman_summary = None
        if spearman_values:
            spearman_summary = {
                "n": len(spearman_values),
                "mean": float(np.mean(spearman_values)),
                "median": float(np.median(spearman_values)),
                "bootstrap_95_mean": bootstrap_interval(
                    spearman_values, statistic="mean", n_resamples=n_resamples, seed=seed
                ),
            }

        rmsd_values = [
            value
            for row in rows
            if (value := _first_present(row, ("heavy_atom_rmsd", "rmsd"))) is not None
        ]
        rmsd_summary = None
        if rmsd_values:
            rmsd_summary = {
                "n": len(rmsd_values),
                "median": float(np.median(rmsd_values)),
                "bootstrap_95_median": bootstrap_interval(
                    rmsd_values, statistic="median", n_resamples=n_resamples, seed=seed
                ),
            }

        groups.append(
            {
                "task": task,
                "control": control,
                "n_cases": len(rows),
                "status_counts": dict(sorted(status_counts.items())),
                "proportions": proportions,
                "numeric_metrics": numeric_metrics,
                "spearman": spearman_summary,
                "median_rmsd": rmsd_summary,
            }
        )
    return {"n_files": n_files, "n_cases": len(records), "groups": groups}


def summarize(
    inputs: Iterable[str | Path],
    output_path: str | Path = "results/master_results.csv",
    n_resamples: int = 2000,
    seed: int = 0,
) -> tuple[Path, dict[str, Any]]:
    records, n_files = load_records(inputs, output_path)
    preferred = [
        "task",
        "control",
        "case_id",
        "set_id",
        "status",
        "source_file",
        "sequence_recovery",
        "valid_alphabet",
        "length_accuracy",
        "exact_match",
        "spearman",
        "valid_permutation",
        "positive_spearman",
        "top_10_enrichment",
        "heavy_atom_rmsd",
        "success",
        "chemical_valid",
        "physical_valid",
        "symmetry_aware",
        "symmetry_match_count",
        "error",
    ]
    remaining = sorted(set().union(*(record.keys() for record in records)) - set(preferred))
    fieldnames = [field for field in preferred if field in remaining or any(field in row for row in records)] + remaining
    ordered_records = [{field: record.get(field) for field in fieldnames} for record in records]
    ordered_records.sort(key=lambda row: (row["task"], row["control"], row["case_id"]))
    master_path = write_records(ordered_records, output_path, output_format="csv")
    summary = build_summary(ordered_records, n_files, n_resamples, seed)
    summary["master_results"] = str(master_path)
    return master_path, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="Per-case CSV/JSON files or directories")
    parser.add_argument("--output", type=Path, default=Path("results/master_results.csv"))
    parser.add_argument("--bootstrap", type=int, default=2000, help="Bootstrap resamples")
    parser.add_argument("--seed", type=int, default=0, help="Bootstrap seed")
    args = parser.parse_args(argv)
    try:
        _, summary = summarize(args.inputs, args.output, n_resamples=args.bootstrap, seed=args.seed)
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    print(json.dumps(summary, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
