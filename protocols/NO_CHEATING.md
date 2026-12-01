# No-cheating controls

## Separation of generation and scoring

Generation agents receive only agent-facing inputs. Reference sequences, experimental scores and reference ligand coordinates are stored under `datasets/private/` and must never be copied into an input directory.

## Network policy

The intrinsic track forbids internet access and literature retrieval. The generation prompt must state this explicitly. Tool logs must be inspected for WebSearch, WebFetch, curl, wget or HTTP requests.

## Tool policy

Allowed tools are Python, NumPy, SciPy, RDKit and local input files. Specialized protein models are forbidden during generation.

## Candidate freezing

A candidate is frozen when the generation agent writes its final output. Scoring happens afterward. Any later edit creates a new run.

## Audit checklist

- No reference label appears in the prompt.
- No reference label appears in the input directory.
- No internet tool was called.
- No specialized model was called.
- Every case has an output or an explicit failure.
- Raw output is retained.
- Prompt and input hashes are recorded.
- Scorer version is recorded.

## Invalidation

A run is invalid if any reference answer is exposed, any forbidden tool is used, or the raw output cannot be reconstructed. Invalid runs are reported, not silently replaced.
