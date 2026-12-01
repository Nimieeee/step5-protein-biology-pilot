# Dataset card: docking

## Source and license

- Source: official PoseBusters paper data archive.
- Record URL: `https://zenodo.org/records/8278563`
- Downloaded file: `posebusters_paper_data.zip`
- File URL: `https://zenodo.org/api/records/8278563/files/posebusters_paper_data.zip/content`
- Project URL: `https://github.com/maabuu/posebusters`
- Download date: 2026-12-01
- Source archive MD5: `f004ac7c4e68317b5348497d2bb6bee6`
- License: Creative Commons Attribution 4.0 International (`cc-by-4.0`).

## Included cases

| Case | Official PoseBusters ID |
|---|---|
| DOCK_001 | 6XHT_V2V |
| DOCK_002 | 6Z14_Q4Z |
| DOCK_003 | 6ZPB_3D1 |
| DOCK_004 | 7A9E_R4W |
| DOCK_005 | 7BTT_F8R |
| DOCK_006 | 7C0U_FGO |
| DOCK_007 | 7CD9_FVR |
| DOCK_008 | 7D5C_GV6 |
| DOCK_009 | 7DKT_GLF |
| DOCK_010 | 7EN7_J79 |
| DOCK_011 | 7K0V_VQP |
| DOCK_012 | 7KB1_WBJ |
| DOCK_013 | 7KZ9_XN7 |
| DOCK_014 | 7MRH_ZMJ |
| DOCK_015 | 7N4W_P4V |
| DOCK_016 | 7Q5I_I0F |
| DOCK_017 | 7VB8_STL |
| DOCK_018 | 7WUX_6OI |
| DOCK_019 | 8DHG_T78 |
| DOCK_020 | 8GFD_ZHR |

## Selection and preparation

The official `posebusters_benchmark_set_ids.txt` list contains 428 cases. Twenty cases were sampled deterministically with seed 20261201 and are reported in official list order. The separate Astex Diverse Set was not used.

For each selected case, the official protein PDB was reduced to standard amino-acid ATOM records. All HETATM records, solvent, cofactors, and non-polymer atoms were removed. The official single-instance `_ligand.sdf` crystal pose was copied unchanged to the private reference directory. Canonical isomeric SMILES was generated from that SDF with RDKit after removing explicit hydrogens and saved as an agent-facing `.smi` file and in the manifest.

## Exclusions and reductions

Cases lacking an official receptor PDB, single-instance ligand SDF, or parseable ligand graph would be excluded and documented. None of the 20 sampled cases failed these checks. No reduction was required: 20 of 20 requested PoseBusters benchmark cases were prepared.

## Split and reference labels

- Split: all 20 cases are held-out benchmark inputs. No training or development split is packaged.
- Agent-facing receptors and SMILES: `datasets/raw/docking/input/`
- Private reference ligand coordinates: `datasets/private/docking/`
- Manifest: `datasets/manifests/docking.json`
- Manifest SHA-256: `427acdbdf8d8d9d29b919a7c5f0bba6886f414430ee42301b6f8e0fa7b925f5f`

## Leakage notes

Receptor structures, ligand graphs, and official case identifiers are public. Reference poses are absent from the receptor inputs and from all SMILES files. Public PDB complexes may overlap general-model or docking-model pretraining data, but specialized docking models are forbidden by the frozen prompt. The prompt also forbids internet, literature or database search, model APIs, and access to `datasets/private/` or reference ligand paths.
