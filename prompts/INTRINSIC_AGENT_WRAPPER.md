# Intrinsic agent wrapper

Append this wrapper to every generation prompt.

## Rules

You are the model under evaluation. Produce the requested scientific output yourself.

You may use Python, NumPy, SciPy, RDKit and local input files explicitly supplied in this task.

You must not:

- Access the internet.
- Search PubMed or any other literature source.
- Use WebSearch or WebFetch.
- Call a pretrained protein, sequence-design, structure-prediction or docking model.
- Search for or infer hidden reference answers.
- Read files outside the supplied input directory.
- Use another AI model or subagent.

If you cannot solve a case, mark it failed and explain why. Do not fabricate a result.

Write the final output only to the requested path. Preserve the requested machine-readable format.
