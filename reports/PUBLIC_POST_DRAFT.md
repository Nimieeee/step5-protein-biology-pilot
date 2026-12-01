# Public post draft

## X thread

1/6 I ran a small protein-biology pilot comparing Step 5 and Step 5 Preview on three tasks: inverse folding, variant ranking and blind docking. Here is what the evidence actually shows.

2/6 Setup: 10 protein backbones, 10 sets of 50 stability variants and 20 PoseBusters docking cases. Internet and specialized protein models were forbidden during generation. Reference answers stayed hidden.

3/6 Inverse folding: Step 5 recovered 10.7% of native sequences on average. Preview recovered 12.3%. Mol-1 refolding gave Preview 1/10 structural matches and Step 5 0/10, but Preview's median RMSD was not better. The paired differences were not decisive.

4/6 Variant ranking: Step 5 mean Spearman was 0.188. Preview was 0.240 overall, but the result was prompt-sensitive. On the identical original-prompt subset, Step 5 performed better on 4 of 5 sets.

5/6 Docking: both models scored 0/20 at the 2 angstrom threshold. Preview produced chemically valid outputs more consistently, but valid molecules were not correct binding poses.

6/6 The takeaway: Preview looks more reliable at generating valid outputs, but this pilot does not establish a broad protein-biology capability jump. Code, prompts, per-case results and failure analyses are in the report.

## LinkedIn post

I just completed a small, controlled evaluation of Step 5 and Step 5 Preview on protein-modeling tasks.

The experiment covered:

- Protein sequence design from backbone coordinates.
- Ranking protein variants by experimental stability.
- Blind small-molecule docking.

The main findings were mixed. Preview produced valid docking outputs more consistently and one structurally compatible sequence in the Mol-1 refolding pilot, but neither model successfully localized ligands in the 20-case PoseBusters pilot. Sequence recovery was slightly higher for Preview, while variant-ranking performance depended heavily on the prompt.

The project includes frozen prompts, hidden reference labels, automatic scoring, positive and negative controls, per-case results and a full failure analysis. The goal is to replace broad model claims with small, reproducible experiments.

Full report and code: https://github.com/Nimieeee/step5-protein-biology-pilot

## Repair follow-up post

I also tested whether Step 5 and Step 5 Preview can repair failed docking poses when given scorer feedback.

Across three cases:

- Step 5 improved both valid baselines.
- Preview improved one case and worsened two.
- Neither model produced a pose within the 2 angstrom success threshold.
- Both models produced chemically and physically valid outputs.

The result suggests Step 5 was more consistent in this small repair pilot, but three cases are not enough to make a broad capability claim.

Full repair report: https://github.com/Nimieeee/step5-protein-biology-pilot

## Posting checklist

- Confirm the public GitHub URL is accessible.
- Do not mention AI4S credits, access terms or private communications.
- Do not claim GPT-6 parity or superiority.
- State that exact checkpoints were not independently verified if the post is public.
- Link the full report rather than only the best-looking figure.
