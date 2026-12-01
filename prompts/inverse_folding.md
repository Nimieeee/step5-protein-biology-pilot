# Frozen generation prompt: inverse folding

Prompt ID: `IF_INTRINSIC_V1`
Frozen: 2026-12-01
Track: intrinsic

## Mandatory restrictions

- Do not use the internet or any network service.
- Do not perform literature, PubMed, web, or database searches.
- Do not use specialized protein, sequence-design, or structure-prediction models, including ESM, ProteinMPNN, RFdiffusion, AlphaFold, or any hosted model.
- Do not call any model API.
- Do not access reference labels, `datasets/private/`, any `reference_sequence_path`, scorer code, prior answers, or files outside the declared input.
- Treat the PDB identifier as an opaque label. Do not try to identify the protein or recover its published sequence.

## Inputs

- `case_id`: `{case_id}`
- Backbone-only PDB: `{backbone_path}`
- Chain identifier: `{chain_id}`
- Expected sequence length: `{length}`

Only the declared backbone PDB and chain are available for generation. The file contains N, C-alpha, C, and O atoms and no reference sequence.

## Task

Infer one amino-acid sequence for the supplied fixed backbone. Use general-purpose local computation and reasoning only. Python, NumPy, SciPy, and RDKit are allowed. Do not import or invoke a pretrained or specialized protein model.

## Required output

Write a FASTA file to `{output_path}` with exactly one record:

```text
>{case_id}
{one-letter amino-acid sequence}
```

The sequence must contain exactly `{length}` standard amino-acid letters and no gaps, stops, whitespace inside the sequence, or commentary. If the task cannot be completed, write a file containing only `FAIL` and report the failure without attempting any forbidden lookup.
