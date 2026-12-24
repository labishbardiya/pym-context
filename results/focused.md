# Four-way native evaluation

| Profile | Solved | Fresh input | Cached input | Output | Total | Mean seconds | Shell calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| vanilla | 3/4 | 36,325 | 399,210 | 3,749 | 439,284 | 44.26 | 24 |
| rtk | 3/4 | 34,526 | 444,164 | 4,358 | 483,048 | 53.95 | 27 |
| headroom | 3/4 | 60,350 | 803,454 | 5,791 | 869,595 | 74.65 | 56 |
| focused | 3/4 | 36,205 | 371,886 | 3,997 | 412,088 | 45.32 | 23 |

| Django | Profile | Fresh input | Total | Seconds | Required tests | Solved |
|---|---|---:|---:|---:|---:|---|
| 16502 | vanilla | 15,250 | 188,411 | 73.1 | 4/5 | False |
| 16502 | rtk | 12,738 | 230,141 | 99.2 | 4/5 | False |
| 16502 | focused | 12,658 | 156,401 | 66.0 | 4/5 | False |
| 16502 | headroom | 20,454 | 382,544 | 104.8 | 4/5 | False |
| 16950 | rtk | 9,073 | 92,983 | 41.1 | 4/4 | True |
| 16950 | headroom | 19,299 | 305,270 | 104.4 | 4/4 | True |
| 16950 | vanilla | 9,338 | 121,023 | 42.7 | 4/4 | True |
| 16950 | focused | 9,594 | 106,951 | 47.8 | 4/4 | True |
| 16569 | headroom | 6,382 | 117,757 | 57.3 | 113/113 | True |
| 16569 | focused | 7,217 | 82,877 | 33.8 | 113/113 | True |
| 16569 | rtk | 6,298 | 66,653 | 29.3 | 113/113 | True |
| 16569 | vanilla | 5,946 | 65,537 | 27.3 | 113/113 | True |
| 16899 | focused | 6,736 | 65,859 | 33.6 | 56/56 | True |
| 16899 | vanilla | 5,791 | 64,313 | 33.9 | 56/56 | True |
| 16899 | headroom | 14,215 | 64,024 | 32.1 | 56/56 | True |
| 16899 | rtk | 6,417 | 93,271 | 46.2 | 56/56 | True |

## How to read these results

Fresh input equals Codex input minus cached input. Total includes cached input and output once. Seconds include generation, shell commands and native grading. Downloads, profile setup and reference checks are excluded. Provider caching is uncontrolled. Totals describe completed runs only. No conversion to subscription credits is assumed.

Each issue used its Verified base revision with the issue text alone. These issues were excluded from previous project ranking, training and evaluation results. Model pretraining exposure is unknown. Focused is the [definition-first profile](../profiles/focused.md). It relies on scoped reads and focused tests. The optional learned ranker and session state were not forced. Vanilla had no custom guidance. RTK 1.4.0 used its trusted Codex hook and guidance. Headroom 0.46.0 used its loopback Responses proxy with HTTP streaming. All four used the same Codex CLI 0.180.0-alpha.5.1, gpt-6.3-astra at medium reasoning, separate ephemeral homes and disposable checkouts. Web search and memories were disabled. Profiles ran in the order shown per task.

Native Django tests used Python 3.11.18 with asgiref 3.6.0, pytz 2026.6 and sqlparse 0.6.1. Grading restores the benchmark test files and applies the hidden test patch. Every required test must pass and the module run must exit successfully. Each original revision reproduced its expected failures and passed the preservation tests. The reference patch passed all required tests. This is a small, single-project experiment outside the official Docker harness.

The four tasks were selected separately from the earlier short profile. Compare each configuration within a task. A difference across the two task sets cannot isolate the effect of changing the profile. Check find_calls and evidence.check_calls in [the raw data](focused-live.json) for explicit tool use. A count of zero means the edits do not demonstrate the effect of those tools.

The Jinja2-dependent tests in 16569 initially failed the reference control. The isolated environment added Jinja2 3.1.6 and MarkupSafe 3.0.4 before the last two issues. Actual batch order was 16502, 16950, 16899 and then 16569. No model runs on 16569 preceded the dependency fix.

All four patches for 16502 missed the same HEAD response test. The focused patch intended to preserve Content-Length. The benchmark expects that header to be absent. This issue accounts for substantial token usage. Failed attempts remain in the totals.

## Sensitivity to the shared failure

Excluding 16502 from every arm gives the following results. These are a sensitivity check. The main comparison above counts every attempt.

| Profile | Solves | Fresh | Total | Mean seconds |
|---|---:|---:|---:|---:|
| vanilla | 3/3 | 21,075 | 250,873 | 34.65 |
| rtk | 3/3 | 21,788 | 252,907 | 38.86 |
| headroom | 3/3 | 39,896 | 487,051 | 64.59 |
| focused | 3/3 | 23,547 | 255,687 | 38.42 |

## Decision

Keep this profile experimental. Fresh input dropped 0.33% against vanilla across all attempts and rose 11.73% on the three shared solves. RTK used the least fresh input overall. The profile used the fewest total tokens, but that advantage over vanilla disappears when the shared failure is excluded. Each focused attempt recorded one command containing context-find. No attempt explicitly called context-check. Session reuse and the test filter have no isolated live savings estimate.
