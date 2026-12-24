# Pym Context

Shrink coding-agent context. Keep the evidence.

Pym Context is a local Python CLI for deciding how much code to read. It returns a whole small file, an exact definition, or locations you can inspect. It has no model calls, runtime dependencies or background index. It works with any agent that can use a shell.

## Quick start

Use Python 3.10 or later. Run these commands from a clean directory.

```sh
git clone https://github.com/labishbardiya/pym-context.git
cd pym-context
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
pym-context selection_state.py SelectionState.render
pym-context . SelectionState.render --chars 80
pym-context . "cached receipt expiration"
```

For use across projects, run `pipx install .` from this checkout. To try the [adaptive profile](profiles/auto.md), merge its guidance into your agent instructions. Installation leaves your settings alone. The experimental command `context-auto` remains an alias for `pym-context`.

## How adaptive reading works

| Input | Response |
|---|---|
| Known path | Reads that file directly, skipping discovery. |
| Exact Python symbol or Class.method | Returns the complete declaration with decorators. Includes the rest of the file if it adds at most 240 characters and fits. |
| Large definition | Reports inclusive line ranges. Raise `--chars` or read those lines directly. |
| Multiple owners | Lists candidate locations. Use `--limit` to see more. |
| Prose or unresolved symbol | Ranks candidate paths using local code and query terms. |

The default source budget is 3,200 characters. It controls whether source is shown and never slices a function. Locations and ranked paths are navigation hints. Verify callers, imports, state and tests before editing. Inspect full files when behavior remains unclear. The discovery scope and Python limitations are documented in [Focused reads](FOCUSED.md).

## Fresh input experiment

[Definition retrieval and test filtering](FOCUSED.md) · [Revised four-way results](results/focused.md)

```sh
context-find . SelectionState.render --mode definition --locate
context-find . SelectionState.render --mode definition
context-check python -m unittest -v
context-cost results/focused-live.json --baseline vanilla --candidate focused --require-fresh
```

The [fresh profile](profiles/fresh.md) limits redundant reads, scopes searches and keeps test failures visible. Try it in a separate Codex profile. [Four-way results and caveats](results/fresh.md) cover matched runs only.

```sh
context-cost results/fresh.json --baseline vanilla --candidate fresh --require-fresh
```

Use `rtk` or `headroom` as the baseline to check another comparison. The flag requires a drop in uncached input both overall and on shared solves, alongside lower weighted cost per solve, no loss of previously solved issues and no increase in mean latency. A passing comparison merits replication. A single run cannot establish accuracy parity.

## New in 0.2

[Live paired runs](results/live.md) · [Learned ranking, local state and cache-sensitive evaluation](LAYERS.md) · [Candidate profile](profiles/ranked-batch.md)

For known code, use direct reads. When the owner is unclear, start with `context-find src "issue identifiers" --mode ranked --paths`. Inspect callers and tests before editing. The classifier was trained on public source changes. It does not learn from personal files or send code to a service. Path discovery, session receipts and cost analysis are optional.

## Try it

Use Python 3.10+ inside this repository. The first command needs no installation.

```sh
python3 meter.py meter.py --symbol source
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/context-meter meter.py --symbol search
.venv/bin/context-meter bench.py --match 'Evidence regression' -C 4
printf '[{"status":"ok"},{"status":"failed","id":7}]' | .venv/bin/context-meter - --where status failed
```

For use in other projects, run `pipx install .` from this folder or add the virtual environment's bin directory to PATH. On Windows use .venv\Scripts. Start with the [batched reading instructions](profiles/batched.md) from our [two-task pilot](VERIFIED.md). Merge the guidance into an existing project or global instructions file if desired. Keep existing guidance. The CLI runs on demand. Installing it alone does not change any assistant's behavior.

## A practical reading loop

1. Find the owner with a scoped search such as `rg -n 'def search|search\(' -g '*.py'`. When you know the file, skip discovery.
2. Use `--symbol search` for complete top-level definitions, decorators and recursively referenced names within a Python file. Use `--symbol Class.method` for one method. Check the full class for inheritance, class state, decorators and sibling methods. Source stays in file order with line ranges. The selector parses code without importing it.
3. Use `--match 'error|failed' -C 3` on other languages or logs. This merges overlapping windows. Use literal grep when all you need is the matching lines. Use `--where status failed` on flat arrays when you know the field and value. It compares Python string forms and reserializes JSON. Use raw text for precision-sensitive numbers or ambiguous types.
4. Read more when warranted. Static names overinclude shadowed locals and can miss dynamic dispatch, conditional definitions, closures, cross-file bindings and runtime configuration. Inspect callers, tests and exact source with `--full` when needed. Never patch or execute the excerpts directly. Missing matches fail with a nonzero exit code.
5. Reuse a previous selection only if still visible. Add `--digest` to get its SHA-256 on stderr. Supply that value with `--seen HASH` on a later identical query to return a short receipt when the selected bytes match. This says nothing about other lines. Omit after context compaction. For small reads, skip the extra hash.
6. Check diffs, run focused tests and widen coverage as risk warrants. Keep the final response focused on outcomes, evidence and unresolved issues.

The CLI reads whole inputs into local memory. Use trusted regular expressions and bounded files. Output can include secrets. Review what you send to a model. No cache or proxy is required. Existing RTK hooks can stay in place.

See [Verified pilot](VERIFIED.md) for task-level instrumentation and its limitations.

## Reproduce

```sh
.venv/bin/python -m pip install tiktoken==0.14.0
.venv/bin/python -m unittest
.venv/bin/python bench.py --out report.json
# Optional comparison with RTK 1.4.0 on PATH and a separate Headroom environment
python3 -m venv .venv-headroom
.venv-headroom/bin/python -m pip install headroom-ai==0.46.0
.venv/bin/python bench.py --rtk --headroom .venv-headroom/bin/python --out expanded.json
```

The tokenizer downloads its vocabulary on first use. Headroom runs in offline mode. The benchmark passes temporary home and XDG folders to comparison tools. Match CPython 3.12.16 for the closest comparison. The workload uses the installed standard library, so changes between Python releases can affect results.

[Results and limitations](RESULTS.md) · [Per-case JSON](results/comparison.json) · [Inspection notes](INSPECTION.md)

GitHub Actions runs the core suite on pushes, pull requests, manual dispatch and Mondays after publication with Actions enabled. It uploads a report and fails on missing required evidence, a changed case count or more than 35% of full input tokens remaining in the combined selection. This is a regression guard for this fixture mix. External comparisons are opt-in locally.

## Find likely source files from an issue

With the CLI installed, use `context-find src "DateFormat.Y is not zero-padded" --paths` for ranked paths. Drop `--paths` for excerpts. Pass `-` as the issue to read stdin. This is an experimental Python-only discovery tool. It scans local files, scores uncommon identifiers and title matches, then combines up to three windows per file and expands intersecting functions. It ignores symlinks, hidden directories, common build and environment paths, and files over 2 MB. It does not apply your gitignore. Scope the root carefully. No external model or persistent index is used.

See [eight-task retrieval replay](BATCHES.md) before using the [optional discovery instructions](profiles/discovery.md). Always verify the candidate files, complete control flow and tests. The [revised batching prompt](profiles/batched-v2.md) is a live-test candidate only.

### Pick a retrieval mode

Use the [research notes](RESEARCH.md) and [offline comparison](BATCHES.md) to choose an option. These commands are for Python source discovery. The source path should be as narrow as feasible.

```sh
context-find src "unexpected handling of nested options" --paths
context-find src "unexpected handling of nested options" --mode owner
context-find src "unexpected handling of nested options" --mode full
context-find src "unexpected handling of nested options" --mode complete
```

- Use the original default for inexpensive navigation. Start with a known path or symbol when available.
- Owner adds declaration, error text and path matches. Full reads all three top lexical candidates. Complete combines those two selections. The name refers to coverage of the primary files only. None guarantees the correct file is present.
- Wide preserves original excerpts and adds definitions. Adaptive expands some files in full. Balanced is an experimental low-token mode that lost relevant lines.
- With `--digests`, each printed file block gets an identity on stderr. Pass `--seen HASH` once for each block you still have. Changed or shifted blocks return in full. Omit the flags when the previous text is unavailable. Digests confirm selected bytes only.
- The CLI never edits the repository or auto-installs instructions. The optional analysis scripts read benchmark data and download archives. They are separate from the CLI.
