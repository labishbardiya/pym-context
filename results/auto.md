# Adaptive retrieval experiment · 0.3

| Profile | Solved | Fresh input | Cached input | Output | Total | Mean seconds | Shell calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| vanilla | 4/4 | 31,934 | 427,021 | 4,038 | 462,993 | 46.72 | 28 |
| rtk | 4/4 | 32,364 | 367,442 | 4,041 | 403,847 | 42.86 | 24 |
| headroom | 4/4 | 47,912 | 627,252 | 5,024 | 680,188 | 58.44 | 53 |
| auto | 4/4 | 32,031 | 432,429 | 4,119 | 468,579 | 47.35 | 29 |

| Django | Profile | Fresh input | Total | Seconds | Required tests | Solved |
|---|---|---:|---:|---:|---:|---|
| 16901 | vanilla | 9,330 | 135,409 | 59.2 | 7/7 | True |
| 16901 | rtk | 8,956 | 105,247 | 49.8 | 7/7 | True |
| 16901 | auto | 8,338 | 112,832 | 49.5 | 7/7 | True |
| 16901 | headroom | 17,098 | 191,099 | 72.7 | 7/7 | True |
| 17029 | rtk | 8,145 | 115,705 | 43.9 | 44/44 | True |
| 17029 | headroom | 14,677 | 79,937 | 35.1 | 44/44 | True |
| 17029 | vanilla | 6,153 | 79,054 | 29.4 | 44/44 | True |
| 17029 | auto | 7,103 | 82,004 | 32.2 | 44/44 | True |
| 16662 | headroom | 6,981 | 109,754 | 41.2 | 52/52 | True |
| 16662 | auto | 7,487 | 124,250 | 48.5 | 52/52 | True |
| 16662 | rtk | 7,424 | 97,040 | 40.6 | 52/52 | True |
| 16662 | vanilla | 7,879 | 129,527 | 52.3 | 52/52 | True |
| 16527 | auto | 9,103 | 149,493 | 59.2 | 7/7 | True |
| 16527 | vanilla | 8,572 | 119,003 | 46.0 | 7/7 | True |
| 16527 | headroom | 9,156 | 299,398 | 84.8 | 7/7 | True |
| 16527 | rtk | 7,839 | 85,855 | 37.1 | 7/7 | True |

## Fresh input comparison

Positive savings favor Pym Context. The comparison includes failed attempts. Shared solves are the subset both profiles solved. A loss means the baseline solved an issue that Pym missed.

- Against vanilla, -0.30% savings overall. Lower on 2/4 tasks. Across 4 shared solves, Pym used 32,031 versus 31,934 fresh tokens. Lost 0, gained 0.
- Against rtk, +1.03% savings overall. Lower on 2/4 tasks. Across 4 shared solves, Pym used 32,031 versus 32,364 fresh tokens. Lost 0, gained 0.
- Against headroom, +33.15% savings overall. Lower on 3/4 tasks. Across 4 shared solves, Pym used 32,031 versus 47,912 fresh tokens. Lost 0, gained 0.

Explicit Pym retrieval commands appeared in 0 of 4 attempts. This measures a [profile](../profiles/auto.md) including agent decisions, not an isolated CLI effect. [Usage records](auto.json) include patch digests. See [protocol](../docs/benchmark.md).

A Headroom attempt on 16901 ended with a workspace credit error. Its usage is unknown. Only the completed retry is included.
