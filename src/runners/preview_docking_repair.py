#!/usr/bin/env python3
import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs/S5PB-DOCK-REPAIR-001/preview"
ENDPOINT = "https://api.stepfun.ai/step_plan/v1/chat/completions"
MODEL = "step-5-preview"

SYSTEM_PROMPT = """You are Step 5 Preview, a scientific coding agent performing a docking repair task.
Output only a complete Python script under 300 lines. Do not include explanations outside the script.
The script may use Python, RDKit, NumPy and SciPy. It must not access the internet, call any model API, use Step 5 outputs, use Mol-1 outputs, use reference ligand coordinates, or read private labels.
The script must read only the declared receptor PDB, ligand SMILES and Preview baseline SDF. It must write one revised single-record SDF to the declared output path in the receptor coordinate frame.
Preserve the input molecular graph and stereochemistry. Fix severe clashes if present. Improve the pose using receptor geometry and general chemical reasoning. Do not fabricate a score or claim success."""

PROJECT_BRIEF = """Project brief:
We are evaluating whether Step 5 Preview can repair failed protein-ligand docking poses using deterministic scorer feedback. The broader project compares Step 5 and Step 5 Preview, but this run is strictly Preview-only. Your job is to revise only the supplied Preview baseline pose. Success means a lower receptor-aligned ligand RMSD, ideally <= 2 angstrom, while preserving the ligand graph, stereochemistry, chemical validity and physical validity. Do not use Step 5 or Mol-1 outputs."""


def extract_code(content: str) -> str:
    fenced = re.findall(r"```python\s*(.*?)```", content, flags=re.DOTALL)
    if fenced:
        return fenced[0].strip() + "\n"
    if "```" in content:
        return content.split("```", 2)[1].strip() + "\n"
    return content.strip() + "\n"


def stream_completion(headers, payload):
    last_error = None
    for attempt in range(1, 4):
        try:
            with requests.post(ENDPOINT, headers=headers, json=payload, stream=True, timeout=(30, 900)) as response:
                response.raise_for_status()
                model = None
                request_id = None
                usage = None
                content_parts = []
                for line in response.iter_lines(decode_unicode=True):
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    chunk = json.loads(data)
                    model = chunk.get("model", model)
                    request_id = chunk.get("id", request_id)
                    usage = chunk.get("usage", usage)
                    for choice in chunk.get("choices", []):
                        delta = choice.get("delta", {})
                        if delta.get("content"):
                            content_parts.append(delta["content"])
                content = "".join(content_parts)
                if not content:
                    raise RuntimeError("Streaming response contained no content")
                return {"id": request_id, "model": model, "choices": [{"message": {"content": content}}], "usage": usage}
        except Exception as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(2 * attempt)
    raise last_error


def main() -> None:
    features = json.loads((RUN / "inputs/baseline_features.json").read_text())
    key = os.environ.get("STEPFUN_API_KEY")
    if not key:
        raise RuntimeError("Set STEPFUN_API_KEY before running repair generation")
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    for case_id in ["DOCK_002", "DOCK_008", "DOCK_019"]:
        item = features[case_id]
        output_sdf = RUN / "outputs" / f"{case_id}.sdf"
        prompt = f"""{PROJECT_BRIEF}

Write a concise, complete Python script under 300 lines to repair the Preview ligand pose for {case_id}.

Case data:
{json.dumps(item, indent=2)}

Required output path:
{output_sdf}

The script must load the receptor, ligand SMILES and Preview baseline SDF, diagnose the baseline failure, and write a revised pose to the required output path. The baseline RMSD is a deterministic scorer result. A lower RMSD is better, but you must not access the reference pose. Use a simple deterministic receptor-aware search with clear array shapes. Output only the complete Python script.
"""
        prompt_hash = hashlib.sha256(prompt.encode()).hexdigest()
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 32000,
            "reasoning_effort": "medium",
            "stream": True,
        }
        started = datetime.now(timezone.utc).isoformat()
        data = stream_completion(headers, payload)
        content = data["choices"][0]["message"].get("content", "")
        (RUN / "raw" / f"{case_id}_response.txt").write_text(content)
        (RUN / "raw" / f"{case_id}.json").write_text(json.dumps(data, indent=2) + "\n")
        code = extract_code(content)
        code_path = RUN / "code" / f"{case_id}_repair.py"
        code_path.write_text(code)
        record = {
            "experiment_id": "S5PB-DOCK-REPAIR-001",
            "run_id": f"S5PB-DOCK-REPAIR-001-preview-{case_id}",
            "task": "blind_docking_repair",
            "model_id": data.get("model"),
            "model_verified": data.get("model") == MODEL,
            "request_id": data.get("id"),
            "started_at": started,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "prompt_sha256": prompt_hash,
            "project_brief_included": True,
            "baseline_sdf": item["baseline_sdf"],
            "receptor_path": item["receptor_path"],
            "output_sdf": str(output_sdf.relative_to(ROOT)),
            "code_path": str(code_path.relative_to(ROOT)),
            "usage": data.get("usage"),
            "status": "code_generated",
        }
        (RUN / "run_records" / f"{case_id}.json").write_text(json.dumps(record, indent=2) + "\n")
        print(json.dumps({"case_id": case_id, "model": data.get("model"), "code_path": str(code_path), "lines": len(code.splitlines()), "content_characters": len(content)}, indent=2))


if __name__ == "__main__":
    main()
