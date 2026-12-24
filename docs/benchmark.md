# How we compare coding-agent profiles

The question is whether an agent can fix the same issues with less **fresh input**. Each row in a live report comes from a complete model turn and a native Django test run. The suite is small and deliberately restricted to tests that can be validated on this machine. It is not an official SWE-bench leaderboard submission.

## Controls

- Choose SWE-bench Verified IDs outside the project's prior training, retrieval and live result sets. This addresses overlap within this project. It cannot rule out prior model exposure. Separate cohorts use different issues.
- Fetch each Django revision at its recorded base commit. Apply the benchmark tests to the unmodified tree. Require every FAIL_TO_PASS case to fail and every PASS_TO_PASS case to pass. Repeat with the reference patch and require a clean pass. Exclude issues failing either control before model generation.
- Use native Python 3.11.18, asgiref 3.6.0, sqlparse 0.6.1, pytz 2026.6, Jinja2 3.1.6 and MarkupSafe 3.0.4 for the adaptive cohorts. Use the same environment in all arms of a task. Native environments can differ from official Docker images.
- Run one agent at a time in a new checkout with a separate ephemeral Codex home. Disable memories and web search. Rotate the order as listed in each report. The model receives the issue text and the same instruction to fix it, run relevant tests and leave changes uncommitted. No reference fix or hidden test is supplied to the model.
- Use gpt-6.3-astra, medium reasoning and the workspace-write sandbox. Vanilla has no additional instructions. RTK 1.4.0 has its trusted Codex command hook and default guidance. Headroom 0.46.0 uses a warmed local ONNX compressor and the HTTP Responses proxy. Pym runs the recorded profile with the reader on PATH. A profile permits direct reads. Shell usage is checked separately.
- Record the generated patch, then restore benchmark test paths before applying the evaluator's hidden test patch. Require all named tests and a successful module run. Check [the grader](../live_grade.py) and [controls](../results/controls.json). Patches are untrusted. Use an isolated runner without user data or credentials for grading.

## Counters

Fresh input equals input less cached input. Total equals input plus output. Reasoning and cached input already appear in these fields and are never counted twice. Latency includes model execution, shell calls and one native grade. It excludes dependency setup, checkout and reference controls. Cache state, background activity, model nondeterminism and provider transport affect measurements. No conversion to subscription allowance is assumed.

Retain completed failures in totals. A shared solve means both arms solved the issue. Report individual losses even if a different win offsets them. Total usage on interrupted attempts may be unknown. Unmatched cases cannot support a paired claim.

## Replay the reports

Run `context-cost` on one paired JSON file at a time. Use keys from that report. For example, from a checkout with the package installed:

```sh
context-cost results/focused-live.json --baseline rtk --candidate focused --require-fresh
```

With the flag, a candidate must reduce fresh input overall and on shared solves, lose no previous solves, reduce weighted cost per solve, and avoid increasing mean time. The cache and output weights are user-set scenarios. The default values of 0.1 and 4 are illustrative. A green result means replicate on more tasks.

The [earlier run guide](../VERIFIED.md) describes how to capture agent events. Live runs consume real usage. Repository CI runs deterministic checks without calling a paid model.

## Isolated retrieval checks

Copy `bench_discovery.py` outside the checkout, then run it with the Python interpreter from each installed wheel's virtual environment. This avoids importing the current source by accident. The fixture generates 60 eligible files and 500 files under node_modules, five ambiguous owners and one sibling dependency. It checks for ambiguity, counts source reads and reports a median over 12 iterations.

On a local Mac, the 0.3.0 wheel opened 120 files per lookup and missed the sibling dependency. The 0.4.0 wheel opened 60 and included the sibling. Local medians were 22.60 and 1.41 ms respectively. The fixture intentionally stresses excluded directories and does not predict end-to-end model latency.

## Issue-map experiment

A follow-up tests an explicit retrieval step. Its [brief profile](../profiles/brief.md) uses the same issue prompt plus a local invocation of `pym-context . - --brief` before generation. Its only inputs are the issue statement and unpatched repository. The reader has no access to reference edits through its arguments. The harness appends the returned file locations if present. Time includes the scan. Codex's usage counters include the appended text. This experiment changes both profile text and hint delivery. It does not isolate the value of either one.

For a disposable checkout prepared as in [the run guide](../VERIFIED.md), put the brief profile in the isolated meter home's AGENTS.md, install the CLI on PATH, and add `--brief` to `verified.py capture meter`. This runs a real, usage-consuming model attempt. Run the other arms without the flag. The comparison is a native evaluation unless predictions are separately graded by the official harness.
