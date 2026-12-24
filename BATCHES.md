# Retrieval experiments on SWE-bench Verified

**Scope.** These are offline source searches on pinned revisions. Codex reported insufficient workspace credits before the first new live attempt. There are no additional model-generated patches, end-to-end token counts, solve rates or account savings here. The previous [two-task live pilot](VERIFIED.md) remains separate.

## Decision

On 68 cases the original retrieval covered all reference locations in 19, wide in 20 and full in 41. Even full missed some locations on 27 tasks. The main bottleneck was often selecting the right files. The aggressive balanced mode lost seven previously complete tasks. Use a scoped search first and verify coverage before editing. Do not install aggressive pruning globally.

On the final 12 cases, owner used 62.3% fewer tokens than full but lost three complete cases in aggregate. Adding its extra excerpts to the whole files cost a further 15,517 tokens and recovered no additional locations. Repeating the comparison reproduced selected paths, location counts and token counts for the six earlier modes. Timing is reported from the repeat.

## Measurement

For each issue, search the production Python root using the problem statement. The reference patch is read only for scoring. Each distinct removed line or insertion position in the original Python source counts as one location. Consecutive additions at one position count once. A task has complete coverage only when every scored location appears in the selected ranges. Alternative valid fixes can touch other lines. Passing this check cannot establish whether enough context was provided to solve the issue.

The baseline ranks by rare issue terms, title and filename matches, takes three candidate files and up to three windows per file, then expands intersecting functions. Algorithms use the current tree and require no database. Returned token counts include relative paths and line headers, measured with o200k_base. The CLI may show a different root prefix. Disk guard checks for 5.5 billion free bytes before each archive. Each checkout lives in its own temporary directory and is removed before recording the row. No target code executes in the retrieval benchmark.

- **Full** reads the original three ranked files in full. This is a lexical baseline, not a reproduction of CQ2-CARE.
- **Original** uses the expanded windows above.
- **Balanced** keeps one primary window per file and up to five exact declarations. This can lose important evidence.
- **Wide** retains every original window and adds matching declarations, including from other files.
- **Adaptive** starts with wide, then reads the top file in full if it is at most 16,000 characters and fills in files with at least 60% line coverage.
- **Owner** adds a second ranking by path, identifiers, diagnostic text and quoted phrases. It keeps adaptive ranges and can add the highest-scoring file in full up to 60,000 characters. The limit applies to the shortcut. An explicit full read is always available.

The first 36 cases contain eight Django tasks, Flask, eight Requests tasks and 19 pytest tasks. The first two Django cases helped tune the baseline. The next 20 are ten Pylint and ten Sphinx tasks. After this split, the owner variant was frozen and run on the following 12 Sphinx cases in dataset order. An initial dispatch error in the last experiment was caught by a unit test. Only the corrected rerun is included. The final cohort tests transfer to new issues within one repository. These are convenience samples. No comparison to a published system uses a shared live model or equal token budget.

¹ Previously complete tasks that became incomplete relative to original. A zero means no such losses observed on that set, not equal coding accuracy.

² Median retrieval wall time from local files, excluding tokenization, downloads and evaluation. Full shares the lexical ranking timer with original. Sequential methods can benefit from OS caches.

- **Complete** takes the union of the three full files and the owner excerpts. This variant was added after examining the last split. Its result is exploratory on those same cases. It can consume more tokens than three full files. It never suppresses a line from those files.

The first cohort compares original, balanced, wide and full. The second adds adaptive. The third adds owner and the later complete experiment. Timings are single observations without a cold-cache correction. Full and complete are separate modes. None of these methods calls a model, and there is no direct equivalence to a live agent trajectory.
## Development

| Mode | Tokens | vs original | All locations | Locations found | Lost tasks¹ | Median ms² |
|---|---:|---:|---:|---:|---:|---:|
| full | 848,900 | +405.7% | 25/36 | 99/264 | 0 | 33.2 |
| original | 167,862 | +0.0% | 15/36 | 72/264 | 0 | 33.2 |
| balanced | 82,843 | -50.6% | 11/36 | 47/264 | 5 | 61.0 |
| wide | 184,897 | +10.1% | 16/36 | 80/264 | 0 | 60.1 |

## Validation

| Mode | Tokens | vs original | All locations | Locations found | Lost tasks¹ | Median ms² |
|---|---:|---:|---:|---:|---:|---:|
| full | 607,099 | +370.7% | 7/20 | 43/137 | 0 | 45.3 |
| original | 128,978 | +0.0% | 3/20 | 17/137 | 0 | 45.3 |
| balanced | 67,577 | -47.6% | 2/20 | 15/137 | 1 | 102.1 |
| wide | 135,604 | +5.1% | 3/20 | 20/137 | 0 | 103.9 |
| adaptive | 144,012 | +11.7% | 3/20 | 24/137 | 0 | 104.1 |

## Fresh

| Mode | Tokens | vs original | All locations | Locations found | Lost tasks¹ | Median ms² |
|---|---:|---:|---:|---:|---:|---:|
| full | 360,197 | +401.6% | 9/12 | 123/137 | 0 | 49.4 |
| original | 71,816 | +0.0% | 1/12 | 53/137 | 0 | 49.4 |
| balanced | 38,432 | -46.5% | 0/12 | 25/137 | 1 | 102.2 |
| wide | 83,976 | +16.9% | 1/12 | 53/137 | 0 | 104.8 |
| adaptive | 90,244 | +25.7% | 4/12 | 59/137 | 0 | 105.5 |
| owner | 135,649 | +88.9% | 6/12 | 94/137 | 0 | 149.1 |
| complete | 375,714 | +423.2% | 9/12 | 123/137 | 0 | 183.9 |

## Reproduce the static experiments

Export the [Verified test split](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified) as an ordered JSON array. Use Python 3.12, curl and tiktoken 0.14.0. From this folder run the following commands. The current runner includes later variants even on earlier groups. Each case fetches a pinned source archive, with no agent or reference solution execution.

```sh
python compare.py tasks.json 14373 14915 15103 15731 16255 16485 16667 17087 > development.jsonl
python compare.py tasks.json holdout > validation.jsonl
python compare.py tasks.json fresh > fresh.jsonl
python report.py
```

The report command validates the bundled cohorts in results/. Generated files in the current directory remain separate. Raw records include base commits, selected filenames and disk measurements.

## Native test controls

All eight Django baselines reproduced the designated failures with the dataset test patches and passed the required tests with the supplied reference fixes. These are harness checks only. Django 15103 required Python 3.9.6 and sqlparse 0.5.3 because HTML parsing tests failed on the newer local interpreters. Other cases used Python 3.11.18 and sqlparse 0.6.1. See [controls](results/controls.json). No reference patch was given to a model.
