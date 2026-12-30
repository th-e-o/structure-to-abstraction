# Can the peak be predicted? Protocol

Written before any brief on this graph. `out/predictions.csv` holds the predicted curves and is committed with this file.

**Explanation under test**, found after the results of `second_corpus/`: recovery of the reference graph = coverage by the source graph x share of source relations that survive the text. A peak appears when survival falls faster than coverage grows. If this is right, the curve of a new graph can be computed before any text is written.

**New data.** ICEWS 2018, not used so far. Actors linked if they interact in at least 7 different months of about 8: 901 nodes, 1,960 links. Themes and sizes as in `second_corpus/` (four largest communities, 4 to 64 most linked nodes each). Up to 909 source links, against 442 before.

**Two references for the same texts.** `broad`: all 1,960 links. `strong`: the 235 links with at least 8 months and 100 events. From 16 to 64 nodes per theme, coverage grows about 3 times with the first and 1.4 times with the second. Only the reference changes, not the texts.

**Prediction.** Coverage is computed from the graphs. Survival = logistic function of the logarithm of the number of source links, one curve per writer, fitted on the two earlier corpora only. No parameter is fitted on the new data.

| Change of recovery from 16 to 64 nodes per theme | broad | strong | Best size, broad / strong |
|---|---|---|---|
| `deepseek-4-1-flash` | +140 % | +2 % | 64 / 32 |
| `qwen4-35b-moe` | +91 % | -19 % | 64 / 32 |
| `mistral-5-nano` | +20 % | -49 % | 32 / 16 |
| `gemma4-26b-moe` | -59 % | -83 % | 16 / 8 |

**Briefs.** Same prompt, extractor and measure as `second_corpus/`; four writers, 2 repetitions of 20 sizes: 160 briefs.

**The explanation passes if all three hold:**

1. **Direction.** The observed change has the predicted sign in at least 6 of the 7 cases where the prediction exceeds 15 % (all but `deepseek`, strong).
2. **Size of the change.** The mean absolute error on log(recovery at 64 / recovery at 16), over the 8 cases, is smaller than that of two simpler rules: (a) the writer changes as it did on the paper's corpus (+6, 0, -31, -52 %); (b) recovery follows coverage alone.
3. **Best size.** Mean over themes, the observed best size is within one step (a factor of 2) of the predicted one in at least 7 of 8 cases, and closer on average than a fixed optimum at 8 nodes per theme, the paper's 32 nodes for four themes.

**Secondary.** Error of the survival curves, by size; same text, strong against broad: is the change always lower with `strong`; sign-flip tests of the change (8 values per case); is the survival of strong links different from the average, which would break the product.

**What could make it fail.** Survival may depend on the corpus and not only on the number of links; the curves are used beyond the sizes they were fitted on; writers may keep strong links more often than others.
