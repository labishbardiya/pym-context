# Pym Context 0.2

## Local reranker

`context-find src "issue title with exact identifiers" --mode ranked --paths` proposes three Python files. Use scoped search alongside it, then inspect the owners, callers and relevant tests. Omit --paths to read them all. Use --mode union to retain the lexical top three as well. Union can double the input. These are suggestions for discovery. The default mode is unchanged.

The 13-feature pairwise logistic model scores lexical relevance, term rarity, identifier and declaration matches, path terms, literal filename mentions and file size. Training compares changed Python files with up to 15 highly ranked alternatives per issue. Changes are a noisy label. A file without edits can contain vital information. Training is deterministic on the 36 development IDs recorded in results/development.jsonl. It requires the ordered SWE-bench Verified JSON export, Python 3.12, tiktoken and curl. No model server or project index is required for inference.

```sh
python train.py tasks.json
python evaluate_rank.py tasks.json > rerank.jsonl
```

The 22 remaining Sphinx issues in dataset order were held out from development. On these, the learned ranking contained every reference source file in its top three on 10/22 issues. The previous ranking did so on 6/22. Both got 4/22 at rank one. At rank two the scores were 8/22 and 6/22 respectively. Ranking found 84 of 122 edit positions against 69 previously. Reading all three files cost 922,884 tokens compared with 751,471 previously. Union reached the same 84 positions at 1,239,387 tokens. The primary benefit is **better candidate paths**, with no demonstrated benefit to reading every candidate blindly. See [raw output](results/rerank.jsonl).

## Reuse across shell calls

```sh
context-find src "retry queue" --session my-unique-conversation
context-find src "retry queue" --session my-unique-conversation --refresh
```

Only supply --session when the original result is visible in the same conversation. A matching selection gets a short receipt only when shorter than the original. Changed selections are printed. The opt-in SQLite store under ~/.cache/context-meter contains SHA-256 digests scoped to the resolved project and conversation plus timestamps. Receipts expire after 30 minutes and expired rows are pruned on the next open. There is no background service. Forget the scope with --refresh after compaction, truncation or a lost result. Use a new identifier per conversation. Avoid shared identities. A successful stdout write does not prove that an agent read the output. No provider history is rewritten.

The [five-file repeat check](results/session.json) measured 66,463 tokens for full output and 111 tokens for the second identical calls. Explicit refresh restored the original bytes. All five modified files showed new evidence. This deliberately repetitive test is an upper bound for this sample. Skipping an unnecessary call is cheaper. Reproduce with `python session_bench.py` after installation.

## Evaluate cache-sensitive choices

`context-cost PAIRS.json --cache 0.1 --output 4` compares matching baseline and candidate records. Weights express the relative price of cached input and output in units of one fresh token. They are scenarios, not ChatGPT plan rates. Change them to match your deployment. A cache hit already counts toward input. Reasoning is part of output. The gate includes failed attempts in cost and refuses to recommend a policy that loses even one previously solved case, increases mean latency or fails to reduce weighted cost per solve. A promising result only qualifies for replication. The gate does not enforce provider billing or prevent errors.

## Live protocol

The [paired logs](results/live.md) split two development issues from six evaluation issues. Only compare profiles within each split. Development uses [batched](profiles/batched.md), and evaluation uses [ranked batch](profiles/ranked-batch.md). All eight issues were previously used for **offline** experiments, including ranker training. The evaluation is a new live prompt comparison, not a fully unseen test for the ranker. The 22 Sphinx issues used for ranking are separate from all eight.

The model is gpt-6.3-astra with medium reasoning. The harness gives Codex the issue and a fresh checkout at its base commit. The fixed prompt asks for a fix, relevant tests and no commit. Web search, hooks and memory are disabled. Native dependencies are on PATH. The same CLI is available to either arm. Each arm has a temporary Codex home and source directory. The original and reference controls run outside the model checkout. Tests execute after restoring the benchmark test files and applying the official test patch. Runs are serial with one attempt per completed profile per issue. The candidate goes first on 15731, 16255 and 17087. The baseline goes first on the other three evaluation issues. The evaluation cases cover template serialization, method signatures, sitemaps, numeric formatting, date input and migrations.

A disk guard stops long-running jobs when free space falls below 5.1 billion bytes. Each job deletes its temporary directory upon exit. A vanilla 14915 attempt was stopped by this guard and retried in a fresh checkout. The first attempt yielded no final usage event and is excluded from totals. Costs of interrupted work are unknown. Uncontrolled background activity, shared caches, time of day and model variation can influence latency. No deliberate cache flushing or artificial model-response replay is used.

To recheck a patch on an isolated, disposable test runner without credentials, pass an ordered Verified dataset JSON array, the prediction JSONL and the full instance ID. For example, `python live_grade.py tasks.json evaluation/v3.jsonl django__django-15731`. This downloads the exact Django base commit into a temporary directory and executes the supplied patch and tests. Only use trusted patches. The eight allowed revisions are recorded in [controls](results/controls.json). Python 3.11.18 was used with asgiref 3.6.0, pytz 2026.6 and sqlparse 0.6.1 except for 15103, which used Python 3.9.6 and sqlparse 0.5.3. Native evaluation is separate from the official SWE-bench Docker environment.

Times sum model command wall time and a native test invocation, excluding clone, install, reference controls and patch preparation. No guaranteed subscription-limit conversion follows from token counts. No common-model comparison with a published leaderboard was performed.
