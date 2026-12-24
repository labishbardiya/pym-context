# Paired live Codex attempts

The revised profile used 22.0% fewer total tokens and took 22.6% less time on average across six evaluation pairs. Fresh input increased 10.0%. Both solved five issues and missed test_value_from_datadict on 16667. Only one candidate command explicitly invoked context-find. This comparison measures the whole prompt strategy. Session receipts were optional and were not enabled automatically.

See the [protocol](../LAYERS.md) for native grading, prior exposure during ranker training and an interrupted development run excluded from totals. The two development pairs used an earlier profile. No official leaderboard score or subscription savings can be inferred.

## Development (v1)

| Task | Vanilla tokens | Candidate tokens | Vanilla s | Candidate s | Required tests passed, vanilla / candidate |
|---|---:|---:|---:|---:|---|
| django__django-14373 | 142,826 | 66,204 | 59.0 | 26.1 | 20 / 20 of 20 |
| django__django-14915 | 266,030 | 67,235 | 125.7 | 29.2 | 24 / 24 of 24 |

| Policy | Solved | Total tokens | Fresh input | Cached input | Output | Shell calls | Mean s | Median s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 2/2 | 408,856 | 17,791 | 388,304 | 2,761 | 22 | 92.38 | 92.38 |
| candidate | 2/2 | 133,439 | 12,082 | 120,181 | 1,176 | 7 | 27.63 | 27.63 |

Weighted resource difference per solve, assuming output weight 4 relative to fresh input. Negative values favor the candidate.

- Cache weight 0 gives -41.8%
- Cache weight 0.1 gives -57.4%
- Cache weight 0.5 gives -65.5%
- Cache weight 1 gives -67.2%

Both profiles solved the same tasks.

## Evaluation (v3)

| Task | Vanilla tokens | Candidate tokens | Vanilla s | Candidate s | Required tests passed, vanilla / candidate |
|---|---:|---:|---:|---:|---|
| django__django-15103 | 110,093 | 84,141 | 43.5 | 37.4 | 19 / 19 of 19 |
| django__django-15731 | 71,177 | 93,934 | 29.9 | 34.9 | 59 / 59 of 59 |
| django__django-16255 | 133,690 | 76,821 | 52.3 | 26.6 | 37 / 37 of 37 |
| django__django-16485 | 121,326 | 91,584 | 37.7 | 28.2 | 10 / 10 of 10 |
| django__django-16667 | 98,073 | 88,522 | 42.3 | 34.4 | 25 / 25 of 26 |
| django__django-17087 | 113,258 | 70,353 | 41.3 | 29.7 | 54 / 54 of 54 |

| Policy | Solved | Total tokens | Fresh input | Cached input | Output | Shell calls | Mean s | Median s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 5/6 | 647,617 | 45,901 | 596,927 | 4,789 | 36 | 41.17 | 41.79 |
| candidate | 5/6 | 505,355 | 50,500 | 450,539 | 4,316 | 31 | 31.86 | 32.07 |

Weighted resource difference per solve, assuming output weight 4 relative to fresh input. Negative values favor the candidate.

- Cache weight 0 gives +4.2%
- Cache weight 0.1 gives -9.6%
- Cache weight 0.5 gives -19.4%
- Cache weight 1 gives -21.7%

Both profiles solved the same tasks.
