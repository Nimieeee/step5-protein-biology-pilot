# Project summary: Step 5 and Step 5 Preview protein-biology pilot

Date: 2026-12-01

## Scope

This project tested Step 5 and Step 5 Preview on protein-modeling tasks inspired by the GPT-6 protein-biology paper, then used Mol-1 as an independent structural validator and specialized docking baseline.

Model labels are user-reported for coding-agent subagents and API-verified for direct repair calls. Exact checkpoints were not independently verified for the original subagent pilots.

## Completed experiments

1. Fixed-backbone inverse folding on 10 RCSB chains.
2. Variant-effect ranking on 10 sets of 50 MegaScale variants.
3. Blind small-molecule docking on 20 PoseBusters cases.
4. Mol-1 structural validation of both sequence sets.
5. Mol-1 docking baseline on 18 valid cases, with two OOM failures.
6. Reasoning-matched docking repair on three cases for both models.

## Headline results

| Experiment | Step 5 | Step 5 Preview | Mol-1 |
|---|---:|---:|---:|
| Inverse-folding recovery | 0.1068 | 0.1234 | Not applicable |
| Structural matches <= 2 A | 0/10 | 1/10 | Not applicable |
| Variant-ranking Spearman | 0.1881 | 0.2400 | Not applicable |
| Docking successes | 0/20 | 0/20 | 10/18 valid |
| Repair successes | 0/3 | 0/3 | Not tested |
| Repair median RMSD | 29.61 A | 38.40 A | Not tested |

## Interpretation

- Step 5 and Preview showed weak sequence-level and variant-ranking signal.
- Neither model demonstrated reliable protein folding or docking in this pilot.
- Preview produced one structurally compatible sequence, but its median structural RMSD was not better.
- Mol-1 was substantially stronger than both language models on valid docking cases.
- In the reasoning-matched repair pilot, Step 5 improved two valid baselines while Preview improved one and worsened two. Neither model achieved a successful repair.

## Key controls

- Hidden reference sequences, variant labels and ligand poses.
- No internet or specialized models during intrinsic generation.
- Native, random, experimental-order and shuffled controls.
- Separate Step 5 and Preview repair lanes.
- Verified API model IDs for repair calls.
- Full raw outputs, scripts, logs and per-case scores retained.

## Limitations

- Small sample sizes.
- Original subagent checkpoints were not independently verified.
- Preview variant ranking used two prompt conditions.
- Several generated scripts required debugging.
- Two Molence docking cases remained out of memory.
- No wet-lab validation.
- No direct GPT-6 comparison.

## Main reports

- `reports/final/PILOT_REPORT.md`
- `reports/final/STEP5_VS_PREVIEW.md`
- `reports/final/STEP5_DOCKING_REPAIR.md`
- `reports/final/DOCKING_REPAIR_COMPARISON.md`

## Public communication

- `reports/PUBLIC_POST_DRAFT.md`
- `reports/PUBLIC_COMMUNICATION_GUIDE.md`

Public materials must not mention AI4S credits, access terms or private communications.

## Recommended next experiment

Run a larger docking repair study with at least 10 cases per model, including cases where both models fail, both succeed and their baseline errors differ. This would test whether the small Step 5 repair advantage replicates.
