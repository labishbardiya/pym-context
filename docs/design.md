# Retrieval design and upstream comparisons

Each layer has a different failure mode. Pym makes navigation cheap while keeping full evidence recoverable. No published percentage from another project is treated as an end-to-end speedup here.

| Layer | Reference and decision | Check |
|---|---|---|
| Discovery | [Aider's repository map](https://github.com/Aider-AI/aider/blob/main/aider/repomap.py) is useful for large repositories. Pym prunes generated directories before walking them, uses exact declarations first and reranks ambiguous owners from the texts it already has. It has no persistent repository graph. | Ambiguous matches list paths. A test counts reads per candidate. |
| Structure | [ast-grep](https://github.com/ast-grep/ast-grep) provides an optional MIT-licensed structural parser for non-Python files. [Tree-sitter](https://github.com/tree-sitter/py-tree-sitter) is another option when fine-grained grammar control matters. The default Python path uses the standard library. | Compare exact declaration lines, including export statements. Test malformed and absent symbols separately. |
| Dependencies | [Serena](https://github.com/oraios/serena) uses language servers for semantic navigation. Pym follows local Python names and direct self/cls method references. It does not resolve runtime types or inheritance. | Inspect dynamic calls manually. Cycle tests guard against duplicate output. |
| Command output | [RTK](https://github.com/rtk-ai/rtk) is the command-compression baseline. Pym filters recognized unittest success lines only when their count matches the summary. A temporary file bounds memory for verbose tests. | Exit failures and streams over 4 MiB bypass compression. Unknown logs pass through. |
| Reuse | [Headroom](https://github.com/headroomlabs-ai/headroom) is the proxy baseline. Pym uses optional local digest receipts with an explicit session scope. File changes outside a selected block invalidate the receipt. | Refresh after context loss. Expiration, modified sources and cross-session isolation are tested. |
| Agent setup | [Token Optimizer](https://github.com/alexgreensh/token-optimizer) inspired the installation experience. Its [noncommercial license](https://github.com/alexgreensh/token-optimizer/blob/main/LICENSE) differs from Pym's MIT license. Pym implements its own reversible instruction file manager. | Setup, repeat setup, doctor, removal and refusal of edited blocks. |
| Evaluation | [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) illustrates a minimal shell baseline. Pym holds the Codex model and prompt constant while changing the agent configuration. | Separate required tests, fresh input, cache hits, output tokens and time. Count losses individually. |

The CLI does not collect conversations, train on your files or start a network service. Parser output is a selection, never a substitute for running tests.
