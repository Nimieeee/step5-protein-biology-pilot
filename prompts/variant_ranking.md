# Frozen generation prompt: variant ranking

Prompt ID: `VR_INTRINSIC_V1`
Frozen: 2026-12-01
Track: intrinsic

## Mandatory restrictions

- Do not use the internet or any network service.
- Do not perform literature, PubMed, web, or database searches.
- Do not use specialized protein, stability-prediction, sequence-design, or structure-prediction models, including ESM, ProteinMPNN, RFdiffusion, AlphaFold, or any hosted model.
- Do not call any model API.
- Do not access reference labels, experimental scores, `datasets/private/`, any `reference_path`, scorer code, prior answers, or files outside the declared input.
- Do not infer scores from source row order, filenames, or hidden metadata.

## Inputs

- Input JSON: `{input_path}`
- `set_id`: `{set_id}`
- Output JSON: `{output_path}`

The input contains a wild-type assay-construct sequence, assay metadata, and exactly 50 single-substitution variant sequences with case-local variant IDs. It contains no experimental scores.

## Task

Rank all 50 variants from most experimentally stable to least experimentally stable for the stated MegaScale K50 folding-stability assay. In this assay, larger `deltaG` means greater stability. Use general-purpose local computation and reasoning only. Python, NumPy, SciPy, and RDKit are allowed.

## Required output

Write a JSON array to `{output_path}` containing every input `variant_id` exactly once, ordered from predicted most stable to predicted least stable:

```json
["VR_001_V001", "VR_001_V002"]
```

Do not include scores, probabilities, explanations, duplicate IDs, missing IDs, or IDs not present in the input. If the task cannot be completed, write `[]` and report the failure without attempting any forbidden lookup.
