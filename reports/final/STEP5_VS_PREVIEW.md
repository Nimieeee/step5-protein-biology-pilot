# Step 5 versus Step 5 Preview: Protein Biology Pilot

Date: 2026-12-01

## Executive summary

Step 5 Preview repeated the same three protein-modeling pilots on the frozen Step 5 inputs.

The paired results do not establish a clear overall capability improvement:

- Preview sequence recovery was slightly higher, but the confidence interval for the difference included zero.
- Preview variant ranking was slightly higher overall, but the result was sensitive to prompt design and the confidence interval included zero.
- Both models failed every blind-docking case.
- Preview produced chemically and physically valid docking outputs more consistently, but validity did not translate into correct poses.
- Mol-1 refolding produced one structural match for Preview and none for Step 5, but the overall RMSD difference was not clear.

The exact model checkpoints were not independently verified. Results are labeled as user-reported Step 5 and Step 5 Preview coding-agent runs.

## Methods

The same datasets, frozen prompts, hidden references and CPU scorers were used for both models. Both sequence sets were also evaluated with Mol-1 using seed 101, automatic MSA and automatic templates.

Exception: Preview variant ranking required two prompt conditions because the original prompt repeatedly exceeded the agent output limit.

- VR_006 to VR_010: original frozen prompt.
- VR_001 to VR_005: fast-heuristic prompt with instructions to avoid lengthy reasoning.

This exception is reported separately and prevents a clean overall ranking comparison.

## Results

| Task | Step 5 | Step 5 Preview | Paired interpretation |
|---|---:|---:|---|
| Inverse-folding mean recovery | 0.1068 | 0.1234 | Difference +0.0167, bootstrap 95% interval -0.0106 to 0.0522 |
| Inverse-folding exact matches | 0/10 | 0/10 | Both weak |
| Mol-1 top-ranked structural matches | 0/10 | 1/10 | One Preview match, but small sample |
| Mol-1 median C-alpha RMSD | 14.01 A | 16.38 A | Difference interval includes zero |
| Mol-1 mean pTM | 0.433 | 0.627 | Preview structures were more globally confident |
| Variant-ranking mean Spearman | 0.1881 | 0.2400 | Difference +0.0519, bootstrap 95% interval -0.0612 to 0.1649 |
| Variant top-10 enrichment | 0.25 | 0.23 | Both near random |
| Docking successes | 0/20 | 0/20 | Both failed |
| Docking chemical validity | 14/20 | 20/20 | Preview more consistent |
| Docking physical validity | 18/20 | 20/20 | Preview more consistent |
| Median paired docking RMSD | 31.65 A | 32.31 A | Difference interval includes zero |

## Inverse folding

Preview won 5 of 10 paired cases, Step 5 won 4, and one tied. The mean difference was small and uncertain.

![Inverse-folding comparison](../../figures/comparisons/inverse_folding_comparison.png)

Interpretation: Preview did not show a decisive sequence-recovery advantage.

## Structural validation with Mol-1

Both sequence sets were refolded with Mol-1. Success was defined as C-alpha RMSD below 2 angstrom between the top-ranked predicted structure and the intended backbone.

| Measure | Step 5 | Step 5 Preview |
|---|---:|---:|
| Top-ranked successes | 0/10 | 1/10 |
| Best-of-five successes | 0/10 | 1/10 |
| Per-sample successes | 0/50 | 5/50 |
| Median top-ranked RMSD | 14.01 A | 16.38 A |
| Mean pLDDT | 85.72 | 87.36 |
| Mean pTM | 0.433 | 0.627 |

Preview's only successful case was IF_009, where all five Mol-1 samples fell below 2 angstrom. Step 5 had no successful case. However, Preview's median RMSD was worse, and the paired difference interval included zero.

![Mol-1 structural comparison](../../figures/comparisons/molence_inverse_folding_comparison.png)

Interpretation: Preview produced one structurally compatible sequence in this pilot, but the overall structural difference is not decisive. Higher pTM indicates more confident global structures, not necessarily the correct requested backbones.

## Variant ranking

Overall, Preview won 6 of 10 sets and Step 5 won 4. The mean difference was not statistically clear.

The prompt-condition split is more informative:

| Condition | Step 5 mean Spearman | Preview mean Spearman | Preview wins |
|---|---:|---:|---:|
| Original prompt, VR_006 to VR_010 | 0.3508 | 0.2465 | 1/5 |
| Fast heuristic, VR_001 to VR_005 | 0.0254 | 0.2335 | 5/5 |

Interpretation: Preview's apparent overall advantage is driven by the fast-heuristic subset. On the identical original prompt subset, Step 5 performed better on 4 of 5 sets. This is strong evidence of prompt sensitivity rather than a robust model-wide improvement.

![Variant-ranking comparison](../../figures/comparisons/variant_ranking_comparison.png)

## Blind docking

Both models scored 0/20 successes. Preview generated valid outputs for all 20 cases, whereas Step 5 produced 14 chemically valid outputs.

On the 14 cases where both models had scored poses:

- Step 5 median RMSD: 31.65 angstrom.
- Preview median RMSD: 32.31 angstrom.
- The difference interval included zero.

![Docking comparison](../../figures/comparisons/docking_comparison.png)

Interpretation: Preview is more reliable at producing valid molecular files, but neither model localized the ligand correctly in this pilot.

On the 18 cases with valid Mol-1 results, the specialized baseline was clearly stronger:

- Preview: 0/18 successes, median RMSD 29.76 angstrom.
- Mol-1: 10/18 successes, median RMSD 1.67 angstrom.
- Mol-1 had lower RMSD on 16/18 cases; Preview had lower RMSD on 2/18.

## No-cheating audit

- Inverse-folding inputs contained geometry only, with residue names replaced by UNK.
- Variant labels remained private.
- Docking reference poses remained private.
- Preview inverse-folding code used only NumPy and SciPy.
- Preview docking code used only RDKit, NumPy and SciPy.
- No network or specialized-model references were found in the retained Preview generation code.
- Failed and rate-limited attempts are retained in the run history.

## Limitations

- Exact checkpoints are user-reported and unverified.
- Small sample sizes.
- Preview variant ranking used two prompt conditions.
- Several Preview agents hit output or concurrency limits.
- No wet-lab validation.
- No direct GPT-6 comparison.

## Conclusion

Step 5 Preview shows better output reliability in docking and one structurally compatible sequence in the Mol-1 pilot, but the evidence does not establish a broad biological capability improvement over Step 5. Both models still fail at blind docking, Preview's median structural RMSD is not better, and the variant-ranking result is highly sensitive to prompt design.

## Next steps

1. Repeat the original-prompt Preview ranking on VR_001 to VR_005 if a larger output budget becomes available.
2. Expand structural validation to a larger, held-out set before making a capability claim.
3. Test a revised inverse-folding approach rather than repeating the same prompt.
4. Publish the methods and negative results with the same prominence as the positive ones.
