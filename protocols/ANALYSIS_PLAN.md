# Analysis plan

## Primary endpoints

- Inverse folding: mean native sequence recovery across all started cases.
- Variant ranking: mean Spearman correlation across all started sets.
- Docking: success proportion at receptor-aligned ligand RMSD <= 2 angstrom.

## Invalid outputs

Invalid or missing outputs count as failures in the primary endpoint. Parseability and failure reasons are reported separately.

## Controls

- Native inverse-folding sequences must achieve recovery 1.0.
- Random sequences must perform substantially worse.
- Experimental variant ordering must achieve Spearman 1.0.
- Random rankings must be near zero.
- Native docking poses must achieve RMSD 0.
- Shuffled poses must fail the RMSD threshold.

## Uncertainty

- Success proportions: Wilson 95% confidence interval.
- Spearman correlation: bootstrap 95% confidence interval.
- Median docking RMSD: bootstrap 95% confidence interval.

## Reporting

- Report every started case.
- Report failures by category.
- Do not remove cases after seeing model performance.
- Do not claim GPT-6 parity or superiority.
- Label model identity as user-reported and unverified unless authoritative metadata is available.
