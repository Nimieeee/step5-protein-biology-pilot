#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
PY="$ROOT/.venv/bin/python"
RUN="runs/S5PB-PREVIEW-PILOT-001"
SCORES="$RUN/scores"
mkdir -p "$SCORES"

"$PY" -m src.scorers.inverse_folding datasets/manifests/inverse_folding.json \
  --predictions "$RUN/inverse_folding/predictions.json" \
  --output "$SCORES/inverse_folding_model.csv"

"$PY" -m src.scorers.variant_ranking datasets/manifests/variant_ranking.json \
  --predictions "$RUN/variant_ranking/predictions.json" \
  --output "$SCORES/variant_ranking_model.csv"

"$PY" src/runners/normalize_docking_outputs.py --run-dir "$RUN"

"$PY" -m src.scorers.docking datasets/manifests/docking.json \
  --predictions-dir "$RUN/blind_docking/predictions" \
  --output "$SCORES/docking_model.csv"

"$PY" -m src.analysis.compare_models \
  --step5-dir runs/S5PB-PILOT-001/scores \
  --preview-dir "$SCORES" \
  --output-dir results/comparisons
