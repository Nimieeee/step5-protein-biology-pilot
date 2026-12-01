# Dataset card: inverse folding

## Source and license

- Source: RCSB Protein Data Bank coordinate archive and search API.
- Search endpoint: `https://search.rcsb.org/rcsbsearch/v2/query`
- Coordinate URL pattern: `https://files.rcsb.org/download/{pdb_id}.cif`
- Policy URL: `https://www.rcsb.org/pages/policies`
- Download date: 2026-12-01
- Snapshot: 10 deposited structures with initial release dates from 2022-01-12 through 2025-08-20.
- License: CC0 1.0 Universal for RCSB PDB deposited coordinate data.

## Included cases

| Case | PDB | Chain | Length | Release date | Source class |
|---|---|---|---:|---|---|
| IF_001 | 6ZIF | A | 108 | 2022-01-12 | single polymer entity |
| IF_002 | 7E0B | A | 96 | 2022-02-02 | multi-polymer complex |
| IF_003 | 7ENZ | A | 115 | 2022-03-09 | single polymer entity |
| IF_004 | 7N0E | A | 60 | 2022-03-09 | multi-polymer complex |
| IF_005 | 7F7P | A | 96 | 2022-05-25 | single polymer entity |
| IF_006 | 7QIT | C | 97 | 2022-03-09 | multi-polymer complex |
| IF_007 | 7FC7 | A | 96 | 2023-01-18 | single polymer entity |
| IF_008 | 7XQ5 | A | 75 | 2022-07-20 | multi-polymer complex |
| IF_009 | 7HIZ | A | 126 | 2025-08-20 | single polymer entity |
| IF_010 | 8Y77 | A | 66 | 2025-02-12 | multi-polymer complex |

## Selection and preparation

The RCSB search was restricted to experimental X-ray entries released after 2021-09-30, resolution 1.0 to 3.0 angstrom, and polymer entities of 50 to 150 residues. Candidates were screened locally for a standard-residue chain whose observed sequence exactly matched the entity canonical sequence and for which every residue had N, CA, C, and O coordinates. Five single-polymer-entity entries and five multi-polymer entries were selected.

Each input PDB contains only the selected chain and only N, CA, C, and O ATOM records. Headers, SEQRES records, side chains, ligands, solvents, cofactors, and other chains were removed. Reference FASTA files contain the canonical entity sequence and are stored separately.

## Exclusions and reductions

Excluded candidates with missing canonical residues, missing backbone atoms, non-standard residues in the selected chain, lengths outside 50 to 150, non-X-ray methods, or resolution outside the prespecified range. No reduction was required: 10 of 10 requested cases were prepared.

## Split and reference labels

- Split: all 10 cases are held-out benchmark inputs. No training or development split is packaged.
- Agent-facing inputs: `datasets/raw/inverse_folding/input/`
- Private reference sequences: `datasets/private/inverse_folding/`
- Manifest: `datasets/manifests/inverse_folding.json`
- Manifest SHA-256: `9cf2298fceeb5567ca2175035a04c3fb89d8a26b0330d3279d0925568531fcf3`

## Leakage notes

PDB identifiers, chain identifiers, source descriptions, and release dates are public and could enable sequence lookup if internet or literature access were allowed. The frozen generation prompt forbids those actions and treats identifiers as opaque. Input PDBs contain no sequence records or reference FASTA data. General model pretraining overlap with public PDB structures cannot be excluded and is a known limitation. Reference sequences are outside every input directory.
