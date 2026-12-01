# Molence Lab submission checklist

## Inverse-folding validation

For each Step 5 sequence:

1. Create a new Molence Lab prediction.
2. Paste the sequence as one protein entity.
3. Select Mol-1.
4. Use seed 101 unless a different fixed seed is predeclared.
5. Record MSA and template settings.
6. Record recycling, diffusion steps and samples per seed.
7. Submit and save the job name.
8. Download the CIF, confidence JSON, input JSON, provenance JSON and logs.
9. Name the CIF so it contains the case ID, for example `IF_001.cif`.
10. Repeat for all 10 cases.

Score with:

```bash
.venv/bin/python src/scorers/molence_refold.py \
  --raw-dir runs/S5PB-PILOT-001/molence/inverse_folding/raw \
  --output runs/S5PB-PILOT-001/scores/molence_inverse_folding.csv \
  --per-sample-output runs/S5PB-PILOT-001/scores/molence_inverse_folding_per_sample.csv
```

## Docking baseline

For each PoseBusters case:

1. Import the receptor structure.
2. Add the ligand SMILES.
3. Select Mol-1.
4. Use fixed settings across all cases.
5. Submit and download the complex CIF and confidence files.
6. Extract the ligand while preserving the receptor coordinate frame.
7. Save as `{case_id}.sdf`.
8. Score with the existing docking scorer.

## Records

For every job, save:

- Exact input.
- Model version.
- Seed.
- MSA setting.
- Template setting.
- Recycling cycles.
- Diffusion steps.
- Samples per seed.
- Job name.
- Download time.
- Output file hashes.

## Interpretation

Mol-1 results are an independent validation layer. They are not part of Step 5 intrinsic generation. Report Step 5 and Mol-1 results separately before any combined analysis.
