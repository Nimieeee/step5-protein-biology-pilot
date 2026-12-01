# Post visuals

## 0. Overall model comparison

File: `00_model_comparison_summary.png`

Use for: the opening post or final summary.

Caption: Step 5 and Preview showed weak sequence and ranking signals, while Mol-1 was substantially stronger on valid docking cases. Mol-1 was used only as a specialised validator/baseline.

## 1. Inverse folding: Step 5 versus Preview

File: `01_inverse_folding_step5_vs_preview.png`

Use for: native sequence recovery comparison.

Caption: Step 5 averaged 10.7% recovery and Preview 12.3%. The paired difference was not decisive.

## 2. Variant ranking: Step 5 versus Preview

File: `02_variant_ranking_step5_vs_preview.png`

Use for: Spearman correlation across 10 variant sets.

Caption: Preview scored higher overall, but the result was prompt-sensitive. On the identical original-prompt subset, Step 5 performed better on 4 of 5 sets.

## 3. Docking: Step 5 versus Preview

File: `03_docking_step5_vs_preview.png`

Use for: paired docking RMSD on cases where both models produced scored poses.

Caption: Both models scored 0/20 successes. Preview produced valid outputs more consistently, but valid molecules were not correct binding poses.

## 4. Mol-1 structural validation

File: `04_molence_structural_validation.png`

Use for: C-alpha RMSD after Mol-1 refolding.

Caption: Preview produced one structural match out of 10; Step 5 produced none. Preview's median RMSD was not better.

## 5. Step 5 versus Mol-1 docking

File: `05_step5_vs_mol1_docking.png`

Use for: specialized baseline comparison on 18 valid cases.

Caption: Mol-1 achieved 10/18 successes with a median RMSD of 1.67 angstrom. Step 5 achieved 0/20 in the original pilot.

## 6. Docking repair: Step 5 versus Preview

File: `06_docking_repair_step5_vs_preview.png`

Use for: reasoning-matched repair comparison.

Caption: Step 5 improved two valid baselines; Preview improved one case and worsened two. Neither model produced a successful repaired pose.

## Posting rules

- Do not mention AI4S credits or access terms.
- Do not claim GPT-6 parity or superiority.
- Include sample sizes and limitations.
- Link the full report.
- Prefer these generated figures over platform screenshots.
