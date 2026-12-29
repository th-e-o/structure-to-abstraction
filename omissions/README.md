# Which relations do the briefs omit, and does it matter?

Run on 2026-12-29, no API call. Tests and criteria were committed before the analysis: `PROTOCOL.md`.
Data: the 36 briefs of the prompt-order test (`gpt-6.1-terra`, paper's prompt, TNL, 4 themes), where position is
randomised, and the published briefs (`gpt-5-mini`, 3 per size). Effects are in points of keep rate, at equal position and theme,
with standard errors clustered on the entities.

```bash
pip install -r requirements.txt scipy networkx
python omissions/omissions.py      # protocol
python omissions/aliases.py && python omissions/checks.py && python omissions/controls.py     # added afterwards
```

## Answer

Briefs do not drop relations at random. They leave the same ones out each time, and they tend to favour relations that the
corpus repeats (clear on the first model, weaker on the second). Being central in the graph, by itself, is not shown to protect a relation.

| Tests fixed in advance (256 nodes) | Kept if yes | Kept if no | Effect, equal position | Verdict |
|---|---|---|---|---|
| Corroborated: also in the corpus graph G0 | 40 % | 29 % | +10 points, p = 0.002 | **Holds** (text measure +11; 128 nodes +8) |
| Artificial connector (see below) | 7 % | 34 % | -29 points, p < 0.001 | **Holds** (text measure -30; 128 nodes -38) |
| Central: log2 of the degree of both ends | | | +7 per doubling, p = 0.012 | Not shown (threshold 0.01; sign reversed at 128) |
| Cross-theme, connectors aside | 27 % | 35 % | -14 points, p = 0.10 | Not shown (41 relations only) |
| Redundant: ends share a neighbour | 35 % | 34 % | -5 points, p = 0.20 | Not shown |

- **"Corroborated" is a proxy for consensual.** The public files hold no edge strength and no source. G0 keeps pairs seen at least
  twice, in two sources, or between two anchor entities that co-occur. It measures agreement of repeated extractions on the
  same headlines, not agreement between people. The effect remains when both labels exist in G0 and at equal degree.
- **Published briefs:** corroborated relations are named more often in the text (+7 points at 256 nodes, p = 0.04; +15 at
  128, p = 0.01). The extraction measure does not show it at 256 (+2, p = 0.23), where only 7 % of relations are found.
- **Central relations:** the text measure seems to favour well-connected entities, but it also names them together when no link
  exists. Net of unlinked pairs of the same degree, the advantage of well-connected ends shrinks at 256 nodes (41 against 27 points)
  and reverses at 128 (41 against 66). `out/unlinked_pairs.csv`

## Artificial connectors in the source graphs

`_stitch` in `experiments/build_scope_granularity.py` ties stray components to the most connected node of another theme, without
support in the corpus. The explorer dropped the flag, so they are inferred: 17 of 235 relations at 128 nodes, 42 of 399 at 256, most
of them to the Federal Reserve ("afghan boxer", "airbus"). None is in G0, against about half of the others.
Briefs mostly skip them, and some remark that these links have no stated mechanism. Scores that count them as relations to
preserve penalise a brief for a sensible omission.

## Does it matter?

| Criterion | 128 nodes | 256 nodes |
|---|---|---|
| **Trust:** corroborated relations absent from a brief | 33 % | 60 % |
| **Repeatability:** relations absent from all 18 briefs (expected if only brief, position and theme mattered) | 1 % (0) | 21 % (0.1) |
| **Structure:** entities still attached to a kept relation (random loss of the same size) | 85 % (90) | 50 % (59) |
| **Structure:** lost pairs still joined through kept relations (random loss) | 46 % (73) | 21 % (28) |
| **Silence:** lost relations whose two ends are both named | 66 % | 39 % |

- The loss favours better supported relations, but it is still large for them.
- It is systematic: new wording, order or shuffles do not bring the same missing relations back. It also removes whole entities and
  breaks paths more than a random loss would, in all 18 briefs of each size.
- It is mostly silent. A word search found no brief that says it leaves relations out; a few speak of "other" or
  "many additional" links without naming all of them.

## Part of the loss is a labelling artefact

Source graphs hold near-synonyms ("yen" and "japanese yen"). Matching then counts "the Bank of Japan and the yen" as lost although
the text states it. `aliases.py` merges them with a hand-written list, added after the first results. At 256 nodes:

| | Protocol | Synonyms merged | Merged, or both named in one sentence |
|---|---|---|---|
| Relations kept per brief | 34 % | 37 % | 50 % |
| Corroborated against others | 40 / 29 % | 46 / 29 % | 59 / 42 % |
| Absent from all 18 briefs | 21 % | 19 % | 12 % |

The last column is an upper bound: two entities can share a sentence without being linked. The two verdicts that hold do so
in all three columns. With merging, cross-theme relations are kept less (22 against 39 %, p < 0.001), but the text measure
does not confirm it (p = 0.07). This is a lead.

## Second model: two of three predictions confirmed

Same 36 prompts, briefs written by `gpt-6-luna`, same extractor. Predictions were committed before the briefs were available
(`PROTOCOL.md`). At 256 nodes:

| Prediction | `gpt-6.1-terra` | `gpt-6-luna` | Verdict |
|---|---|---|---|
| Corroborated relations are kept more | +10 points, p = 0.002 | +6.5 points, p = 0.027 (37 against 28 %) | **Not confirmed** at the 0.01 threshold; same direction |
| Artificial connectors are kept less | -29 points | -21 points, p < 0.001 (13 against 32 %) | **Confirmed** |
| Keep rates vary more than position and theme explain | 21 % never kept | 10 % never kept (0.1 % expected) | **Confirmed** |

- For corroborated relations, the text measure (+11 points, p < 0.001) and merged synonyms (+11, p < 0.001) agree with the first
  model. The effect is likely but smaller than the first run suggested.
- Both models lose largely the same relations: keep rates correlate at 0.79 at both sizes, and 7 % of relations are absent
  from all 36 briefs. Shared prompts, extractor and label matching account for part of this.
- Not predicted: real cross-theme relations pass the decision rule on this model (-15 points, p = 0.002; same sign at 128 nodes and in
  the text). The first model points the same way without passing. Central relations gain at 256 (+9 per doubling, p < 0.001) but not at 128.
- Its briefs are about 15 % longer, so levels are not directly comparable.

To rerun: `omissions.py`, `aliases.py` and `controls.py` with the argument `order_luna_`. They need `order_luna_edges.csv` and
`order_luna_briefs.json` in `exploration/out/`, copied unchanged from the second run of the order test.

## Limits

One corpus, one graph type, two models of one family, one extractor, one source graph per size (nested). Kept means asserted, not asserted correctly.
Nothing here says whether a reader would decide differently: that needs questions with known answers.
