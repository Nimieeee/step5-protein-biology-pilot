# Step 5-only docking repair pilot

Date: 2026-12-01

## Question

Can Step 5 repair failed protein-ligand docking poses when given its own baseline pose and deterministic scorer feedback?

## Model isolation

- Model ID: `step-5`, verified from API responses.
- No Preview outputs were used.
- No Mol-1 outputs were used as repair inputs.
- No reference ligand coordinates were provided.
- Each prompt included a short project brief, receptor path, ligand SMILES, Step 5 baseline SDF and scorer feedback.

## Cases

- DOCK_002
- DOCK_008
- DOCK_019

## Procedure

1. Step 5 generated a repair script for each case.
2. Scripts were inspected for forbidden accesses.
3. Scripts were executed unchanged.
4. Repaired SDF files were scored with the existing deterministic docking scorer.
5. Repaired scores were compared with the original Step 5 baseline scores.

Two first-attempt scripts failed on implementation bugs. Step 5 was given the exact errors and generated corrected scripts. All repair code remained Step 5-generated.

## Results

| Case | Baseline RMSD | Repaired RMSD | Repaired success | Chemical validity | Physical validity |
|---|---:|---:|---|---|---|
| DOCK_002 | 33.72 A | 29.61 A | No | Valid | Valid |
| DOCK_008 | 30.58 A | 25.59 A | No | Valid | Valid |
| DOCK_019 | Invalid baseline | 40.33 A | No | Valid | Valid |

Summary:

- Repaired successes: 0/3.
- Repaired chemical validity: 3/3.
- Repaired physical validity: 3/3.
- On the two cases with valid baseline RMSD values, repair reduced RMSD in both cases.
- Median RMSD on those two cases changed from 32.15 to 27.60 angstrom.
- The improvement is small relative to the 2 angstrom success threshold.

## Interpretation

Step 5 can use scorer feedback to make modest geometric improvements and can repair an invalid baseline into a chemically valid pose. However, the repair does not localize the ligand correctly in these three cases. The result supports limited feedback sensitivity, not successful docking repair.

## Limitations

- Three cases only.
- One baseline was chemically invalid, so no paired RMSD comparison was possible for DOCK_019.
- Repair scripts required implementation debugging.
- No Preview repair condition was run.
- No Mol-1 repair condition was run.
- No wet-lab validation.

## Next step

The identical Preview-only repair protocol has now been completed. See `reports/final/DOCKING_REPAIR_COMPARISON.md` for the model-to-model comparison. The next step is a larger repair set with at least 10 cases per model.
