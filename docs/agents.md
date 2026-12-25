# Set up a coding agent

Pym Context is an on-demand CLI with an optional project instruction installer. It does not intercept your shell or alter model traffic. The instructions ask the agent to read known code directly, scope searches, check callers, keep regression coverage and investigate failures. You can inspect the [exact rule](../profiles/pym.md).

## One project

Install the CLI in the environment where the agent's shell runs. Run these commands at the project root. The default scope is the current directory. To choose another directory, pass `--root PATH` to every command.

```sh
pym-context --version
pym-context setup --agent codex --dry-run
pym-context setup --agent codex
pym-context doctor --agent codex
git diff
git status --short
```

Inspect new files as well as tracked diffs. Start a new agent session. Ask the agent to run `pym-context --version`, locate a known method, then inspect its callers. Check the command log. For small, known files a direct read is usually simpler. A successful doctor check confirms the CLI is on PATH and the expected block exists. Only the host can confirm that it loaded or followed those instructions.

## Choose a profile

The default on a new installation is `standard`. To use the [direct-read profile](../profiles/auto.md), which points to the same CLI through its `context-auto` alias, run the following commands.

```sh
pym-context setup --agent codex --profile direct --dry-run
pym-context setup --agent codex --profile direct
pym-context doctor --agent codex --profile direct
```

Change back with `--profile standard`. Omitting the option preserves existing managed guidance. The switch replaces only a recognized, unmodified block. It affects every agent reading that file. Neither profile enables automatic issue-map injection. The [live runs](../results/adaptive.md) were small and used isolated configurations. They do not estimate savings with overlapping global instructions or hooks.

## Choose a target

| Agent | Value for `--agent` | Project file | Host reference |
|---|---|---|---|
| Claude Code | `claude` | CLAUDE.md | [Memory](https://code.claude.com/docs/en/memory) |
| Codex | `codex` | AGENTS.md | [Project guidance](https://developers.openai.com/codex/guides/agents-md/) |
| OpenCode | `opencode` | AGENTS.md | [Instructions](https://opencode.ai/docs/instructions) |
| OpenClaw | `openclaw` | AGENTS.md | [Agent workspace](https://docs.openclaw.ai/concepts/agent-workspace) |
| Hermes | `hermes` | AGENTS.md | [Project initialization](https://github.com/NousResearch/hermes-agent/blob/main/hermes_cli/init_command.py) |
| GitHub Copilot | `copilot` | .github/copilot-instructions.md | [Repository customization](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions) |
| Pi Coding Agent | `pi` | AGENTS.md | [Configuration](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/configuration.md) |
| Cursor | `cursor` | AGENTS.md | [Rules](https://cursor.com/docs/context/rules) |
| Google Antigravity | `antigravity` | AGENTS.md | [Workspace rules](https://antigravity.google/docs/rules/) |
| Grok Build | `grok` | AGENTS.md | [Grok agent](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-agent/README.md) |
| Devin Local | `devin` | AGENTS.md | [Local customization](https://docs.devin.ai/desktop/devin-local/customizations) |

All eleven installer targets have local file and round-trip tests. Live model measurements cover Codex only. These integrations depend on each host's project instruction support and shell permissions. Use the configured workspace root for OpenClaw. For containers and remote agents install the CLI inside the worker. No cloud agent provisioning, native hooks, transcript access, or automatic compaction is included.

## Shared files and removal

`pym-context setup --agent all` writes three distinct files at most. Agents using AGENTS.md share one block. Removing that block via **any** of those agent names affects them all. Some hosts also read multiple instruction files. Check for duplicate guidance and higher-priority overrides. Use a single target when possible.

The installer rejects symlink targets and modified markers. Repeated setup leaves the original block in place. It checks all targets before writing and replaces each file individually. It does not claim transactional writes across files. Back up untracked files first. Edited blocks require manual review.

```sh
pym-context remove --agent codex --dry-run
pym-context remove --agent codex
# For a project configured with all targets
pym-context remove --agent all
```

The remover preserves surrounding text. A file created by setup is deleted only when the block is the entire contents. An empty parent directory may remain. To opt out of file changes entirely, run `pym-context --instructions` and paste it into your preferred agent configuration. To remove the executable after removing the rules, use `pipx uninstall pym-context` for pipx installs.

## Missing evidence

- For partial output increase `--chars`, inspect the full file or use `context-meter FILE --symbol Class.method` for local Python dependencies. Check the enclosing class, inherited behavior, imports and tests.
- If multiple paths match, inspect each relevant path. Use `--limit` for more. Dynamic names may need a normal text search.
- For earlier excerpts no longer visible, run `context-find` with `--refresh` and the same session ID or omit session reuse entirely.
- If a parser is unavailable or input is malformed, use raw source or `context-meter FILE --match REGEX -C 3`.
