# Adaptive retrieval experiment · 0.4

| Profile | Solved | Fresh input | Cached input | Output | Total | Mean seconds | Shell calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| vanilla | 4/4 | 31,151 | 370,998 | 3,330 | 405,479 | 39.31 | 22 |
| rtk | 4/4 | 31,746 | 343,284 | 3,449 | 378,479 | 39.13 | 20 |
| headroom | 4/4 | 64,523 | 517,362 | 4,461 | 586,346 | 55.64 | 32 |
| pym | 4/4 | 34,780 | 470,577 | 4,267 | 509,624 | 48.27 | 28 |

| Django | Profile | Fresh input | Total | Seconds | Required tests | Solved |
|---|---|---:|---:|---:|---:|---|
| 15572 | vanilla | 6,418 | 80,162 | 32.3 | 11/11 | True |
| 15572 | rtk | 6,988 | 69,341 | 29.8 | 11/11 | True |
| 15572 | pym | 9,380 | 124,349 | 41.8 | 11/11 | True |
| 15572 | headroom | 14,814 | 96,044 | 37.6 | 11/11 | True |
| 15863 | rtk | 7,819 | 73,527 | 29.5 | 10/10 | True |
| 15863 | headroom | 17,124 | 213,305 | 82.1 | 10/10 | True |
| 15863 | vanilla | 8,314 | 106,414 | 36.0 | 10/10 | True |
| 15863 | pym | 8,286 | 120,124 | 48.5 | 10/10 | True |
| 16661 | headroom | 16,100 | 129,788 | 50.8 | 37/37 | True |
| 16661 | pym | 8,623 | 133,129 | 52.8 | 37/37 | True |
| 16661 | rtk | 8,660 | 118,307 | 48.9 | 37/37 | True |
| 16661 | vanilla | 8,603 | 133,830 | 46.8 | 37/37 | True |
| 16100 | pym | 8,491 | 132,022 | 49.9 | 60/60 | True |
| 16100 | vanilla | 7,816 | 85,073 | 42.2 | 60/60 | True |
| 16100 | headroom | 16,485 | 147,209 | 52.1 | 60/60 | True |
| 16100 | rtk | 8,279 | 117,304 | 48.3 | 60/60 | True |

## Fresh input comparison

Positive savings favor Pym Context. The comparison includes failed attempts. Shared solves are the subset both profiles solved. A loss means the baseline solved an issue that Pym missed.

- Against vanilla, -11.65% savings overall. Lower on 1/4 tasks. Across 4 shared solves, Pym used 34,780 versus 31,151 fresh tokens. Lost 0, gained 0.
- Against rtk, -9.56% savings overall. Lower on 1/4 tasks. Across 4 shared solves, Pym used 34,780 versus 31,746 fresh tokens. Lost 0, gained 0.
- Against headroom, +46.10% savings overall. Lower on 4/4 tasks. Across 4 shared solves, Pym used 34,780 versus 64,523 fresh tokens. Lost 0, gained 0.

Explicit Pym retrieval commands appeared in 0 of 4 attempts. This measures a [profile](../profiles/pym.md) including agent decisions, not an isolated CLI effect. [Usage records](pym.json) include patch digests. See [protocol](../docs/benchmark.md).

Issue 16136 was excluded before model generation. Only one of the two expected failures reproduced on the original revision. The preselected arm order was reused for replacement 16100.
