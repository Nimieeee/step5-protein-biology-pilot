#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs/S5PB-PREVIEW-PILOT-001/variant_ranking"


def main() -> None:
    merged = json.loads((RUN / "predictions_part2.json").read_text())
    conditions = {set_id: "frozen_original_prompt" for set_id in merged}
    for index in range(1, 6):
        set_id = f"VR_{index:03d}"
        part = json.loads((RUN / f"{set_id}_fast_heuristic.json").read_text())
        merged.update(part)
        conditions[set_id] = "fast_heuristic_prompt_due_output_limit"

    expected = {f"VR_{index:03d}" for index in range(1, 11)}
    if set(merged) != expected:
        raise ValueError(f"Expected sets {sorted(expected)}, found {sorted(merged)}")

    for set_id in sorted(expected):
        input_files = list((ROOT / "datasets/raw/variant_ranking/input").glob(f"{set_id}_*.json"))
        if len(input_files) != 1:
            raise ValueError(f"Expected one input for {set_id}")
        agent_input = json.loads(input_files[0].read_text())
        expected_ids = {variant["variant_id"] for variant in agent_input["variants"]}
        ranking = merged[set_id]
        if len(ranking) != 50 or set(ranking) != expected_ids:
            raise ValueError(f"Invalid ranking for {set_id}")
        if len(set(ranking)) != len(ranking):
            raise ValueError(f"Duplicate variant IDs in {set_id}")

    (RUN / "predictions.json").write_text(json.dumps(merged, indent=2) + "\n")
    (RUN / "prompt_conditions.json").write_text(json.dumps(conditions, indent=2) + "\n")
    print(json.dumps({"output": str(RUN / "predictions.json"), "n_sets": len(merged), "conditions": conditions}, indent=2))


if __name__ == "__main__":
    main()
