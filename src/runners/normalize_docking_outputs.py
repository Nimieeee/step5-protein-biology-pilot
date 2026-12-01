#!/usr/bin/env python3
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", default="runs/S5PB-PILOT-001")
    args = parser.parse_args()
    manifest = json.loads((ROOT / "datasets/manifests/docking.json").read_text())["cases"]
    predictions = ROOT / args.run_dir / "blind_docking/predictions"
    copied = []
    for case in manifest:
        case_id = case["case_id"]
        destination = predictions / f"{case_id}.sdf"
        if destination.exists():
            continue
        matches = sorted(predictions.glob(f"{case_id}_*.sdf"))
        if matches:
            shutil.copy2(matches[0], destination)
            copied.append({"case_id": case_id, "source": matches[0].name, "destination": destination.name})
    print(json.dumps({"copied": copied, "n_copied": len(copied)}, indent=2))


if __name__ == "__main__":
    main()
