# Can the peak be computed before any text is written?

Explanation under test: recovery = coverage by the source graph x share of source relations that survive the text. `PROTOCOL.md` and `out/predictions.csv` were committed before the first brief, `analyse.py` before the results. ICEWS 2018, 160 briefs, four free writers, 2026-12-30. No brief is missing.

## Verdict: two criteria of three. The explanation gives the direction and the best size, not the amount.

| Criterion fixed in advance | Result | |
|---|---|---|
| Sign of the change from 16 to 64 nodes per theme, at least 6 of 7 | 6 of 7 | met |
| Smaller error on the size of the change than both simpler rules | 0.49, against 0.46 if the writer repeats its past change and 0.78 for coverage alone | **not met** |
| Best size within a factor of 2 in at least 7 of 8 cases, closer than a fixed optimum | 7 of 8; 0.5 step off on average against 2.25 | met |

| Writer | All 1,960 links: predicted, observed | 235 strong links: predicted, observed |
|---|---|---|
| `deepseek-4-1-flash` | +140, +62 % (p = 0.008) | +2, -19 % (p = 0.047) |
| `qwen4-35b-moe` | +91, +68 % (p = 0.008) | -19, -30 % (p = 0.008) |
| `mistral-5-nano` | +20, +31 % (p = 0.055) | -49, -32 % (p = 0.016) |
| `gemma4-26b-moe` | -59, **+30 %** (p = 0.055) | -83, -24 % (p = 0.023) |

**Same texts, two references.** With all links, recovery is highest at the largest size for the four writers. With the strong links only, it peaks at 16 or 32 nodes per theme for the four writers. The change is lower with the strong reference in 8 pairs of 8 for each writer (p = 0.008). The peak can therefore appear or vanish without any change in the texts.

Most of the error on the amount comes from `gemma4-26b-moe`. Survival curves are off by 0.08 on average: too high for `deepseek-4-1-flash`, too low for `gemma4-26b-moe`.

## Added after the results (`added.py`, `../second_corpus/strict.py`)

- **Loose name matching inflates recovery for large graphs.** At 64 nodes per theme, 19 to 48 % of matched source names point to a text entity already taken by another name. If an entity may stand for one name only, `gemma4-26b-moe` falls by 36 % with all links, as predicted in sign. The error is then 0.44, but the rule "same change as before" does better (0.29), so criterion 2 would still not be met.
- The results of `second_corpus/` hold with this stricter matching. Paper's corpus: fall shown for three writers of six instead of two (`mistral-5-nano` is added). Political events of 2014: still none of four at the threshold of 0.01, but `gemma4-26b-moe` now loses 50 % (p = 0.016) and the growth of `mistral-5-nano` no longer passes (p = 0.013).

## Limits

Part of the prediction holds by construction: recovery cannot exceed coverage, and coverage is known. What is tested is that survival carries over from one corpus to another. Two repetitions, nested sizes, no correction. The 2018 graph comes from the same event-coding program as the 2014 one.
