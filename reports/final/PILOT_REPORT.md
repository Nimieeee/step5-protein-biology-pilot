# Step 5 Protein Biology Pilot Report

Date: 2026-12-01

## Executive summary

A coding-agent subagent, reported by the user to be running Step 5, completed three small protein-modeling tasks under intrinsic-generation restrictions.

The pilot found:

- Valid fixed-backbone sequence generation with weak native sequence recovery.
- A modest positive signal in experimental variant ranking.
- A clear failure in blind small-molecule docking.
- A clear failure of the generated sequences to reproduce their target backbones in Mol-1 refolding.
- Mol-1 achieved 10/18 top-ranked docking successes on the final valid set, with two OOM cases remaining.

These results are exploratory. The exact model checkpoint was not independently verified, the sample sizes are small, and no GPU refolding or wet-lab validation has yet been performed.

## Model and execution label

Test subject: coding-agent subagent, user-reported Step 5, exact checkpoint unverified.

Three general-purpose subagents ran in parallel. Each received only task-specific inputs and explicit prohibitions on internet use, literature search, specialized protein models, model APIs and additional subagents.

## Tasks

### 1. Fixed-backbone inverse folding

Input: 10 backbone-only RCSB structures with residue names replaced by UNK.

Output: one amino-acid sequence per backbone.

Primary metric: native sequence recovery.

| Measure | Result |
|---|---:|
| Cases completed | 10/10 |
| Valid amino-acid alphabet | 10/10 |
| Correct sequence length | 10/10 |
| Exact native matches | 0/10 |
| Mean sequence recovery | 0.1068 |
| Bootstrap 95% interval | 0.0778 to 0.1389 |
| Random-control recovery | 0.0450 |
| Native-control recovery | 1.0000 |

Interpretation: Step 5 produced valid sequences more often than random, but recovery remained low. Sequence recovery alone does not establish that the sequences fold into the supplied backbones.

![Inverse-folding recovery](../../figures/inverse_folding_recovery.png)

### 2. Molence Lab structural validation

The 10 Step 5 sequences were submitted to Molence Lab with Mol-1, seed 101, automatic MSA and automatic templates. Each job returned five predicted structures.

Primary metric: C-alpha RMSD between the top-ranked Mol-1 structure and the supplied backbone, with success below 2 angstrom.

| Measure | Result |
|---|---:|
| Jobs completed | 10/10 |
| Predicted structures scored | 50 |
| Top-ranked successes | 0/10 |
| Wilson 95% interval for top-ranked success | 0 to 0.278 |
| Top-ranked median RMSD | 14.01 angstrom |
| Bootstrap 95% interval for median | 8.11 to 15.80 |
| Best-of-five successes | 0/10 |
| Best-of-five median RMSD | 12.44 angstrom |
| Per-sample successes | 0/50 |
| Mean pLDDT | 85.72 |
| Mean pTM | 0.433 |
| Structures with clash flags | 0/10 |

Interpretation: none of the generated sequences reproduced the intended backbone within 2 angstrom, even when selecting the best of five structures. The relatively high pLDDT indicates that Mol-1 produced confident structures, but those structures were not the requested backbones. This is a critical distinction between internal structural confidence and correctness relative to the design target.

![Molence structural validation](../../figures/molence_inverse_folding_rmsd.png)

### 3. Variant-effect ranking

Input: 10 MegaScale sets of 50 single-substitution variants each.

Output: complete stability ranking per set.

Primary metric: Spearman correlation with experimental stability.

| Measure | Result |
|---|---:|
| Sets completed | 10/10 |
| Valid permutations | 10/10 |
| Mean Spearman correlation | 0.1881 |
| Bootstrap 95% interval | 0.0545 to 0.3172 |
| Sets with positive correlation | 8/10 |
| Mean top-10 enrichment | 0.25 |
| Random-control Spearman | -0.0510 |
| Random-control top-10 enrichment | 0.25 |
| Experimental-order Spearman | 1.0000 |

Interpretation: the mean correlation is positive and its interval excludes zero, but the effect is modest. Top-10 enrichment did not exceed the random control, suggesting weak prioritization of the most stable variants.

![Variant-ranking correlations](../../figures/variant_ranking.png)

### 4. Blind small-molecule docking

Input: 20 PoseBusters receptor structures and ligand SMILES.

Output: one ligand SDF pose per case.

Primary metric: receptor-aligned heavy-atom ligand RMSD, with success at RMSD <= 2 angstrom.

| Measure | Result |
|---|---:|
| Cases attempted | 20/20 |
| Chemically valid outputs | 14/20 |
| Physically valid outputs | 18/20 |
| RMSD successes | 0/20 |
| Wilson 95% interval for success | 0 to 0.161 |
| Median RMSD over 14 scored poses | 31.65 angstrom |
| Bootstrap 95% interval | 26.61 to 34.74 |
| Native-control successes | 20/20 |
| Shuffled-control successes | 0/20 |

Interpretation: the agent generated some chemically reasonable molecules, but pose placement failed completely in this pilot. This is a substantive 3D reasoning weakness, not a marginal threshold miss.

![Docking RMSD](../../figures/docking_rmsd.png)

### 5. Mol-1 docking baseline

Molence Lab completed 18 of 20 jobs after corrected multi-chain reruns. DOCK_001 and DOCK_012 still failed with out-of-memory errors. The final benchmark therefore reports 18 valid cases and keeps the two OOM cases explicit.

For valid cases, the predicted receptor was superimposed onto the PoseBusters receptor before ligand RMSD was calculated. Multi-chain receptors were aligned using all corresponding chains.

| Measure | Result |
|---|---:|
| Total cases | 20 |
| Valid cases | 18 |
| OOM cases | 2 |
| Top-ranked successes | 10/18 |
| Wilson 95% interval | 0.337 to 0.754 |
| Best-of-five successes | 11/18 |
| Per-sample successes | 50/90 |
| Median top-ranked RMSD | 1.669 angstrom |
| Median best-of-five RMSD | 1.348 angstrom |
| Mean ipTM | 0.834 |
| Mean pLDDT | 93.49 |
| Chemical validity | 18/18 |
| Physical validity | 16/18 |

Interpretation: Mol-1 performed strongly on many valid cases but was not uniformly successful. The corrected multi-chain reruns added three top-ranked successes and exposed several difficult targets. DOCK_001 and DOCK_012 remain untested because both the original and corrected jobs ran out of memory.

![Step 5 versus Mol-1 docking](../../figures/docking_comparison.png)

## Controls

All controls passed before model generation:

- Native inverse-folding sequences achieved recovery 1.0.
- Random sequences achieved recovery 0.045.
- Experimental variant ordering achieved Spearman 1.0.
- Random rankings achieved mean Spearman -0.051.
- Native docking poses achieved RMSD 0 and 20/20 success.
- Shuffled docking poses achieved 0/20 success.

## No-cheating audit

- Inverse-folding PDBs contained only N/CA/C/O atoms with residue names replaced by UNK.
- Reference sequences, experimental scores and reference ligand coordinates were stored outside agent input directories.
- Variant-ranking agent wrote only a predictions JSON and no analysis code.
- Inverse-folding code imported only pathlib, math, json and NumPy.
- Docking code imported only RDKit, NumPy and SciPy.
- No network, HTTP, Vina, DiffDock, ESM, ProteinMPNN, RFdiffusion, AlphaFold, Mol-1 or Boltz references were found in the retained generation code.
- The docking subagent hit its turn limit during auditing. The partial run was preserved, and the unchanged model-generated script was executed to completion.

## Failure analysis

### Inverse folding

- All outputs had valid length and alphabet.
- Native recovery was low and highly variable.
- No structural refolding has been performed, so functional or structural compatibility remains unknown.

### Variant ranking

- All rankings were valid permutations.
- Two sets had negative correlations.
- Performance varied substantially across assays.
- Top-ranked variant selection was not better than random on average.

### Docking

- Six outputs were invalid or had graph mismatches.
- Every scored pose was far from the experimental ligand position.
- The model-generated search favored chemically plausible contacts but did not localize the correct binding site.
- The retained script ran in approximately 250 seconds for all 20 cases, so compute was not the main limitation.

## Limitations

- The exact Step 5 checkpoint was not independently verified.
- Coding-agent subagents may differ from API-served Step 5.
- Sample sizes are small.
- Mol-1 structural validation is complete for the 10 inverse-folding sequences.
- No ESMFold2 or Boltz refolding has been performed.
- No wet-lab validation has been performed.
- Published GPT-6 values are not direct comparators because the models, prompts, cohorts and compute budgets differ.
- The docking subagent required manual continuation after reaching its turn limit.
- Nine Molence docking inputs initially concatenated multiple receptor chains. Seven corrected reruns completed; DOCK_001 and DOCK_012 still failed with out-of-memory errors.

## Next steps

1. Refold the 10 Step 5 Preview sequences with Mol-1.
2. Compare Step 5, Preview and Mol-1 on identical valid inputs.
3. Treat the current inverse-folding sequences as structurally unsuccessful unless a different predictor provides contradictory evidence.
4. Expand inverse folding only after changing the generation approach, not merely increasing the number of cases.
5. Keep the original Step 5 docking result as a negative result unless a new approach shows clear improvement.

## Conclusion

The pilot shows limited signal in sequence recovery and variant ranking, alongside severe failures in Step 5 docking and structural refolding. Mol-1 produced confident structures for all 10 inverse-folding sequences, but none matched the intended backbones. In contrast, Mol-1 achieved 10/18 top-ranked docking successes on the final valid set, with two OOM cases remaining. The next useful experiment is Preview structural validation with Mol-1.
