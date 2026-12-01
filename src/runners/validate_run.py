#!/usr/bin/env python3
import argparse
import hashlib
import json
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_record")
    args = parser.parse_args()

    record_path = Path(args.run_record).resolve()
    record = json.loads(record_path.read_text())
    schema = json.loads((ROOT / "protocols/run_record.schema.json").read_text())
    jsonschema.validate(record, schema)

    prompt_path = Path(record["prompt_path"])
    if not prompt_path.is_absolute():
        prompt_path = ROOT / prompt_path
    actual_hash = sha256(prompt_path)
    if actual_hash != record["prompt_sha256"]:
        raise SystemExit(f"Prompt hash mismatch: {actual_hash} != {record['prompt_sha256']}")

    config_path = ROOT / "configs/pilot.yaml"
    config = yaml.safe_load(config_path.read_text())
    expected_label = (
        config["preview_model_label"]
        if record["experiment_id"] == "S5PB-PREVIEW-PILOT-001"
        else config["model_label"]
    )
    if record["model_label"] != expected_label:
        raise SystemExit("Model label does not match pilot configuration")

    print(json.dumps({"valid": True, "run_id": record["run_id"], "prompt_sha256": actual_hash}, indent=2))


if __name__ == "__main__":
    main()
