# Docking repair comparison: Step 5 versus Step 5 Preview

Date: 2026-12-01

## Question

When given their own failed docking poses and deterministic scorer feedback, can Step 5 or Step 5 Preview produce a better ligand pose?

## Model isolation

- Step 5 lane: verified API model `step-5`.
- Preview lane: verified API model `step-5-preview`.
- Both lanes used `reasoning_effort: medium` and `max_tokens: 32000` for the final repair generations.
- Each model received only its own baseline pose, receptor, ligand SMILES and scorer feedback.
- No Step 5 output was shown to Preview.
- No Preview output was shown to Step 5.
- No Mol-1 output or reference ligand pose was used as a repair input.

## Cases

- DOCK_002
- DOCK_008
- DOCK_019

## Results

| Case | Step 5 baseline | Step 5 repair | Preview baseline | Preview repair |
|---|---:|---:|---:|---:|
| DOCK_002 | 33.72 A | 29.61 A | 31.11 A | 31.23 A |
| DOCK_008 | 30.58 A | 25.59 A | 57.83 A | 57.44 A |
| DOCK_019 | Invalid | 40.33 A | 30.15 A | 38.40 A |

Summary:

| Measure | Step 5 | Step 5 Preview |
|---|---:|---:|
| Repaired successes at <= 2 A | 0/3 | 0/3 |
| Chemically valid repairs | 3/3 | 3/3 |
| Physically valid repairs | 3/3 | 3/3 |
| Cases with lower RMSD after repair | 2/2 valid baselines | 1/3 |
| Median repaired RMSD | 29.61 A | 38.40 A |

![Docking repair comparison](../../figures/comparisons/docking_repair_comparison.png)

## Interpretation

Step 5 improved both cases that had valid baseline RMSD values and converted DOCK_019 from an invalid baseline into a valid pose. Preview improved only DOCK_008 slightly, made DOCK_002 slightly worse and made DOCK_019 substantially worse.

The median repaired RMSD favored Step 5, but the sample contains only three cases and the difference interval includes zero. This is a small pilot, not evidence of a general model-wide advantage.

Neither model used feedback successfully enough to localize a ligand within the 2 angstrom success threshold.

## Implementation reliability

Both models generated code that required debugging.

- Step 5 required corrected scripts for DOCK_002 and DOCK_008.
- Preview required corrected scripts for all three cases, with DOCK_019 requiring the most attempts.
- All final repaired outputs were chemically and physically valid.

This suggests Preview's generated code was less reliable in this repair setting, although the sample is too small to generalize.

## Limitations

- Three cases only.
- DOCK_019 had no valid Step 5 baseline RMSD, so its Step 5 improvement cannot be quantified against a valid baseline.
- Both models required code-debugging rounds.
- No Mol-1 repair condition was run.
- No wet-lab validation.
- Reasoning-matched API calls do not reproduce the earlier coding-agent pilot conditions.

## Conclusion

Step 5 showed more consistent feedback-sensitive repair than Preview in this three-case pilot, but neither model achieved a successful docking repair. The result is a useful negative finding with a small positive signal for Step 5.

## Next step

Run a larger repair set with at least 10 cases per model before making any comparative capability claim. Include cases where both models fail, both succeed and their baseline errors differ.
