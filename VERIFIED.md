# SWE-bench Verified pilot

This pilot uses the [Verified dataset](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified) and native test environments. It is **not an official Docker evaluation**. The two issues are small, Python-only convenience samples with local tests. Results cannot estimate population solve rate. The reference fixes were used only for evaluator controls, outside model workspaces.

## Protocol

- Dataset parquet SHA-256 `a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd`. Read once. Give only the issue description and standard task instruction to Codex. Each attempt gets a fresh checkout pinned to the dataset base commit and a dedicated Codex home. Keep evaluator data outside the checkout. These are separate directories, not isolated virtual machines.
- Codex CLI 0.180.0-alpha.5.1, gpt-6.3-astra, medium reasoning, workspace-write sandbox, disabled web search and memories, ephemeral runs. Same test environment on PATH. Vanilla has no global agent guidance or hooks. RTK 1.4.0 uses the trusted RTK hook and its guidance. Headroom 0.46.0 uses a local proxy. The selector and batched profiles use the files in profiles/ with context-meter on PATH. Commands counted from completed Codex command events. A profile can influence a run even when the agent never calls the CLI.
- Flask base 7ee9ceb71e868944a46e1ff00b506772a53a4f1d. Python 3.11.18, repository test requirements, Werkzeug 2.3.8, Click 8.1.7, Jinja2 3.1.6 and itsdangerous 2.1.2. Invoke pytest on the task's one FAIL_TO_PASS and 59 PASS_TO_PASS IDs.
- Django base d01709aae21de9cd2565b9c52f32732ea28a2d98. Same Python with asgiref 3.6.0, sqlparse 0.6.1 and pytz 2026.6. Run `python tests/runtests.py utils_tests.test_datastructures --parallel 1 --verbosity 2` with the checkout on PYTHONPATH. One FAIL_TO_PASS and 43 PASS_TO_PASS tests.
- Apply the candidate patch to a fresh base. Restore the task's test file to its base version before applying the dataset test patch, so candidate-added tests cannot satisfy grading. The original baselines failed the expected single test and the dataset reference patches passed 60/60 and 44/44 respectively.
- Measure wall time around the entire Codex subprocess, including tool calls. Record evaluator time separately. Exclude environment setup, downloading, proxy warmup and queueing between attempts. Total tokens = input + output. Cached input is contained in input. Reasoning is contained in output. Usage limits and cost are not inferred.
- One sample per task per profile. Run order was not randomized. The batched variant was developed after observing the Flask results. Interpret differences as exploratory. Separate warm cache, CLI startup, agent variation and provider load can dominate a small comparison. Do not pool the two profiles or pick the best attempt per issue.

## Capture and official evaluation

Prepare a disposable checkout, a task JSON containing instance_id, base_commit and problem_statement, and a separate authorized CODEX_HOME with config.toml for each arm. The arm argument labels a run. It does not install tools or configure authentication. Verify RTK hook trust and proxy traffic independently. Use isolated hosts without access to evaluation data or private files for controlled comparisons. Generation consumes real model allowance.

```sh
python verified.py capture vanilla task.json checkout home-vanilla runs --model MODEL
# Repeat with rtk, headroom and meter in separate checkouts and profiles.
# For each arm, merge its predictions and run the official harness on an appropriate runner.
cat runs/vanilla/*/prediction.jsonl > vanilla.jsonl
python -m swebench.harness.run_evaluation --dataset_name princeton-nlp/SWE-bench_Verified --predictions_path vanilla.jsonl --run_id vanilla --max_workers 1
# Save each arm's official harness summary as runs/ARM/official.json.
python verified.py summary runs
```

See the [evaluation guide](https://www.swebench.com/SWE-bench/guides/evaluation/) for hardware and dependencies. Summary requires identical instance sets, one model, and no reported infrastructure errors. Keep failed attempts in an external run ledger. Do not silently drop or replace them. A generation failure leaves an incomplete directory for inspection.

For a local retrieval-only check use `python method_bench.py /path/to/flask/src/flask` at the commit above. The method selector retained the requested body in 263/263 queries. It omits neighboring methods and class state. The class selector provides more context. [Raw timings](results/flask-methods.json) exclude model inference, shell startup, disk reads and tokenization.

## Reading the results

[Per-attempt table](results/pilot.md) · [Raw Codex usage and native grades](results/pilot.json)

The first selector profile made three explicit CLI calls across two tasks. It took more turns and tokens than vanilla overall. The second profile suggested grouping independent reads and leaving the selector optional. Both attempts used ordinary shell tools without calling Pym Context. The difference cannot be attributed to the selector algorithm. Flask drove most of the reduction. On Django the batched profile used 600 more tokens than vanilla. The sample is too small for a quality guarantee.

Headroom ran on loopback with its ONNX model loaded and the Responses endpoint using HTTP streaming. The Flask run included a 10-second cl100k_base vocabulary timeout and fallback to an estimate inside Headroom. Codex's own usage counters provide the reported counts. The proxy's connection path, startup and tool schema transformations can all affect results. Proxy request compression does not guarantee fewer requests or lower session usage.

To repeat the native checks in the same prepared Python environments, export the Verified test split as a JSON array with its original string fields. Keep this file away from the model workspace. Supply a Git repository containing the pinned base commit and a single prediction JSONL row. Run in a disposable environment without credentials. The tests execute candidate code.

```sh
python pilot_score.py tasks.json /path/to/base-repo prediction.jsonl
```

This grader supports only the two listed instances. It checks each required test ID, including the regression test, and reports missing or failed names. No evaluator downloads are triggered. The bundled measurements exclude provisioning. End-to-end seconds sum Codex wall time and a separate native test invocation. Patch application and environment setup are excluded.

The model ran Flask in order vanilla, RTK, selector, batched, then Headroom. Django ran batched, selector, RTK, vanilla, then Headroom. The same local proxy handled both Headroom attempts and logged 18 compressed responses. Proxy model weights were warmed before the first attempt, but the auxiliary vocabulary was cold.
