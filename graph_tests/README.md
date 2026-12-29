# Abstraction or loss? Tests that challenge the paper's reading

Run on 2026-12-29. Protocols were committed before the measures: `PROTOCOL.md` (no API call) and `PROTOCOL_paid.md`. API cost: $1.84
($0.94 `gpt-6-luna`, $0.90 `gpt-6.1-terra`). What was added after seeing results is marked **added**.

```bash
pip install -r requirements.txt scipy networkx scikit-learn openai
python graph_tests/direction.py && python graph_tests/shape.py && python graph_tests/table1_mix.py     # free
python graph_tests/judge.py analyse && python graph_tests/reader.py analyse                              # free, from saved answers
```

## Answer

With the paper's prompt we find no sign that a synthesis carries the relations it leaves out. A prompt that asks for it does better, so the
capacity exists. The "merged nodes" label of Table 1 reacts to how the ends are named, and its fall with size comes from the sample mix.

## 1. What a reader recovers from a text of fixed length (`reader.py`)

AUC: chance that the reader ranks a true relation above a false one (0.5 is guessing). It uses no label matching, so it does not depend
on the recovery formula. 256 nodes, 10 briefs per row, texts of equal length within each comparison, reader `gpt-6-luna`.

| Prompt, writer, words | Synthesis | Random list | Grouped list | No text | Synthesis minus random list |
|---|---|---|---|---|---|
| **Paper, luna, 300 (main test)** | 0.67 | 0.70 | 0.69 | 0.64 | -0.04, p = 0.066: **not shown** |
| Paper, terra, 300 | 0.65 | 0.69 | 0.67 | 0.64 | -0.04, p = 0.006 |
| Paper, luna, 1,000 | 0.72 | 0.85 | 0.95 | 0.64 | -0.13, p = 0.002 |
| Paper, terra, 1,000 | 0.73 | 0.83 | 0.90 | 0.64 | -0.10, p = 0.004 |
| Asked for inferable statements, luna, 1,000 | 0.80 | 0.87 | 0.95 | 0.64 | -0.07, p = 0.004 |

p = 0.002 is the smallest value 10 briefs can give. All cells: `out/reader_means.csv`, `out/reader_tests.csv` (54 secondary comparisons with lists, no correction).

**Relations the text does not state**, against the same false pairs, 1,000 words and 256 nodes:

| | With the text | Without | Gain |
|---|---|---|---|
| Paper's prompt, reader luna | 0.60 | 0.60 | 0.00, p = 0.96 |
| Asked for inferable statements, reader luna | 0.65 | 0.59 | +0.06, p = 0.027 |
| **Added:** paper's prompt, reader terra | 0.64 | 0.60 | +0.04, p = 0.039 |
| **Added:** asked for inferable statements, reader terra | 0.69 | 0.60 | +0.09, p = 0.006 |

- The stronger reader (`reader_check.py`) was added in case the small one is too weak to infer. It ranks the texts in the same order.
- *Caveat:* questions about single relations favour lists by construction. The test says what a text transmits about the graph, not whether
  it is more useful to read.
- "Not stated" uses exact labels and one-sentence co-mention, so some paraphrased relations remain. This inflates gains, mostly at 64 nodes.

## 2. The judge behind Table 1 (`judge.py`)

Same prompt as the paper, on published TNL relations with controls hidden in each batch. The judge sees two names, never the relation's wording.

| Share judged "abstractive" (merged nodes) | luna | terra |
|---|---|---|
| Relation of the brief, in the brief's wording | 44 % (n = 258) | 48 % (n = 87) |
| The same relation, written with the source names | 0 % | 0 % |
| Random pair at the same distance, source names | 0 % | 0 % |
| **Added, second sample:** relation of the brief, brief's wording | 40 % (n = 384) | 29 % (n = 129) |
| **Added, second sample:** two entities the brief does not link, brief's wording | 21 % | 22 % |

- The judge is sound on easy cases: true edges are "direct" (100 %), foreign entities "unsupported" (98 to 100 %).
- "Abstractive" never appears once ends carry source names. It follows composite names ("drones and suspected drone attacks"). Random pairs of such names
  get it half as often as real relations with luna (gap 19 points, 9 to 29), and about as often with terra (gap 6, -7 to 19).
- So the label detects grouped *entities*. It does not show that a *relation* sums up several source relations.
- *Caveat:* the paper's judge was another model; its labels are used in the next test.

## 3. Table 1 mixes two kinds of relations (`table1_mix.py`, **added**)

In the published sample, 23 % of relations have both ends matched to a source node in small graphs, and 78 % in large ones. Unmatched ones are called abstractive far more often.

| Published share "abstractive" | Small | Medium | Large | Large minus small (95 %) |
|---|---|---|---|---|
| As published | 49 % | 43 % | 36 % | -13 (-25 to -1) |
| Both ends matched | 19 % | 28 % | 30 % | +12 (-5 to 26) |
| At least one end not matched | 58 % | 72 % | 58 % | 0 (-23 to 21) |
| Same mix at every size | 36 % | 48 % | 43 % | +6 (-8 to 19) |

The published fall is a composition effect. At equal mix there is no clear trend, up or down.

## 4. Shape of the graph (`shape.py`)

Kept relations against a random loss of the same size, 256 nodes, 18 briefs per model. **Verdict of the protocol: not shown.** Three of four
measures had to beat chance; one does.

| | terra: brief / random | luna: brief / random |
|---|---|---|
| 10 main hubs still in the top 10 | 67 / 70 % (p = 0.024) | 62 / 69 % (p < 0.001) |
| Importance of nodes (rank correlation) | 0.57 / 0.58 (p = 0.54) | 0.55 / 0.57 (p = 0.054) |
| Links between groups (correlation) | 0.91 / 0.98 (p < 0.001) | 0.92 / 0.98 (p < 0.001) |
| Groups found again (adjusted Rand) | 0.16 / 0.12 (p < 0.001) | 0.14 / 0.11 (p < 0.001) |

Same reading without the inferred artificial connectors, and at 128 nodes, where hubs do clearly worse than chance.

## 5. Direction of the arrows (`direction.py`)

The paper compares unordered pairs, so its scores cannot see this. Share of the relations found in a brief:

| | 128 nodes | 256 nodes |
|---|---|---|
| Direction not stated, terra | 12 % (5 to 23) | **66 % (49 to 83)** |
| Direction not stated, luna | 24 % (16 to 31) | **50 % (38 to 62)** |
| Reversed, among stated directions | 1 to 2 % | 1 % (template sentences: 0 %) |

- Both predictions hold: more than a quarter unstated at 256 nodes, and more reversals than the extractor alone. The second is tiny.
- It is the writer's wording. Several briefs drop "influences" and write "linked to" throughout. Reading the 27 reversed cases, the text itself states the
  opposite arrow in at least 24. The protocol planned to read 40; there were only 27 in the order test.
- *Caveat:* original directions are not public. The arrow in the prompt is arbitrary, so this measures obedience to the graph, not truth.

## Open directions, ranked

1. **Write syntheses from which omissions can be inferred.** Test 1 shows room between the two prompts. The reader score can be the target.
2. **Keep direction and sign.** A causal graph without arrows loses its use. Language models already accept
   [36 % of reversed non-edges as direct causes](https://arxiv.org/pdf/2608.23660), and [work on market graphs](https://arxiv.org/html/2611.23533v1) checks polarity only through forecasts.
3. **Find when a graph helps to answer.** A [2026 benchmark](https://proceedings.iclr.cc/paper_files/paper/2026/file/6c9e01d6cefbbf4cdd265032550e767f-Paper-Conference.pdf) sees no gain on simple facts, and
   53 against 43 % on complex reasoning. Order of triples [does not matter for answering](https://arxiv.org/html/2609.10237v1) with 50 of them, but does for summaries (`exploration/`): why?
4. **Second corpus and human labels** for abstraction, with the controls of test 2. Slowest, and needed before any general claim.

Papers above were read through assisted extraction, not in full.

## Limits

One corpus, one graph per size, two models of one provider, which write, extract, read and judge. Nested graphs. Readers know the news topics, hence the no-text baseline.
