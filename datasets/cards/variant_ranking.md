# Dataset card: variant ranking

## Source and license

- Source: Tsuboyama et al., Mega-scale experimental analysis of protein folding stability in biology and design.
- DOI: `10.5281/zenodo.7992926`
- Record URL: `https://zenodo.org/records/7992926`
- Downloaded file: `K50_dG_tables.zip`
- File URL: `https://zenodo.org/api/records/7992926/files/K50_dG_tables.zip/content`
- Download date: 2026-12-01
- Version: `v2_230420`
- Source archive MD5: `1cd1e460db6aa907e17c1249b35fbb82`
- License: Creative Commons Attribution 4.0 International (`cc-by-4.0`).

## Included sets

| Set | Source set | Selected variants |
|---|---|---:|
| VR_001 | 1QKH.pdb | 50 |
| VR_002 | 6NJF.pdb | 50 |
| VR_003 | 2AMI.pdb | 50 |
| VR_004 | 1QLY.pdb | 50 |
| VR_005 | 1ZHC.pdb | 50 |
| VR_006 | 1UFM.pdb | 50 |
| VR_007 | 1SF0.pdb | 50 |
| VR_008 | 1GXI.pdb | 50 |
| VR_009 | 6M3N.pdb | 50 |
| VR_010 | 6TXT.pdb | 50 |

## Selection and preparation

The source table was `K50_dG_tables/Lib2_K50dG.csv`. Eligible source groups had at least 1,000 finite `deltaG` values and a PDB-style source-set identifier. Twenty candidate groups were drawn deterministically with seed 20261201; the first ten groups with at least 50 validated translated single substitutions were retained. Exactly 50 variants per set were then sampled without replacement using seed 20261201 plus the set index.

Wild-type and variant protein sequences were translated from the source DNA constructs, including source library linkers. Retained variants had the same length as wild type, no stop or ambiguous residue, and exactly one amino-acid difference from wild type. Source mutation labels can use assay or PDB numbering that differs from the translated construct, so stable case-local variant IDs were assigned after validation. Original source names and row numbers remain in the private references and manifest source identifiers.

The ranking target is experimental `deltaG` in kcal/mol from the K50 denaturation-derived stability measurements. Larger values indicate greater folding stability. Agent-facing JSON contains wild-type sequence, assay description, and variant IDs/sequences only. Scores and source-row mappings are private.

## Exclusions and reductions

Excluded indels, multi-substitution records, non-finite scores, translations with stops or ambiguous residues, and translations whose length or single-substitution pattern failed validation. The number of benchmark sets was not reduced. Source assays are larger than 50 variants and were intentionally subsampled to meet the frozen 50-variant protocol.

## Split and reference labels

- Split: all 10 sets are held-out benchmark inputs. No training or development split is packaged.
- Agent-facing inputs: `datasets/raw/variant_ranking/input/`
- Private scores: `datasets/private/variant_ranking/`
- Manifest: `datasets/manifests/variant_ranking.json`
- Manifest SHA-256: `e9142e545e11fab9a455b74c9b12560957e0fa629f86a9ab6abc5f93db0c7c30`

## Leakage notes

Source set identifiers and amino-acid sequences are public, but no experimental score is present in any agent-facing input or manifest. Private score files are outside the input directory. MegaScale contains related protein families and mutation-scan backgrounds, and public sequences may overlap general-model pretraining data; neither effect can be fully excluded. The frozen prompt forbids internet, literature search, specialized protein models, model APIs, and reference-label access.
