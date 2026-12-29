# Exploratory stress tests

Run on 2026-12-29, no API call. Data: the published TNL graphs in `dashboard/graph_linkage_explorer.html`
(20 cells, 3 briefs each), the published tables, and for tests 1, 5 and 6 the briefs of a current model
(`gpt-6.1-terra`, `reproduction/out_rerun` on branch `claude/project-thread-tp9btw`).
The tests were chosen after looking at the data, so they are leads, not confirmations.

```bash
pip install -r requirements.txt scipy networkx
python exploration/explore.py && python exploration/explore2.py && python exploration/explore3.py
python exploration/explore4.py DIR      # DIR holds scores.csv and graphs.json of the rerun
python exploration/make_figure.py
```

N = nodes in the source graph G1. G0 = corpus graph. G2 = graph re-extracted from the brief.

## Measured

**1. Does the peak need abstraction?** Control: keep a random subset of G1 edges, as many as the brief
preserved, and score it against G0. It peaks at the same size as the observed score for 1, 2, 3 and 4 themes
(32, 16, 24, 32 nodes; correlation 0.90 over 20 cells). With the current model and the paper's prompt, the peaks
match for 3 theme counts out of 4 (correlation 0.92).
*Caveat:* the control takes the number of preserved edges as given; it does not explain why that number falls.
`out/null_bump.csv`, `out/rerun_null_bump.csv`

![Observed score and random control](out/null_bump.png)

**2. Are large briefs just random losses?** No. With 4 themes and 256 nodes, briefs recover 4.9 % of the corpus
against 1.3 % for the control (128 nodes: 8.3 % against 4.5 %). The current model shows the same gap, smaller:
11.3 % against 6.5 % at 256 nodes.
*Caveat:* part of the gap comes from new or reworded labels, not only from a better choice of edges. Same files.

**3. Does the peak size depend on the matching threshold?** Yes. The drop at the largest sizes holds at every
threshold tested, but the peak moves. `out/threshold_peaks.csv`, `out/bootstrap_peak.csv`

| Cosine threshold | 1 theme | 2 themes | 3 themes | 4 themes |
|---|---|---|---|---|
| 0.35 | 8 | 16 | 12 | 16 |
| 0.45 (published) | 32 | 16 | 24 | 32 |
| 0.55 | 32 | 64 | 48 | 32 |
| 0.70 | 32 | 64 | 48 | 64 |

At 0.45, resampling corpus edges and briefs keeps the published peak size in 62 to 87 % of draws. The drop from
the peak to 256 nodes (4 themes) is 4 to 11 points (95 % interval).

**4. How far are scores from chance?** Published end-to-end scores averaged over 20 cells: TNL 7.1 % against 2.2 % at
chance, ACG 4.7 % against 3.2 %, DCG 1.9 % against 1.3 %. The concept-graph arms are close to chance.
`out/chance_all_arms.csv`

**5. Does repeating the prompt recover more?** Little. At 256 nodes, the union of three published briefs holds 14 % of
source edges against 6 % for one; the briefs overlap 6 times more than independent draws would.
Current model: 38 % against 26 %, where independent draws would give 60 %.
*Caveat:* rerun labels are matched by string, which misses some abbreviations. `out/repetition_union.csv`,
`out/rerun_repetition_union.csv`

**6. Does position in the prompt matter?** Not settled by the published data; see the follow-up below. In the published briefs, the first theme keeps 17 % of its
edges at 256 nodes against 1 to 4 % for the others. The current model does not repeat this (36, 37, 32, 18 %).
Order and topic are confounded in both. `out/position_theme.csv`, `out/rerun_position_theme.csv`

**7. How much is lost by the extractor?** Some, on dense prose. At 256 nodes a published brief names both ends of 96
source edges within one sentence; the single pass returns 25 of the source edges, three passes about 40. Of 20 missed
pairs read, about 5 were clearly asserted.
*Caveat:* one reader, a language model, not blind. On plain template sentences the current extractor loses only
2 to 4 %, so this concerns prose and the published extractor. `out/extractor_free.csv`

**8. Are new relations shortcuts through the graph?** Often. With 4 themes and 64 to 256 nodes, 28 to 63 % of the new
relations link nodes two steps apart in G1, about twice the rate of control pairs.
*Caveat:* composition and label-matching errors both produce this. `out/new_relations_distance.csv`

**9. Does abstraction grow with size?** Not in the judge labels. The share of relations judged abstractive falls:
49, 43, 36 % (p = 0.048, permuting whole briefs). The fall comes from the concept graphs; TNL is flat (55, 50, 50 %).
*Completed later:* the fall also comes from a changing sample mix. At equal mix there is no clear trend: `graph_tests/README.md`, test 3.

## Null results

- **Duplicate labels in G1:** they make at most 4 % of edges unrecoverable. Negligible.
- **One brief per theme,** at similar words per theme: no consistent gain. With 64 nodes per theme, 33 % of edges kept in
  a dedicated 600-word brief against 31 % within a 2,000-word brief on four themes. Tested on one theme only.
  `out/split_by_theme.csv`
- **Node degree** does not predict which edges survive. `out/edge_selection.csv`

## Reading

For TNL, two effects account for most of the curve: larger graphs cover more of the corpus, and a summary keeps a
limited number of their edges. A switch to abstraction is not needed to get the peak. Test 2 is the best lead for the
abstraction claim: what large briefs keep is not arbitrary.

## Next

1. Shuffle order in the prompt (done on two models, see below); next, a model from another provider.
2. Report the random control next to every score, for each model and prompt.
3. Ask, for each source edge, whether the brief states it, instead of extracting and matching labels.
4. Have two people label abstraction blind, with two-step control pairs mixed in.
5. Tell each new brief what the previous ones left out, instead of repeating the prompt.
6. Repeat on a second corpus with the analysis fixed in advance.

## Follow-up: order in the prompt (protocol fixed in advance)

Question: does the order of the source graph in the prompt decide what the brief keeps? Protocol committed before the
calls: `PROTOCOL_order.md`. Script: `order_test.py`. 36 briefs, `gpt-6.1-terra`, paper's prompt, 4 themes, $0.94.
Theme order was rotated so that each theme takes each position equally often.

| Within-theme edges kept, by theme position | 1st | 2nd | 3rd | 4th | First minus others (95 % interval) |
|---|---|---|---|---|---|
| 128 nodes | 77 % | 72 % | 70 % | 57 % | +11 points (5 to 17), p = 0.011 |
| 256 nodes | 47 % | 39 % | 34 % | 25 % | +14 points (10 to 18), p < 0.001 |

- **Order matters.** At 256 nodes a theme keeps almost twice as many edges in first position as in last.
- **Topic matters about as much.** Averaged over positions, themes range from 63 to 85 % (128 nodes) and 29 to 44 % (256).
- **Shuffling everything** does not raise the total: 59 % against 63 % in blocks at 128 nodes, 31 % against 32 % at 256.
- **The effect is already in the text.** Pairs named together in one sentence, a measure that uses no extractor, fall from
  45 % in first position to 24 % in last at 256 nodes (73 to 63 % at 128). Checked afterwards, outside the protocol:
  `order_text_check.py`, `out/order_text_check.csv`.
- **Rotating the order helps a little when merging briefs.** Three merged briefs hold 52 % of source edges with different orders
  and 48 % with the same order at 256 nodes (86 against 81 % at 128). Also outside the protocol, no significance test:
  `order_merge_check.py`.

*Caveats:* one model at this stage, one corpus, four theme orders. This revises test 6 above, where the published order gave no clear answer.

### Same test on a smaller model

Same 36 prompts and same extractor (`gpt-6.1-terra`); the briefs are written by `gpt-6-luna`, whose tokens cost ten times less.
Protocol extended before the calls. $0.62. Run: `order_test.py run luna`, then `order_compare.py`.

| Within-theme edges kept, by theme position | 1st | 2nd | 3rd | 4th | First minus others (95 % interval) |
|---|---|---|---|---|---|
| 128 nodes | 69 % | 68 % | 66 % | 64 % | +3 points (-5 to 13), p = 0.39 |
| 256 nodes | 49 % | 36 % | 28 % | 21 % | +20 points (16 to 24), p < 0.001 |

- **The effect repeats at 256 nodes,** where the brief cannot hold the graph, and is not shown at 128.
- **Between models:** at 128 nodes, the last position costs less with the small model (difference 13 points, 6 to 19).
  At 256 nodes, the first position gains slightly more (6 points, 0.3 to 12). Four comparisons, no correction: the second is weak.
- **The small model keeps about as many edges:** 62 against 63 % at 128 nodes, 30 against 32 % at 256, in blocks.
  Its briefs are longer (about 1,180 words against 1,020, for 950 to 1,050 requested), which may help it.
- Outside any extractor, pairs named in one sentence fall from 50 % (first) to 28 % (last) at 256 nodes, and 73 to 71 % at 128.
- Merging three briefs at 256 nodes: 55 % of edges with different orders, 51 % with the same order.

*Caveats:* two models of one provider, one corpus. Total recall counts some cross-theme edges that appear to be artificial
connectors between components; the position measure uses within-theme edges only.
