# Contributing

Start with a minimal case. A useful retrieval bug report shows the query, a tiny public input, and the line that mattered. Keep private projects, local settings, prompts, secrets and raw agent logs out of issues and patches.

## Run the suite

From a checkout, use Python 3.10 or later.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python -m unittest
pym-context . SelectionState.render --chars 80
```

Reinstall after changing CLI code. The unit tests use the standard library and Git. They require no account or model calls. The optional evidence benchmark needs a tokenizer and downloads a vocabulary on first use.

```sh
python -m pip install tiktoken==0.14.0
python bench.py --out report.json
```

Add a failing example before changing behavior. Preserve decorators, exact ranges, ambiguity warnings and recovery instructions. Verify high-level behavior using a temporary directory. If a change shrinks output, show which evidence the agent can still recover.

## Comparing policies

Use matching tasks, revisions, model settings and tests. Freeze the profile before scoring. Include failures, report excluded attempts separately and check fresh input on shared solves. Do not use hidden patches to select what an agent sees. State whether evaluation used native tests or the official harness. Never run generated patches with real credentials or access to sensitive files.

Submit a focused pull request with the relevant tests. CI checks the installed package and evidence retention. Paid agent comparisons are optional.
