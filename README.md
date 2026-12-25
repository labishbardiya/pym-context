# Pym Context

[![Installed CLI](https://github.com/labishbardiya/pym-context/actions/workflows/package.yml/badge.svg)](https://github.com/labishbardiya/pym-context/actions/workflows/package.yml) [![Evidence benchmark](https://github.com/labishbardiya/pym-context/actions/workflows/bench.yml/badge.svg)](https://github.com/labishbardiya/pym-context/actions/workflows/bench.yml) [MIT license](LICENSE)

Shrink coding-agent context. Keep the evidence.

Pym Context is a local Python CLI for deciding how much code to read. It returns a whole small file, an exact definition, or locations you can inspect. The default installation needs no model calls, third-party runtime dependencies or background index. It works with any agent that can use a shell.

## Quick start

Install with Python 3.10 or later in an isolated environment. For a command available across projects, use pipx.

```sh
pipx install git+https://github.com/labishbardiya/pym-context.git
pym-context --version
pym-context --instructions
```

To try it without pipx, use a local checkout.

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

On Windows use `.venv\Scripts\Activate.ps1` in PowerShell. To remove a pipx installation, run `pipx uninstall pym-context`.

## Set up your agent

From a project root, preview the change, apply it, then check the installation. Substitute an agent key from the table.

```sh
pym-context setup --agent codex --dry-run
pym-context setup --agent codex
pym-context doctor --agent codex
```

| Agent | Key | Agent | Key |
|---|---|---|---|
| Claude Code | `claude` | Codex | `codex` |
| OpenCode | `opencode` | OpenClaw | `openclaw` |
| Hermes | `hermes` | GitHub Copilot | `copilot` |
| Pi Coding Agent | `pi` | Cursor | `cursor` |
| Google Antigravity | `antigravity` | Grok Build | `grok` |
| Devin Local | `devin` | All project targets | `all` |

Use `--profile direct` with setup to select [direct-read guidance](profiles/auto.md) instead of the standard block. Setup adds project instructions. Nine targets share a single `AGENTS.md` block. Claude and Copilot use separate files. `pym-context remove --agent codex` removes the shared block for **all** agents reading that file. Preview removal with `--dry-run`. Installation alone changes no settings. [Target mappings, verification and removal](docs/agents.md)

All installers have file-level tests. Live benchmark results cover Codex only. Each agent decides whether to invoke the CLI. Pym does not automatically intercept commands, replace compaction or record chats.

## A first read

```sh
pym-context selection_state.py --outline
pym-context . SelectionState.render --chars 80
pym-context selection_state.py SelectionState.render
```

When the method exceeds the budget, the second query returns an inclusive range instead of a fragment.

```text
selection_state.py:27-41 (locations only, read these ranges or increase --chars)
```

## Map an issue before the first agent turn

```sh
pym-context . 'Check SelectionState and source_ranges' --brief
pym-context . - --brief < issue.txt
```

The experimental Python issue map emits up to three local declaration locations in 320 characters. It skips repeated names and may return nothing. Review the output before including it in a prompt. These are leads for inspection, never evidence of the correct fix. The command reads the issue and local Python sources without calling a model. Agent setup does not inject hints automatically.

## Optional language support

Python files use the standard library. For JavaScript, JSX, TypeScript, TSX, Go and Rust, install the optional structural parser. In a checkout with your virtual environment active, run the following.

```sh
python -m pip install '.[syntax]'
pym-context path/to/module.ts --outline
pym-context path/to/module.ts myFunction
```

Use a known file and an exact, unqualified name. These readers select supported declarations by line. Inspect nearby attributes, comments, imports and same-name declarations as needed. Directory discovery and dependency expansion remain Python-only. [Design and upstream comparisons](docs/design.md)

## How adaptive reading works

| Input | Response |
|---|---|
| Known path | Reads that file directly, skipping discovery. |
| Exact Python symbol or Class.method | Returns the complete declaration with decorators. Includes the rest of the file if it adds at most 240 characters and fits. |
| Large definition | Reports inclusive line ranges. Raise `--chars` or read those lines directly. |
| Multiple owners | Lists candidate locations. Use `--limit` to see more. |
| Prose or unresolved symbol | Ranks candidate paths using local code and query terms. |

The default source budget is 3,200 characters. It controls whether source is shown and never slices a function. Locations and ranked paths are navigation hints. Verify callers, imports, state and tests before editing. Inspect full files when behavior remains unclear. The discovery scope and Python limitations are documented in [Focused reads](FOCUSED.md).

## Live measurements

[All 12 matched issues](results/adaptive.md) · [Grading and controls](docs/benchmark.md) · [Local discovery benchmark](bench_discovery.py)

Fresh input means uncached input. Each profile ran on four different Django issues from SWE-bench Verified. Negative changes mean less fresh input than RTK on those same issues.

| Profile | Pym solves | Pym fresh | RTK fresh | Change vs RTK |
|---|---:|---:|---:|---:|
| [auto](results/auto.md) | 4/4 | 32,031 | 32,364 | -1.0% |
| [pym](results/pym.md) | 4/4 | 34,780 | 31,746 | +9.6% |
| [brief](results/brief.md) | 4/4 | 52,335 | 46,934 | +11.5% |

These are small, native test runs. No configuration consistently beats RTK. The direct-read profile had a narrow advantage in fresh input and used more total tokens. The automatic issue map remains opt-in. Use the local evidence tools where they save a broad read and check costs on your own workload.

```sh
context-cost results/auto.json --baseline rtk --candidate auto --require-fresh
```

## Earlier fresh input experiments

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

[Earlier paired runs](results/live.md) · [Ranking and session reuse](LAYERS.md) · [Research notes](RESEARCH.md)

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

## Contributing

[Development setup](CONTRIBUTING.md) · [Report a bug](https://github.com/labishbardiya/pym-context/issues/new/choose) · [Security and local data](SECURITY.md) · [MIT license](LICENSE)
