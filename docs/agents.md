# Agent setup

Pym Context runs in the coding agent's shell. Install it where the agent works, including inside a remote container if applicable. No API key or proxy is needed. Installation alone does not activate a hook.

## Try one query

Run these from the Pym Context checkout.

```sh
pym-context --version
pym-context . SelectionState.render --chars 80
pym-context selection_state.py SelectionState.render
context-meter selection_state.py --symbol SelectionState
```

The first lookup gives the location. The second reads the method. The third includes the enclosing class and its local dependency definitions. In your own repository, use the narrowest directory containing the source.

## Add project guidance

Run `pym-context --instructions` and review the text. Add it to an existing instruction file without replacing project rules. Codex projects can put it in `AGENTS.md`. Claude Code projects can use `CLAUDE.md`. Other shell-capable agents can use their project instructions. Start a new session and ask the agent to locate a method, show the command it used, and explain how the method is called. Look for the command in the session log. For small, known files a direct read is usually simpler.

## Recover missing context

- For a partial result, request the full file or increase `--chars`. Check the enclosing class, inherited behavior, imports and tests.
- If multiple paths match, inspect each relevant path. Use `--limit` to expand the list. Dynamic names may need a normal text search.
- If a receipt refers to an earlier excerpt that is no longer visible, rerun with `--refresh` and the same session ID or omit session reuse entirely.
- If the CLI is missing, check the agent's PATH. A tool installed on the host may be absent in a container.
- For non-Python code use `context-meter FILE --match REGEX -C 3` or your regular code search. Python symbol lookup does not parse other languages.

## Turn it off

Remove just the guidance you added. If you installed with pipx, run `pipx uninstall pym-context`. No background service is started. Optional digest receipts from `context-find --session` live under `~/.cache/context-meter/`.
