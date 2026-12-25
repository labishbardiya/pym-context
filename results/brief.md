# Adaptive retrieval experiment · 0.4.1

| Profile | Solved | Fresh input | Cached input | Output | Total | Mean seconds | Shell calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| vanilla | 4/4 | 45,717 | 694,018 | 7,489 | 747,224 | 75.17 | 39 |
| rtk | 4/4 | 46,934 | 617,794 | 6,924 | 671,652 | 65.94 | 33 |
| headroom | 4/4 | 84,893 | 944,184 | 9,388 | 1,038,465 | 93.75 | 60 |
| brief | 4/4 | 52,335 | 768,059 | 8,175 | 828,569 | 77.94 | 39 |

| Django | Profile | Fresh input | Total | Seconds | Required tests | Solved |
|---|---|---:|---:|---:|---:|---|
| 16560 | vanilla | 16,454 | 338,597 | 130.9 | 74/74 | True |
| 16560 | rtk | 17,209 | 340,841 | 135.0 | 74/74 | True |
| 16560 | brief | 22,311 | 407,187 | 135.1 | 74/74 | True |
| 16560 | headroom | 31,164 | 452,283 | 143.9 | 74/74 | True |
| 15814 | rtk | 10,884 | 98,073 | 34.2 | 30/30 | True |
| 15814 | headroom | 18,191 | 226,099 | 68.4 | 30/30 | True |
| 15814 | vanilla | 11,122 | 148,583 | 57.1 | 30/30 | True |
| 15814 | brief | 10,220 | 113,960 | 38.8 | 30/30 | True |
| 16631 | headroom | 18,885 | 156,178 | 75.1 | 13/13 | True |
| 16631 | brief | 11,213 | 173,074 | 84.1 | 13/13 | True |
| 16631 | rtk | 11,660 | 148,222 | 65.8 | 13/13 | True |
| 16631 | vanilla | 11,158 | 176,545 | 78.7 | 13/13 | True |
| 15851 | brief | 8,591 | 134,348 | 53.7 | 9/9 | True |
| 15851 | vanilla | 6,983 | 83,499 | 34.0 | 9/9 | True |
| 15851 | headroom | 16,653 | 203,905 | 87.6 | 9/9 | True |
| 15851 | rtk | 7,181 | 84,516 | 28.8 | 9/9 | True |

## Fresh input comparison

Positive savings favor Pym Context. The comparison includes failed attempts. Shared solves are the subset both profiles solved. A loss means the baseline solved an issue that Pym missed.

- Against vanilla, -14.48% savings overall. Lower on 1/4 tasks. Across 4 shared solves, Pym used 52,335 versus 45,717 fresh tokens. Lost 0, gained 0.
- Against rtk, -11.51% savings overall. Lower on 2/4 tasks. Across 4 shared solves, Pym used 52,335 versus 46,934 fresh tokens. Lost 0, gained 0.
- Against headroom, +38.35% savings overall. Lower on 4/4 tasks. Across 4 shared solves, Pym used 52,335 versus 84,893 fresh tokens. Lost 0, gained 0.

Explicit Pym retrieval commands appeared in 0 of 4 attempts. This measures a [profile](../profiles/brief.md) including agent decisions, not an isolated CLI effect. [Usage records](brief.json) include patch digests. See [protocol](../docs/benchmark.md).

A first attempt with issue mapping on 16560 ended with a credit error before usage counters were available. The vanilla and RTK attempts preceded the interruption. Completed trials after resumption may have different provider cache and timing conditions.

The harness ran the issue map before every brief attempt. It returned locations on 3 of 4 issues. These preflight calls are separate from model-initiated commands. Total scanning time was 2.02 seconds.
