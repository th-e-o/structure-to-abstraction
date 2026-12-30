# A second news corpus, and one measure for all writers

Design and predictions: `PROTOCOL.md`, fixed before the first brief. 2026-12-30, free models only, 605 texts read by the same extractor and scored the same way, none missing.

## Answer

1. **The share of source relations that survive the text falls with size in the ten cases** (6 writers on the paper's corpus, 4 on the second; p = 0.0005 each). This is the result that generalises.
2. **The end-to-end fall does not.** It is shown for two writers of six on the paper's corpus, and for none of four on the second, where recovery still grows at 64 nodes per theme for three writers.
3. **Whether recovery falls follows from two factors** (added): how fast the larger graph covers the corpus, and how fast the text loses relations. It falls when the loss is faster.

## Main tests

Middle size (16 nodes per theme) against the largest (64). 12 values per case, exact sign-flip, no correction.

| Corpus | Writer | Survival, 16 then 64 | G0 recovered, 16 then 64 | Change of G0 recovery |
|---|---|---|---|---|
| Paper's | `gemma4-26b-moe` | 73, 20 % | 0.093, 0.045 | **-52 %, p = 0.0015** |
| | `gpt-5-mini` (published) | 82, 29 % | 0.120, 0.065 | **-46 %, p = 0.002** |
| | `mistral-5-nano` | 92, 44 % | 0.108, 0.075 | -31 %, p = 0.015 |
| | `gpt-6.1-terra` | 95, 56 % | 0.109, 0.104 | -4 %, p = 0.41 |
| | `qwen4-35b-moe` | 94, 64 % | 0.108, 0.108 | 0 %, p = 1.00 |
| | `deepseek-4-1-flash` | 94, 74 % | 0.113, 0.120 | +6 %, p = 0.17 |
| Political events | `gemma4-26b-moe` | 61, 15 % | 0.037, 0.034 | -8 %, p = 0.58 |
| | `mistral-5-nano` | 77, 44 % | 0.050, 0.082 | **+63 %, p = 0.0015** |
| | `qwen4-35b-moe` | 87, 60 % | 0.056, 0.109 | **+97 %, p = 0.0005** |
| | `deepseek-4-1-flash` | 92, 65 % | 0.058, 0.122 | **+110 %, p = 0.0005** |

The rise from 4 to 16 nodes per theme is present in the ten cases (p <= 0.001).

**Predictions.** Rise and survival: met in the ten cases. Fall on the paper's corpus: right for five writers of six (`mistral-5-nano` misses the threshold of 0.01). Fall on the second corpus: **wrong** for `mistral-5-nano` and `gemma4-26b-moe`.

**Control.** Texts that list every link of the second corpus: 97 to 100 % of the links come back, so the measure is fit.

## Added after the results (`added.py`)

Coverage of G0 by the source graph grows 1.3 times from 16 to 64 nodes per theme on the paper's corpus, 2.8 times on the second. Multiplied by the change in survival, this orders the ten cases exactly as the change in recovery does. Part of this link is by construction, since recovery cannot exceed coverage.

**Same themes at both sizes** (`same_themes.py`, added after the results): in the paper's TNL graphs, one to three themes at 16 nodes per theme start with monetary policy, and with the Strait of Hormuz at every other size, because the builder swaps a theme that would leave the graph disconnected. For these graphs the table above mixes size and subject. From 32 to 64 nodes per theme the themes are the same: the fall is shown for three writers of six (`mistral-5-nano` is added, -26 %, p = 0.0015), and for four with the stricter matching below (`gpt-6.1-terra` too, -21 %, p = 0.001). Survival still falls for all six (p = 0.0005). The four-theme graphs always hold the same themes, and the second corpus is not affected by the swap. There, from 32 to 64, no fall is shown with the loose matching, and one of four with the stricter one (`gemma4-26b-moe`, -40 %, p = 0.004).

**Stricter name matching** (`strict.py`): when a text entity may stand for one source name only, the fall is shown for three writers of six on the paper's corpus (`mistral-5-nano` is added, p = 0.005) and still none of four on the second, where `gemma4-26b-moe` loses 50 % (p = 0.016) and the growth of `mistral-5-nano` no longer passes the threshold (p = 0.013).

## Limits

- On the second corpus the source graph is a part of G0, and the reference holds 1,609 links: coverage has more room to grow than on the paper's corpus. A fall could appear at larger sizes.
- `qwen4-35b-moe` extracts and writes. Edge order is drawn again for each new brief; the older briefs (`gpt-5-mini`, `gpt-6.1-terra`) used a fixed order.
- Sizes are nested and two corpora are not a sample. The second one is coded from news by a program.
- The ICEWS files are not copied here; the briefs name its actors.
