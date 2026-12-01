"""Shared manifest and result-file utilities."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable

STANDARD_AMINO_ACIDS = frozenset("ACDEFGHIKLMNPQRSTVWY")


def load_json(path: str | Path) -> Any:
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def resolve_path(base_dir: str | Path, value: str | Path) -> Path:
    path = Path(value).expanduser()
    if path.is_absolute():
        return path.resolve()
    base_candidate = (Path(base_dir) / path).resolve()
    if base_candidate.exists():
        return base_candidate
    workspace_candidate = (Path.cwd() / path).resolve()
    if workspace_candidate.exists():
        return workspace_candidate
    return base_candidate


def require_unique_ids(items: Iterable[dict[str, Any]], key: str, label: str) -> None:
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError(f"Each {label} entry must be an object")
        value = item.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Each {label} entry must have a non-empty string {key!r}")
        if value in seen:
            raise ValueError(f"Duplicate {key}: {value!r}")
        seen.add(value)


def normalize_sequence(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    return value.strip().upper()


def _csv_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True)
    return value


def write_records(
    records: list[dict[str, Any]],
    output_path: str | Path,
    output_format: str | None = None,
) -> Path:
    """Write per-case records as CSV or a JSON list, inferring from the suffix."""
    path = Path(output_path)
    suffix = path.suffix.lower()
    output_format = (output_format or ("json" if suffix == ".json" else "csv")).lower()
    if output_format not in {"csv", "json"}:
        raise ValueError("output format must be 'csv' or 'json'")
    path.parent.mkdir(parents=True, exist_ok=True)

    if output_format == "json":
        with path.open("w", encoding="utf-8") as handle:
            json.dump(records, handle, indent=2, allow_nan=False)
            handle.write("\n")
        return path

    fieldnames = list(records[0]) if records else []
    for record in records[1:]:
        for key in record:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows({key: _csv_value(record.get(key)) for key in fieldnames} for record in records)
    return path
