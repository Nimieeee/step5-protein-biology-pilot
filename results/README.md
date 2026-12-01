# Results

This directory contains aggregate and per-case results only. Raw model outputs, private labels and large structure files are excluded.

## Structure

- `master_results.csv`: combined Step 5 control and model results.
- `step5/`: Step 5 pilot scores and Mol-1 validation results.
- `preview/`: Step 5 Preview pilot scores and Mol-1 validation results.
- `repair/`: reasoning-matched docking repair results for both models.
- `comparisons/`: paired model comparisons.
- `summaries/`: JSON summaries with confidence intervals.

## Interpretation

Read these results together with `reports/final/PROJECT_SUMMARY.md`. Small sample sizes and unverified original subagent checkpoints limit generalization.
