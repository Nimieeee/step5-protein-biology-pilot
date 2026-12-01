# Publication package: Step 5 protein-biology pilot

## Visual map

| Post | Visual | Purpose |
|---|---|---|
| 1 | `reports/social_visuals/00_model_comparison_summary.png` | Opening summary of Step 5, Preview and Mol-1 |
| 2 | None | Research motivation |
| 3 | None | Task overview |
| 4 | `reports/social_visuals/01_inverse_folding_step5_vs_preview.png` | Sequence recovery comparison |
| 5 | `reports/social_visuals/04_molence_structural_validation.png` | Mol-1 structural validation |
| 6 | `reports/social_visuals/02_variant_ranking_step5_vs_preview.png` | Variant-ranking comparison |
| 7 | `reports/social_visuals/05_step5_vs_mol1_docking.png` | Specialized docking baseline |
| 8 | `reports/social_visuals/06_docking_repair_step5_vs_preview.png` | Reasoning-matched repair pilot |
| 9 | None | Final takeaway |

## Final thread

### Post 1

Can frontier AI models actually do computational biology?

With the release of Step 5, I decided to investigate this question by testing @StepFun_ai's Step 5 and Step 5 Preview on several protein-modelling tasks.

Here's what I found.

Image: `00_model_comparison_summary.png`

Alt text: Four-panel comparison of Step 5, Step 5 Preview and Mol-1 across inverse folding, structural recovery, variant ranking and docking.

### Post 2

The motivation came from @OpenAI's recent research on the protein-design capabilities of its GPT-6 models.

I wanted to investigate a similar class of scientific capabilities in Step 5 and see how it compares with its Preview predecessor.

### Post 3

I designed a pilot covering three tasks:

- Inverse folding
- Protein variant-effect ranking
- Blind molecular docking

Each tests a different capability, from generating protein sequences to predicting molecular interactions.

### Post 4

First, inverse folding.

Step 5 achieved 10.68% sequence recovery, compared with 12.34% for Preview.

But generating a plausible sequence isn't enough. Does it actually fold into the intended structure?

I used Mol-1 for independent structural validation.

Image: `01_inverse_folding_step5_vs_preview.png`

Alt text: Bar chart of native sequence recovery. Step 5 averages 10.7 percent and Preview 12.3 percent across 10 backbones.

### Post 5

The structural results:

Step 5: 0/10 structures within 2 Å.
Preview: 1/10.

Neither demonstrated reliable structural recovery.

This highlights an important distinction: recovering amino acid sequences and generating sequences that fold into the intended structure are not the same thing.

Image: `04_molence_structural_validation.png`

Alt text: Mol-1 C-alpha RMSD for Step 5 and Preview sequences. Preview has one case below the 2 angstrom threshold; Step 5 has none.

### Post 6

For variant-effect ranking:

Step 5: Spearman correlation 0.1881
Preview: Spearman correlation 0.2400

Both showed weak positive ranking signals.

For blind docking, neither model produced a correct pose among 20 attempted cases. Step 5 had 14 scorable outputs; Preview had 20.

Image: `02_variant_ranking_step5_vs_preview.png`

Alt text: Per-set Spearman correlations for Step 5 and Preview across 10 variant-ranking tasks.

### Post 7

I also established a specialised docking baseline using Mol-1.

It achieved 10 successful predictions across 18 valid cases, or 55.6%.

Neither language model matched this performance.

General biological reasoning doesn't automatically translate into accurate molecular structure predictions.

Image: `05_step5_vs_mol1_docking.png`

Alt text: Ligand RMSD for Step 5 and Mol-1 on 18 valid PoseBusters cases. Mol-1 has lower RMSD on 16 of 18 cases.

### Post 8

Could the models improve failed docking predictions using feedback?

In a small 3-case repair pilot, Step 5 improved both cases with valid starting RMSDs. Preview improved one of three.

Neither reached the 2 Å success threshold.

An interesting signal, but far too early to generalise.

Image: `06_docking_repair_step5_vs_preview.png`

Alt text: Repaired ligand RMSD for Step 5 and Preview across three docking cases. Neither model reaches the 2 angstrom threshold.

### Post 9

My takeaway: biological reasoning, sequence generation, structural accuracy and molecular docking are distinct capabilities.

A model's ability to discuss science doesn't necessarily mean it can perform science reliably.

I'm continuing this investigation with larger experiments.

@StepFun_ai @OpenAI, curious to see how this space evolves.

## Tagging plan

- Post 1: @StepFun_ai
- Post 2: @OpenAI
- Post 9: @StepFun_ai only

Keep StepFun as the primary audience. OpenAI is tagged only as the research inspiration.

## Pre-publication checklist

- Repository: https://github.com/Nimieeee/step5-protein-biology-pilot
- Confirm the repository contains no private labels, credentials or AI4S access details.
- Post tweet 1, then add posts 2 to 9 as replies.
- Attach the matching image to posts 1, 4, 5, 6, 7 and 8.
- Pin the first post after publication.
- Reply with the technical report link when the repository is public.
- Do not claim GPT-6 parity or superiority.
- Keep the small-sample and checkpoint-verification limitations visible.
