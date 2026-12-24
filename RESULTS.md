# What changed the token count?

Across 18 independent tasks, full outputs used 269,478 tokens and targeted selections used 39,514, a reduction of 85.3%. All 18 selections retained the required evidence. The raw report was byte-identical on three consecutive local runs.

| Python strategy | Output tokens | Reduction | Complete evidence |
|---|---:|---:|---:|
| Full file or RTK default read | 196,978 | 0% | 12/12 |
| Headroom default | 196,933 | <0.1% | 12/12 |
| RTK minimal | 171,095 | 13.1% | 3/12 |
| RTK 100-line preview | 9,712 | 95.1% | 0/12 |
| 20 lines either side of the definition | 4,395 | 97.8% | 0/12 |
| Function only | 3,556 | 98.2% | 1/12 |
| Pym Context with dependencies | 38,811 | 80.3% | 12/12 |
| Hand-selected required definitions, answer known in advance | 23,197 | 88.2% | 12/12 |

A preview can locate the next read. The table scores it as a standalone answer to a request for complete source. Removing comments also costs exact-match points.

| Known failure query | Full | Headroom | Pym Context | Simple filter |
|---|---:|---:|---:|---:|
| Logs | 23,397 | 23,397 | 503 | 117 with grep |
| JSON | 49,103 | 20,346 | 200 | 178 with a field predicate |

All four approaches retained all three failed records in every dataset. The log selector also keeps two neighboring lines on each side. JSON selection discards nonmatching rows. Headroom can preserve substantially more surrounding data. Applying Headroom after selection gave no extra reduction on these fixtures.

## Measurement boundaries

- CPython 3.12.16, tiktoken 0.14.0, o200k_base, RTK 1.4.0 and Headroom 0.46.0 in offline library mode using gpt-4o as tokenizer model. No provider calls. Each file request starts fresh, including repeated modules.
- Twelve named functions from textwrap, statistics, shutil, inspect, difflib and ast. The independent reference uses inspect.getsource for the exact target and, in eleven tasks, one predetermined helper. The selector receives only the target name. This does not check every dependency or establish patch correctness.
- Synthetic logs and flat JSON at 50, 250 and 1,500 entries each, with failures at the beginning, one-third and end. The scorer accepts full rows or Headroom's equivalent typed table. Success requires every designated record.
- The optional instruction snippet costs 109 tokens per inclusion. A second pass over identical selections produced 744 receipt tokens versus 39,514 for retransmission. This excludes passing hashes back to the tool and assumes the earlier text is available. Skipping redundant calls entirely costs less.
- Counts cover tool text only. They omit discovery, prompts, model output, reasoning, retries, cache discounts and account-specific usage rules. The comparison models a reading strategy with known paths and symbols. It does not measure autonomous agent adherence, paid limits, performance on a public coding leaderboard or a before/after change in real chats. The full-file baseline can overstate gains over an agent already reading selectively.
