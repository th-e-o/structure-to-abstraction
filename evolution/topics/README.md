# Can a program choose the topics to follow, and does the brief gain from it?

Run on the night of 2026-12-29 to 30 with free models only. `PROTOCOL.md` holds each design, committed before the calls it describes, and what was settled after a trial.

Reference: the categories that Wikinews editors gave to each article. A change is a category that enters or leaves the news over 8 periods.

## Results

**1. Choosing by counting, no model** (`choose.py`, `out/test_*.csv`). Windows from 2008, opened once, 11 windows of 8 x 14 days, 10 topics chosen.

| Choice | Recall of editors' changes | `mixed` minus it (95 % interval) | p |
|---|---|---|---|
| `mixed`: clear entries and exits, then bursts | .395 | | |
| most frequent names | .170 | +22 points (9 to 38) | 0.014, holds |
| random names | .142 | +25 (11 to 41) | 0.010, holds |
| bursts alone | .261 | +13 | 0.12, not shown |
| every name, no ranking | .504 | | |

Weekly windows repeat both primary results.

**2. Brief with that list** (`brief.py`, `out/brief_*.csv`, second writer in `out/deepseek/`). 18 windows, 134 changes. Share stated; range over two readers.

| Input | `gemma4-26b-moe` | `deepseek-4-1-flash` |
|---|---|---|
| articles only | 7-8 % | 10-14 % |
| + 10 random names | 8-11 % | 4-9 % |
| + 10 names chosen by program | 13-17 % | 20-22 % |
| + 20 names chosen by program | 15-22 % | 17-19 % |
| + 20 topics, names and topics coded by a small model | 22-23 % | 26-29 % |
| + the editors' changes | 52-57 % | 81-82 % |

- 10 chosen names minus no list: **not established** with either writer. The `gemma` briefs were read twice, with the same verdict.
- 20 coded topics minus no list: about the same gain each time, but not past the 0.025 threshold each time. `gemma`, first reading: +11 and +14 points, p = 0.007 and 0.004. Same briefs read again with the topics in another
  order (`out/part6/`): +10 and +14, p = 0.07 and 0.002. `deepseek`: +10 and +10, p = 0.03 and 0.07. Coded topics minus names: not shown.
- After the fact: half of the 134 changes match no proper name that could be followed. When a change is in the list of 10, `gemma` states it in 39 to 48 % of cases, against 7 to 13 % without the list.

**3. Topics coded by a small model** (`tags.py`). Better on the early windows, **not on the later ones**: -5.5 points two-weekly (p = 0.69), +24 weekly (p = 0.13).

**4. Silence** (`silence.py`, `out/silence.csv`, Global Voices). Share of silent topics that come back within 4 periods: 77, 64, 55, 41, 36 % after 1 to 5 silent weeks.

**5. Order of real articles** (`order_articles.py`, `out/order_tests.csv`). First place minus the others: +7.5 and +5.8 points for `gemma` (p < 0.001 and 0.008), holds; none for `deepseek`, which reports 96 % of the articles
and so has no room to show it.

**6. The model names 30 topics, a program dates them** (`named` in `brief.py`, `out/part6/`). 19 and 22 % of the editors' changes stated, against 9 %: +9 points (p = 0.051) and +18 (p = 0.007). **Just misses** the rule of 0.05
with both readers. Not better than the 20 coded topics.

**7. The same on 26 weekly windows, 101 changes** (`out/part7/`, `out/part7_deepseek/`). They cover partly the same months as the two-weekly windows.

| Writer | articles only | `named` | Gap, two readers | Verdict |
|---|---|---|---|---|
| `gemma4-26b-moe` | 1-2 % | 11-18 % | +8 (p = 0.006), +14 (p = 0.002) | holds |
| `deepseek-4-1-flash` | 6-12 % | 17-18 % | +9 (p = 0.07), +4 (p = 0.22) | not established |

With `gemma` the brief also says more often that an unchanged topic changes (13-15 % against 7-9 %). A first `deepseek` run was discarded: its naming answers were cut at 3,000 tokens, so that its lists were empty. The limit is
now 12,000 and the run was done again.

**Why so few?** (`why.py`, `out/part6/why.csv`, descriptive.) Of the 134 changes of part 6, 63 % match no topic of the list, 7 % match one with another direction, 30 % match one with the right direction. The brief states 50 to 52 %
of the last group and 0 to 11 % of the others. With the editors' own list it states 53 to 58 % of all.

One naming answer ran on until the server gave up; naming answers were then cut at 3,000 tokens and the names before the cut were kept (one window).

## Limits

One editor's filing is one judgement among others. The models may have seen Wikinews. The windows from 2008 served in parts 1 and 5. Few windows, so gains under 10 points can be missed. Some answers of
`mistral-5-nano` were incomplete; those pairs are left out.
