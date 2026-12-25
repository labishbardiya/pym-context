# Adaptive retrieval runs

All three profiles were measured on separate four-task cohorts. Each row compares one profile against controls on the same issues. These results cannot isolate changes between versions. The original runs were serial and used separate Codex homes. No global Pym or RTK instructions were injected into vanilla. See the [protocol](../docs/benchmark.md).

## Direct reads first

[Per-task report](auto.md) · [Profile](../profiles/auto.md) · [JSON](auto.json)

| Configuration | Solved | Fresh input | Total tokens | Mean seconds |
|---|---:|---:|---:|---:|
| vanilla | 4/4 | 31,934 | 462,993 | 46.72 |
| rtk | 4/4 | 32,364 | 403,847 | 42.86 |
| headroom | 4/4 | 47,912 | 680,188 | 58.44 |
| auto | 4/4 | 32,031 | 468,579 | 47.35 |

Fresh input was 1.0% lower than RTK.

## Installer guidance

[Per-task report](pym.md) · [Profile](../profiles/pym.md) · [JSON](pym.json)

| Configuration | Solved | Fresh input | Total tokens | Mean seconds |
|---|---:|---:|---:|---:|
| vanilla | 4/4 | 31,151 | 405,479 | 39.31 |
| rtk | 4/4 | 31,746 | 378,479 | 39.13 |
| headroom | 4/4 | 64,523 | 586,346 | 55.64 |
| pym | 4/4 | 34,780 | 509,624 | 48.27 |

Fresh input was 9.6% higher than RTK.

## Issue map

[Per-task report](brief.md) · [Profile](../profiles/brief.md) · [JSON](brief.json)

| Configuration | Solved | Fresh input | Total tokens | Mean seconds |
|---|---:|---:|---:|---:|
| vanilla | 4/4 | 45,717 | 747,224 | 75.17 |
| rtk | 4/4 | 46,934 | 671,652 | 65.94 |
| headroom | 4/4 | 84,893 | 1,038,465 | 93.75 |
| brief | 4/4 | 52,335 | 828,569 | 77.94 |

Fresh input was 11.5% higher than RTK.

## Interpretation

The model could choose direct shell commands. The counts in each report distinguish explicit reader use from a policy effect. The issue map ran before the first model turn on every brief task. These are native Django checks. There is no official Docker score or evidence of universal accuracy parity. Two attempts ended with workspace credit errors. They had no final usage counters and are excluded. The measured counts do not determine ChatGPT subscription limits.
