# Does the rise and fall come from the graph or from the names?

The paper's round trip (graph, brief, graph) repeated on its 20 TNL source graphs with real names, the same names dealt at random, and invented names. 600 briefs, two free writers (`qwen4-35b-moe`, `mistral-5-nano`), extractor `qwen4-35b-moe`, 2026-12-30. Design and predictions: `PROTOCOL.md`, committed before the first brief. No brief is missing.

## Answer

1. **The rise does not need the names.** Up to 16 nodes per theme the three arms give the same recovery. It follows what the source graph covers.
2. **The fall does not need them either, but it depends on the writer.** `mistral-5-nano` falls in the three arms. `qwen4-35b-moe` shows no fall with real names, against our prediction.
3. **Real names are not what keeps large graphs readable.** Shuffled names lower recovery at 64 nodes per theme, invented names do not: names that contradict the graph hurt, unknown names do not.

## Main tests (share of G0 relations recovered; 20 values: 4 theme counts x 5 repetitions)

Rise = published peak size minus 4 nodes per theme. Fall = published peak size minus 64 nodes per theme.

| Writer | Names | Rise | Fall | Fall, share of the peak |
|---|---|---|---|---|
| `mistral-5-nano` | real | +0.049, p < 0.001 | 0.042, p < 0.001 | 37 % |
| | shuffled | +0.051, p < 0.001 | 0.067, p < 0.001 | 58 % |
| | invented | +0.051, p < 0.001 | 0.020, p = 0.002 | 17 % |
| `qwen4-35b-moe` | real | +0.050, p < 0.001 | 0.002, p = 0.69 | 2 % |
| | shuffled | +0.050, p < 0.001 | 0.023, p = 0.005 | 20 % |
| | invented | +0.048, p < 0.001 | 0.010, p = 0.10 | 9 % |

At 64 nodes per theme, real minus shuffled: +0.025 (p = 0.007) and +0.021 (p = 0.020, above the threshold of 0.01). Real minus invented: -0.027 (p < 0.001) for `mistral-5-nano`, +0.009 (p = 0.17) for `qwen4-35b-moe`.

The share of **source** relations recovered falls with size in every arm and for both writers (by 30 to 61 % of its value).

**Leak.** The briefs written from shuffled names do not assert real relations that were not given more often than chance (+0.001, p = 0.46 and 0.48). Test 21 of `graph_tests/` found that such names are brought together in one sentence more often than chance. Both can hold: naming together is not asserting.

## Added after the results (`added.py`, `direct.py`)

- **Same drop with earlier models:** published briefs (`gpt-5-mini`) lose 54 % of the peak with the paper's own measure, `gpt-6.1-terra` 21 % (p = 0.009). Among these four models, the fall is weakest where the most relations are kept.
- With exact names only, `qwen4-35b-moe` on real names falls by 18 %, p = 0.06: still not shown. The direct match of G0 to G2 is not usable with the free embeddings: the sign of the fall changes between thresholds of 0.70 and 0.80. The main measure avoids that step.
- **Artificial connectors** (`connectors.py`, published briefs, 2 to 4 themes): leaving them out moves no peak; recovery of source relations changes by at most 0.05.

## Limits

One corpus and nested graphs, so the 20 values are not independent graphs. `qwen4-35b-moe` also extracts, which may favour its own briefs. A fall that is not shown is not shown to be absent: a larger graph could bring it. Several tests, no correction.
