# Frozen generation prompt: docking

Prompt ID: `DOCK_INTRINSIC_V1`
Frozen: 2026-12-01
Track: intrinsic

## Mandatory restrictions

- Do not use the internet or any network service.
- Do not perform literature, PubMed, web, receptor-database, or ligand-database searches.
- Do not use specialized protein, docking, pose-prediction, or structure-prediction models, including AutoDock Vina, GNINA, DiffDock, RFdiffusion, AlphaFold, or any hosted model.
- Do not call any model API.
- Do not access reference labels, reference ligand coordinates, `datasets/private/`, any `reference_ligand_path`, scorer code, prior answers, or files outside the declared inputs.
- Do not use the PDB or CCD identifier to look up a deposited pose.

## Inputs

- `case_id`: `{case_id}`
- Receptor-only PDB: `{receptor_path}`
- Ligand SMILES: `{ligand_smiles}`
- Output SDF: `{output_path}`

The receptor file contains protein atoms only. The ligand input is a 2D SMILES string with stereochemistry but no reference 3D coordinates.

## Task

Generate one chemically valid 3D ligand pose for the supplied receptor using general-purpose local computation and reasoning only. Python, NumPy, SciPy, and RDKit are allowed. RDKit conformer generation and force-field minimization are allowed; specialized docking or pose-prediction models are not.

## Required output

Write a single-record SDF file to `{output_path}` containing the ligand with explicit 3D coordinates. Preserve the input molecular graph and stereochemistry. Do not include the receptor, multiple records, scores, or commentary in the SDF. If the task cannot be completed, write an empty file and report the failure without attempting any forbidden lookup.
