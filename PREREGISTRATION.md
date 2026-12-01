# Preregistration: 72-hour Step 5 protein pilot

Date: 2026-12-01

## Research question

Can a coding-agent subagent, reported by the user to be running Step 5, perform basic protein-modeling tasks using only reasoning and general-purpose code?

## Model identity

Primary label: coding-agent subagent, user-reported Step 5, exact checkpoint unverified.

The Agent tool does not expose authoritative model metadata. No claim of direct GPT-6 comparison will be made from this pilot.

## Hypotheses

H1: The agent can produce valid amino-acid sequences from backbone coordinates better than random controls.

H2: The agent can rank protein variants with positive Spearman correlation against experimental measurements.

H3: The agent can generate chemically valid ligand poses with better-than-random RMSD on a small PoseBusters subset.

## Tasks and sample sizes

### Inverse folding

- 10 complete RCSB PDB chains.
- Input: N, C-alpha, C and O coordinates only.
- Output: one sequence per chain.
- Primary pilot metric: native sequence recovery.
- Secondary: sequence validity and length accuracy.
- Structural self-consistency is deferred unless GPU refolding is available.

### Variant ranking

- 10 Tsuboyama MegaScale ranking sets.
- 50 variants per set.
- Input: wild-type sequence, variants and assay description.
- Output: ranked variant identifiers.
- Primary metric: Spearman correlation.

### Blind docking

- 20 PoseBusters cases.
- Input: protein structure and ligand SMILES.
- Output: ligand coordinates in SDF format.
- Primary metric: ligand RMSD after receptor alignment.
- Secondary: PoseBusters chemical and physical validity.

## Controls

- Inverse folding: native sequence, random sequence and rigidly transformed repeat.
- Variant ranking: random ranking and experimental ordering.
- Docking: native pose, shuffled pose and random pose.

## Intrinsic-track restrictions

- No internet.
- No PubMed.
- No specialized protein models.
- No docking models.
- No structure-prediction models.
- No sequence-design models.
- No access to reference labels.
- Python, NumPy, SciPy and RDKit are allowed.

## Analysis

- All started cases are reported.
- Invalid outputs count as failures in the primary analysis.
- Parseability is reported separately.
- Success proportions use Wilson 95% confidence intervals.
- Spearman correlations use bootstrap 95% confidence intervals.
- Docking reports median RMSD and success at RMSD <= 2 angstrom.
- No definitive GPT-6 parity claim is permitted.

## Stop rules

- Stop a task if the scorer fails positive or negative controls.
- Stop a task if reference answers are exposed to the generation agent.
- Stop a task if internet or specialized-model use cannot be excluded.
- Report partial results rather than filling missing cases.

## Known limitations

- Small sample sizes.
- Agent model checkpoint is not independently verified.
- Coding-agent subagents may have different tools or system prompts.
- No GPU refolding in the initial sprint.
- No wet-lab validation.
- Results are exploratory.
