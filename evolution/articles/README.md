# Real, dated articles: does a summary miss the endings?

Run on 2026-12-29, $1.70 of model calls. `PROTOCOL.md` was committed before any call; the full second reading was added after the first results, with its rule fixed
before it ran.

77 press reviews from Wikinews and Global Voices (CC BY). 117 topics that enter or leave the news, found by counting, from 95 events. Each review is shown in
order and reversed, so each topic is its own control.

## Results

Share of changes stated in a brief of about 300 words by `gpt-6-luna`:

| Reader | Input | Enters | Leaves | Gap, by event (95 % interval) |
|---|---|---|---|---|
| `gpt-6-luna` (planned) | press review | 72 % | 38 % | -33 points (-44 to -22), p < 0.001 |
| `gpt-6.1-terra` (full second reading) | press review | 35 % | 32 % | -4 points (-15 to +9), p = 0.59 |
| `gpt-6-luna` | with counted presence | 89 % | 87 % | -3 points (-11 to +6) |
| `gpt-6.1-terra` | with counted presence | 85 % | 86 % | 0 points (-9 to +9) |

- **B1, endings are lost more than beginnings: not established.** The verdict depends on the reader. "In period 6, X becomes the central story" is an entry
  for the small reader, not for the larger one. The strong gap on invented graphs (35 % against 2 %) is not found here with both readers.
- **B2, a list of counted presence helps endings: established** with both readers (+47 and +54 points, p < 0.001) and with `gpt-5.4-nano` as writer (+54). The list names
  the followed topics, so this measures what a reliable list brings, not whether a program would pick the right topics.
- **B3, the model finds endings when asked for all: passes** (+45 points, small reader only). But it then also says that 54 % of the lasting topics enter or leave,
  against 10 % in the short brief and 4 % with the counted list. So it over-reports.
- `gpt-5.4-nano`, small reader only: enters 54 %, leaves 18 %; with the list 79 % and 69 %. Same caution as B1.
- Reader checks: 100 % on fixed sentences. The two readers agree on 89 % of topics, but mostly disagree on implied entries. Fixed sentences were too easy to
  reveal it.
- In the true order alone, the larger reader finds 44 % of entries and 43 % of endings.

`out/tests.csv`, `out/rates.csv`, `out/rates_larger_reader.csv`, `out/said*.csv`. Articles used, with their credit line: `out/credits.csv`.

## Run it

```bash
pip install -r requirements.txt
# download csv/by/by-2006.csv.gz ... by-2026.csv.gz of the pinned CommonsWire revision into /folder
python evolution/articles/find_topics.py /folder && python evolution/articles/build.py /folder     # counting, no call
python evolution/articles/run_articles.py mock /folder                                             # whole chain, no call
python evolution/articles/run_articles.py analyse                                                  # tables from the stored briefs, no call
```
