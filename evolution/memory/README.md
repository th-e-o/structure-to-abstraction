# Does a note updated period after period keep the changes?

Run on the night of 2026-12-29 to 30 with free models only. `PROTOCOL.md` holds the design and each addition, committed before the calls it describes.

The 77 press reviews and 95 events of `../articles/`, shown one period at a time, forwards and backwards. The brief of about 300 words is written from the memory alone. Share of entries and exits stated, writer
`gemma4-26b-moe` (`out/rates.csv`, `out/tests.csv`):

| Memory | `qwen4-35b-moe` reads | `mistral-5-nano` reads | Lasting topics wrongly said to change |
|---|---|---|---|
| all the articles at once | 52 % | 53 % | 7-10 % |
| `notes`: one note per period | 41 % | 41 % | 5-9 % |
| `running`: one note of 250 words, rewritten | 35 % | 41 % | 5-8 % |
| `ledger`: one table of 250 words, rewritten | 48 % | 44 % | 8-11 % |
| `ledger_counted`: that table, its topics counted by a program | 64 % | 58 % | 5-6 % |
| `running_log`: the note, plus counts for topics named by us | 95 % | 96 % | 1 % |

| Test | Gap in points, two readers | p | Verdict |
|---|---|---|---|
| `running` minus all articles | -18, -12 | < 0.001, 0.005 | holds |
| `running_log` minus `running` | +61, +55 | < 0.001 | holds, but the list is mostly copied |
| `ledger` minus `running` | +14, +3 | 0.001, 0.58 | not established |
| `ledger_counted` minus `ledger` | +15, +15 | < 0.001 | holds |

**Second writer**, `qwen4-35b-moe`, first 40 windows, 53 events, read by `gemma4-26b-moe` and `mistral-5-nano`:

| Memory | Stated | Lasting topics wrongly said to change |
|---|---|---|
| all the articles at once | 57, 56 % | 7, 6 % |
| `notes` | 53, 42 % | 5, 6 % |
| `running` | 26, 25 % | 8, 7 % |
| `ledger` | 63, 61 % | 13, 19 % |
| `ledger_counted` | 74, 70 % | 9, 9 % |
| `running_log` | 94, 94 % | 1, 0 % |

`running` minus all articles -30 and -30, `running_log` minus `running` +69 and +69, `ledger` minus `running` +35 and +36: hold with both readers (p < 0.001). `ledger_counted` minus `ledger` +13 (p = 0.008) and +8 (p = 0.09):
**does not hold** with both. `ledger_counted` minus `running`, not a planned primary test: +30 and +17 for the first writer, +48 and +44 for the second, p < 0.001 each time.

- **Why the table is not enough** (after the fact, by name): it contains 61 to 67 % of the topics that enter or leave, but the first period given for an entering topic is right to within one in 44 % of cases, and the last
  period for a leaving topic in 62 %.
- **Limits.** The 95 events were found by counting names, which favours a count of names. `ledger_counted` needs the archive for the program, not for the model. Some readings of `mistral-5-nano` changed slightly between runs,
  because incomplete answers were asked again.

```bash
python evolution/memory/rolling.py run /folder --writer MODEL --readers MODEL MODEL     # FREE_LLM_URL points to an OpenAI-compatible service
python evolution/memory/rolling.py analyse                                              # tables from the stored briefs, no call
```
