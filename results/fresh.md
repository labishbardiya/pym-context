# Four-way native evaluation

| Profile | Solved | Fresh input | Cached input | Output | Total | Mean seconds | Shell calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| vanilla | 4/4 | 32,639 | 417,150 | 4,434 | 454,223 | 55.89 | 25 |
| rtk | 4/4 | 32,179 | 363,745 | 3,653 | 399,577 | 39.79 | 23 |
| headroom | 4/4 | 64,170 | 509,118 | 4,785 | 578,073 | 73.97 | 34 |
| fresh | 4/4 | 32,192 | 413,849 | 3,944 | 449,985 | 62.54 | 26 |

| Django | Profile | Fresh input | Total | Seconds | Required tests | Solved |
|---|---|---:|---:|---:|---:|---|
| 16819 | vanilla | 9,739 | 123,971 | 55.1 | 39/39 | True |
| 16819 | rtk | 9,967 | 127,742 | 42.1 | 39/39 | True |
| 16819 | fresh | 9,046 | 124,113 | 128.0 | 39/39 | True |
| 16819 | headroom | 15,886 | 99,751 | 78.5 | 39/39 | True |
| 16642 | rtk | 5,880 | 65,335 | 27.5 | 22/22 | True |
| 16642 | headroom | 16,231 | 207,686 | 85.6 | 22/22 | True |
| 16642 | vanilla | 5,732 | 76,566 | 56.5 | 22/22 | True |
| 16642 | fresh | 6,300 | 91,304 | 32.3 | 22/22 | True |
| 16877 | headroom | 16,304 | 144,170 | 78.3 | 4/4 | True |
| 16877 | fresh | 9,185 | 136,344 | 54.5 | 4/4 | True |
| 16877 | rtk | 8,810 | 120,309 | 52.9 | 4/4 | True |
| 16877 | vanilla | 9,645 | 154,225 | 70.3 | 4/4 | True |
| 16595 | fresh | 7,661 | 98,224 | 35.4 | 38/38 | True |
| 16595 | vanilla | 7,523 | 99,461 | 41.6 | 38/38 | True |
| 16595 | headroom | 15,749 | 126,466 | 53.5 | 38/38 | True |
| 16595 | rtk | 7,522 | 86,191 | 36.6 | 38/38 | True |

## How to read these results

Fresh input equals Codex input minus cached input. Total includes cached input and output once. Seconds include generation, shell commands and native grading. Downloads, profile setup and reference checks are excluded. Provider caching is uncontrolled. Totals describe completed runs only. No conversion to subscription credits is assumed.

Each issue used its Verified base revision with the issue text alone. These issues were excluded from previous project ranking, training and evaluation results. Model pretraining exposure is unknown. Fresh is the [short retrieval profile](../profiles/fresh.md). It relies on scoped reads and focused tests. The optional learned ranker and session state were not forced. Vanilla had no custom guidance. RTK 1.4.0 used its trusted Codex hook and guidance. Headroom 0.46.0 used its loopback Responses proxy with HTTP streaming. All four used the same Codex CLI 0.180.0-alpha.5.1, gpt-6.3-astra at medium reasoning, separate ephemeral homes and disposable checkouts. Web search and memories were disabled. Profiles ran in the order shown per task.

Native Django tests used Python 3.11.18 with asgiref 3.6.0, pytz 2026.6 and sqlparse 0.6.1. Grading restores the benchmark test files and applies the hidden test patch. Every required test must pass and the module run must exit successfully. Each original revision reproduced its expected failures and passed the preservation tests. The reference patch passed all required tests. Issue 16429 was replaced with 16819 before generation because only two of four expected failures reproduced. This is a small, single-project experiment outside the official Docker harness.

The 16819 fresh attempt overlapped a machine pause. Its recorded time is retained. A Headroom attempt on the same issue ended before final usage was available. Its cost is unknown and excluded. The completed retry used a fresh checkout.

## Sensitivity and setup costs

- vanilla averaged 56.15 seconds excluding 16819.
- rtk averaged 39.02 seconds excluding 16819.
- headroom averaged 72.48 seconds excluding 16819.
- fresh averaged 40.73 seconds excluding 16819.

The earlier cold Headroom run on 16819 passed all 39 tests with 18,399 fresh tokens, 144,370 total tokens and 67.10 seconds. The main comparison uses the run after ONNX warm-up. An initial 16642 Headroom attempt ended with a credit error before final usage. Both incomplete attempts are excluded. Proxy evidence fields count matching log strings, not unique requests. RTK evidence counts commands containing the RTK prefix.
