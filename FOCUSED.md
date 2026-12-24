# Finding a definition before reading the whole module

Use `context-find` when you have a Python identifier and need the owning file. For a known path, read it directly. Use the ranked path search for prose.

```sh
context-find . SelectionState.render --mode definition --locate
context-find . SelectionState.render --mode definition
context-find . SelectionState.render --mode focused
context-find . "SQLite receipt expiry" --mode ranked --paths
```

The first command prints inclusive, one-based locations. The second includes the complete method and its decorators. The third follows local names through module-level definitions and imports. It can be much longer. Multiple names must occur in the same module. Ambiguous matches use the existing ranker for ordering when they exceed the file limit. The command reports how many candidates were left out. Increase `--limit` to see more.

These selectors cover top-level Python classes and functions and direct methods. They skip hidden or generated directories, symlinks and files over 2 MB. Syntax errors, dynamic dispatch, inherited methods, conditional bindings, class state, aliases and indirect dependencies can require a broader search. Always check the enclosing class, callers and relevant tests before edits. Expand to full files if there is any doubt.

A unique `--session` can suppress repeated identical excerpts that are still visible in the conversation. Use `--refresh` after compaction. The default is stateless. The optional test wrapper buffers combined stdout and stderr and drops simple passing unittest lines only for a successful exit with a matching count and an OK summary. It retains other output. Use it for bounded, noninteractive test runs. Run tests directly when streaming output or inspecting each test name matters.

```sh
context-check python -m unittest -v
python focused_bench.py
```

## Local measurements

[Raw measurements](results/focused.json) use o200k_base on five fixed queries from the Python standard library. These measure text returned, not model usage. Each method answers a different question. Locations alone provide no source. The original window can omit part of a long class.

| Returned information | Tokens |
|---|---:|
| Files | 66,455 |
| Original windows | 8,282 |
| Definition locations | 34 |
| Exact definitions with scope reminder | 8,059 |
| Definitions with local dependencies | 17,369 |
| Identical repeated dependency selections, session enabled | 101 |

The 31-test passing log took 549 tokens before filtering and 16 after. Runtime strings and Python versions affect counts. The benchmark verifies that a failing exit returns the original bytes and that the definition mode selects the same source as an explicit symbol read. It cannot establish solve rate or subscription savings.

The [first live comparison](results/fresh.md) uses a short guidance profile. The [revised profile](profiles/focused.md) adds the new commands. Compare against concurrent controls on the same issues. Changing both the tasks and the profile prevents attributing any difference across batches to one layer.
