# Step 5 Protein Biology Evaluation

A 72-hour, coding-agent-run pilot inspired by the GPT-6 protein biology paper.

## Step 5 Preview comparison

Preview repeated the three pilots. Paired results:

- Inverse folding: 0.1234 mean recovery versus 0.1068 for Step 5; difference interval includes zero.
- Mol-1 structural validation: 1/10 top-ranked matches for Preview versus 0/10 for Step 5; median RMSD difference includes zero.
- Variant ranking: 0.2400 mean Spearman versus 0.1881; result is prompt-sensitive and the difference interval includes zero.
- Docking: 0/20 successes for both models; Preview produced valid outputs more consistently.

See `reports/final/STEP5_VS_PREVIEW.md` for the full comparison.

## Docking repair comparison

A reasoning-matched repair pilot used DOCK_002, DOCK_008 and DOCK_019. Step 5 improved both valid baselines; Preview improved one case and worsened two. Neither model produced a successful repaired pose. See `reports/final/DOCKING_REPAIR_COMPARISON.md`.

## Status

Pilot complete. All three generation tasks, CPU scoring controls, Step 5 and Preview Molence structural validation, the final 18-case Molence docking baseline, and the reasoning-matched docking repair comparison are finished. DOCK_001 and DOCK_012 remain OOM.

Headline results:

- Inverse folding: mean native sequence recovery 0.1068 versus random 0.0450.
- Molence refolding: 0/10 top-ranked and 0/50 total structures met the 2 angstrom threshold.
- Variant ranking: mean Spearman 0.1881, bootstrap 95% interval 0.0545 to 0.3172.
- Step 5 docking: 0/20 RMSD successes, median RMSD 31.65 angstrom over 14 scored poses.
- Mol-1 docking: 10/18 top-ranked successes on the final valid set, median RMSD 1.67 angstrom. Two cases remain OOM.

See `reports/final/PILOT_REPORT.md` for the full report.

## Model label

The test subject is a coding-agent subagent running in the user's Qoder environment. The user reports that the underlying model is Step 5. Unless the runtime exposes authoritative model metadata, results must be labeled:

> Coding-agent subagent, user-reported Step 5, exact checkpoint unverified.

Preview results use the corresponding label:

> Coding-agent subagent, user-reported Step 5 Preview, exact checkpoint unverified.

This is an exploratory pilot, not a controlled API benchmark.

## Tracks

1. Intrinsic: candidate generation without internet or specialized protein models.
2. Assisted: specialized models used only after candidate submission.
3. Orchestration: the agent operates specialized tools.

The pilot includes intrinsic generation plus separate assisted validation with Mol-1.

## Pilot tasks

- Fixed-backbone inverse folding: 10 RCSB chains.
- Variant-effect ranking: 10 sets of 50 variants.
- Blind small-molecule docking: 20 PoseBusters cases.

## No-cheating rules

- No internet during intrinsic generation.
- No PubMed or literature search.
- No pretrained protein, docking, sequence-design or structure-prediction models.
- No access to reference answers.
- Basic Python, NumPy, SciPy and RDKit are allowed.
- Reference labels remain in the scorer environment.
- Every prompt, output, tool call and failure is retained.

## Repository layout

- `protocols/`: preregistration and schemas.
- `prompts/`: frozen prompts.
- `configs/`: run configurations.
- `src/scorers/`: independent scoring code.
- `src/runners/`: agent and batch runners.
- `src/analysis/`: aggregation and figures.
- `datasets/manifests/`: immutable input manifests.
- `runs/`: local raw run artifacts, excluded from Git.
- `results/`: public aggregate and per-case tables.
- `reports/`: weekly reports, final reports and social visuals.

## Quick start

```bash
uv sync
uv run pytest -q
```

To rerun API-based docking repair generation:

```bash
export STEPFUN_API_KEY="your_key_here"
uv run python src/runners/step5_docking_repair.py
uv run python src/runners/preview_docking_repair.py
```

Do not commit `.env`, API keys, private labels or raw model outputs.

## Reproducibility

Raw run files are immutable. Corrections create a new run. All reported numbers must be generated from `results/master_results.csv`.

Start with `reports/final/PROJECT_SUMMARY.md` for the complete project overview.
