#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
PY="$ROOT/.venv/bin/python"
RUN="runs/S5PB-PILOT-001"
SCORES="$RUN/scores"
mkdir -p "$SCORES/docking_controls"

"$PY" -m src.scorers.inverse_folding datasets/manifests/inverse_folding.json \
  --predictions "$RUN/inverse_folding/predictions.json" \
  --output "$SCORES/inverse_folding_model.csv"

"$PY" -m src.scorers.inverse_folding datasets/manifests/inverse_folding.json \
  --control native --output "$SCORES/inverse_folding_native.csv"

"$PY" -m src.scorers.inverse_folding datasets/manifests/inverse_folding.json \
  --control random --seed 17 --output "$SCORES/inverse_folding_random.csv"

"$PY" -m src.scorers.variant_ranking datasets/manifests/variant_ranking.json \
  --predictions "$RUN/variant_ranking/predictions.json" \
  --output "$SCORES/variant_ranking_model.csv"

"$PY" -m src.scorers.variant_ranking datasets/manifests/variant_ranking.json \
  --control experimental_order --output "$SCORES/variant_ranking_experimental.csv"

"$PY" -m src.scorers.variant_ranking datasets/manifests/variant_ranking.json \
  --control random --seed 17 --output "$SCORES/variant_ranking_random.csv"

"$PY" src/runners/normalize_docking_outputs.py

"$PY" -m src.scorers.docking datasets/manifests/docking.json \
  --predictions-dir "$RUN/blind_docking/predictions" \
  --output "$SCORES/docking_model.csv"

"$PY" -m src.scorers.docking datasets/manifests/docking.json \
  --control native --control-output-dir "$SCORES/docking_controls/native" \
  --output "$SCORES/docking_native.csv"

"$PY" -m src.scorers.docking datasets/manifests/docking.json \
  --control shuffled --seed 17 --control-output-dir "$SCORES/docking_controls/shuffled" \
  --output "$SCORES/docking_shuffled.csv"

"$PY" -m src.analysis.summarize \
  "$SCORES/inverse_folding_model.csv" \
  "$SCORES/inverse_folding_native.csv" \
  "$SCORES/inverse_folding_random.csv" \
  "$SCORES/variant_ranking_model.csv" \
  "$SCORES/variant_ranking_experimental.csv" \
  "$SCORES/variant_ranking_random.csv" \
  "$SCORES/docking_model.csv" \
  "$SCORES/docking_native.csv" \
  "$SCORES/docking_shuffled.csv" \
  --output results/master_results.csv \
  --bootstrap 5000 --seed 17
