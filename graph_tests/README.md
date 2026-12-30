# Abstraction or loss? Tests that challenge the paper's reading

Run on 2026-12-29. Protocols were committed before the measures: `PROTOCOL.md` (no API call) and `PROTOCOL_paid.md`. API cost: $1.84
($0.94 `gpt-6-luna`, $0.90 `gpt-6.1-terra`). What was added after seeing results is marked **added**.

```bash
pip install -r requirements.txt scipy networkx scikit-learn openai
python graph_tests/direction.py && python graph_tests/shape.py && python graph_tests/table1_mix.py     # free
python graph_tests/judge.py analyse && python graph_tests/reader.py analyse                              # free, from saved answers
```

## Answer

**Partly corrected by the second round, at the end of this file:** the guided-prompt result below was not confirmed on new briefs.

With the paper's prompt we find no sign that a synthesis carries the relations it leaves out. A prompt that asks for it did better here. The "merged nodes" label of Table 1 reacts to how the ends are named, and its fall with size comes from the sample mix.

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

---

# Second round: when does a synthesis abstract?

Same day, protocol committed before the calls: `PROTOCOL_2.md`. $0.94 more ($2.78 in all). Scripts: `strict.py`, `maths.py`, `maths_added.py`, `structure.py`, `signs.py`.

## Answer

- **The guided-prompt lead of test 1 is not confirmed.** On 20 new briefs, with synonyms handled, readers infer nothing beyond what the text states.
- **On a graph where a few statements imply all the rest, ordinary prompts still do not abstract.** Told the rule, the larger model compresses the graph
  without loss, 5 times out of 5. The small model does not. So the ability exists, but asking for a summary does not trigger it.

## 6. Correction of test 1 (`strict.py`, exploratory)

"Not stated" used exact labels. With synonyms merged, at 256 nodes and 1,000 words, the gain on unstated links is 0.00 (larger reader) and -0.02 (small reader) for the paper's
prompt, so its +0.04 above was a labelling effect. The guided prompt kept +0.07 (p = 0.004) with the larger reader, hence a new test.

## 7. New briefs on the news graph (`structure.py`)

20 briefs per prompt, 256 nodes, 1,000 words. "Structure first" adds groups, hubs and links between groups computed by a program.

| | All links, small / larger reader | Gain on unstated links, larger reader | Overview questions |
|---|---|---|---|
| No text | 0.66 / 0.70 | | 0.59 |
| Paper's prompt | 0.75 / not run | not run (small reader: -0.01) | 0.68 |
| Guided prompt | 0.81 / 0.85 | **-0.01 (p = 0.78): not confirmed** | 0.74 |
| Structure first | 0.78 / 0.82 | +0.05 (p = 0.031) | 0.69 |
| Random list | **0.87** / not run | not run (small reader: -0.07) | **0.80** |

- **Main tests:** (1) guided gain above zero: not shown. (2) Structure first minus guided on unstated links: +0.05, p = 0.023, not shown; it states fewer links overall.
  (3) Overview, guided minus random list: -0.06, p = 0.001, the opposite of what a useful overview predicts.
- Overview = do two nodes share a neighbour, and which of two has more links. A random list is a fair sample of the graph, which helps on both. Other
  overview questions (themes, story) are not covered.
- The guided prompt does beat the paper's (+0.06 on all links, p < 0.001), because it states more links.
- *Caveat on "unstated":* when a text is silent about a pair, readers lower their answer, so the zero is not neutral (random list: -0.07). The program's text names whole groups in one sentence, which
  counts all their pairs as stated; its own gain (+0.08) is not comparable.

## 8. A graph where abstraction can be checked by logic (`maths.py`)

55 concepts, 274 implications ("every field is a commutative ring"), all of which follow from 65 of them. Briefs of 200 words.
"Derivable" = share of the 274 that follows by logic from what the text asserts.

| Derivable | Invented names | Real names |
|---|---|---|
| Paper's prompt, small model | **16 %** | 18 % |
| Guided prompt, small model | 19 % | 19 % |
| Random list, same length (mean of its two versions) | **40 %** | 21 % |
| Program: the 65 essential ones, cut at the same length | 97 % | 31 % (names are longer, so fewer fit) |

- Main test: paper's prompt minus random list, -25 points, p = 0.002. Guided minus paper's: +4, p = 0.24. With real names, no difference from the list (-2, p = 0.38).
- Briefs describe the graph ("a large central web links...") instead of stating implications. The extraction drops such vague links; on the lists it recovers 99.8 % or more on average.

**Added, exploratory, invented names (`maths_added.py`):** a prompt saying that implications chain, and asking for only those from which the others follow.

| Derivable | Small model | Larger model |
|---|---|---|
| Paper's prompt | 16 % (10 briefs) | 9 % (5 briefs) |
| Prompt that gives the rule | 8 % (10 briefs) | **100 %, five times out of five** |

- The larger model finds the 65 essential implications among 274 shuffled ones. The small one mostly explains why the task is hard.
- *Caveat:* this prompt nearly gives the algorithm. It shows a capacity, not a habit. News relations have no such rule, so nothing guarantees a comparable compression there.

## 9. Direction and sign (`signs.py`)

128 nodes, random arrows and random signs (strengthens or weakens), 1,000 words, 10 briefs each, small model. Chance is 50 %.

| Read back correctly | Direction | Sign |
|---|---|---|
| Paper's prompt | 77 % | 73 % |
| Plus "say which acts on which, and whether it strengthens or weakens" | 80 % | 81 % |
| Random list | 90 % | 95 % |

- The extra sentence is not shown to help (+3 points, p = 0.39; +8, p = 0.12).
- **No pull of intuition:** signs that go against what the model finds natural survive as well as the others (75 against 75 %). The random list is no different (p = 0.67).

## What this changes in the ranking above

1. Look for the compressible part of a graph with a program (implications, inheritance, repeated patterns), then let the model write. Test 8 shows the gap between the two.
2. The guided prompt alone is no longer a priority.
3. Hierarchies and maths are a good test bed, because logic replaces the judge. A graph with approximate rules would be the next step towards news.

---

# Third round: is there anything to abstract?

Night of 2026-12-29 to 30, free models only, no paid call. Protocols committed before the results of each test: `PROTOCOL_3.md` to `PROTOCOL_26.md`. Models: `gemma4-26b-moe` (no reasoning), `qwen4-35b-moe` (low effort),
and for test F `mistral-5-nano` and `deepseek-4-1-flash`. Public graphs come from `huggingface.co/datasets/VLyb` and `linxy/ICEWS14`; they are not copied here.

```bash
python graph_tests/condense.py DATA_DIR && python graph_tests/tolerant.py bits DATA_DIR && python graph_tests/events.py DATA_DIR/icews && python graph_tests/perfect.py        # no model
python graph_tests/rules.py analyse && python graph_tests/tolerant.py analyse && python graph_tests/replicate.py analyse && python graph_tests/categories.py analyse             # from saved answers
python graph_tests/which_graphs.py analyse && python graph_tests/meaning.py analyse && python graph_tests/kinds.py analyse
```

## Answer

1. **The news graph has almost nothing to condense** (tests 10 to 12). It is thin rather than special: WordNet is the same, and another news graph loses its regularity once thinned.
2. **What a reader learns from a synthesis is what it states** (test 15), across five writers. "Worse than a random list" holds for three of the five.
3. **When a graph hides rules between unnamed groups, the paper's prompt misses them; a program finds them** (tests 13, 14). The model can write from the program's list, but rewriting can distort it.
4. **When groups are familiar categories, three of four models state them by themselves, and also when the links say otherwise** (test 19). Apparent abstraction can come from the words, not from the graph.
5. **On news too, briefs bring together names that the given graph does not link** (test 21), for four writers out of four.
6. **Hiding names behind codes is not a remedy** (test 22): false groups go, the text is no more useful, and faithful writers lose links. The program is.
7. Null or failed: categories on news, telling the rule, predicting from regularity when condensing helps, our order of hubs and communities, meaning on a real medical graph.

## 10. How much can a program condense? (`condense.py`, `tolerant.py bits`, test D and J1)

Names saved by an exact text that may use groups and exceptions, against a list by hub. "Excess" removes what rewired graphs with the same degrees save.

| Graph | Relations | Saving | Rewired | Excess | Excess in bits, block model |
|---|---|---|---|---|---|
| **News, 256 nodes** | 357 | 3 % | 1 % | **2.5 points** | -0.6 points |
| News, 977 nodes | 1,095 | 1.5 % | 0.5 % | 1.0 | not run |
| WordNet, 5 samples | 360 | 4 % | 1 % | 2.8 | 2.5 |
| Freebase, 5 samples | 1,722 | 33 % | 15 % | 18 | 19 |
| Family relations, one relation at a time | 721 | 32 % | 6 % | 26 | 58 |
| Medicine (UMLS) | 3,105 | 58 % | 30 % | 28 | 21 |
| Implications of test 8 | 274 | 61 % | 5 % | 56 | 59 |
| Planted groups, 10 / 20 / 40 % of relations moved | 512 | 56 / 33 / 13 % | 13 / 13 / 10 % | 43 / 20 / 3 | 47 / 23 / 3 |

- Prediction held for names (below 5 points). In bits we expected a small gain on news and found none.
- **News is not the only thin graph.** WordNet, and single relations of WordNet or Freebase, save almost nothing either. All relations together make the family graph complete, so single relations were added after the check run.
- The bits column uses sample 0 only.
- **Guessing hidden relations** from shared neighbours works on news (AUC 0.69, rewired 0.50): local regularity exists, but it is too scattered to be stated in fewer words.

## 11. Another news graph (`events.py`, test K)

ICEWS 2014: events between political actors, coded from news. 5 samples of 256 actors.

| | Relations | Excess, names | Excess, bits |
|---|---|---|---|
| Whole year | 1,228 | 7.2 points | 4.8 points |
| One month (January / July) | 539 / 587 | 2.7 / 2.6 | 0.8 / 1.4 |
| Whole year, thinned to 357 relations | 357 | 0.2 | 2.3 |

We predicted more than 5 points in bits for the year: 4.8, just missed. Density matters: thinned to the size of the paper's graph, most of the regularity goes.

## 12. Categories do not help (`categories.py`, test G)

Two models put each label of the news graph in one of 12 categories (they agree on 82 %). Guessing hidden relations: themes 0.86, theme x category 0.82, with either model. No gain over shuffled categories (p = 0.07 and 0.29). The four themes are the only
regularity found, and they come from how the corpus was built.

## 13. A program condenses, then the model writes (`rules.py`, test E)

64 nodes with invented names, hidden groups, 512 relations of which a share is moved at random. 200 words. AUC of a reader on 80 pairs, 10 graphs per cell.

| Relations moved | 0 % | 10 % | 20 % | 40 % | 100 % |
|---|---|---|---|---|---|
| **qwen4-35b** paper's prompt | 0.59 | 0.54 | 0.51 | 0.51 | 0.53 |
| guided prompt | 0.65 | 0.53 | 0.56 | 0.57 | 0.54 |
| list by hub | 0.61 | 0.58 | 0.65 | 0.66 | 0.64 |
| **condensed first** | **0.91** | **0.84** | **0.67** | **0.63** | 0.57 |
| program's text alone | 0.98 | 0.92 | 0.67 | 0.53 | 0.53 |
| **gemma4-26b** paper's prompt | 0.53 | 0.49 | 0.49 | 0.50 | 0.52 |
| condensed first | 0.71 | 0.62 | 0.55 | 0.53 | 0.52 |
| program's text alone | 0.76 | 0.67 | 0.59 | 0.57 | 0.54 |

- **Condensed first beats the paper's prompt**, 10 to 40 % pooled: +0.19 (p = 0.002) and +0.08 (p = 0.004). Main test met with both models.
- Condensed first minus the program's text alone: +0.01 (p = 0.73) and -0.04 (p = 0.017): no loss shown at the threshold.
- The scripts were run twice to fill gaps, and a few `qwen4-35b` texts were written again. The tables use the second run; the first gave +0.18 for the main test.
- The paper's prompt is below the list by hub (-0.11, p = 0.002, both models) and not shown better than no text at all.
- A perfect reader of the program's text (`perfect.py`, added) would get 1.00 / 0.92 / 0.68 / 0.58: `qwen4-35b` reads almost all there is, `gemma4-26b` misses a good part.

## 14. Rules that tolerate exceptions (`tolerant.py`, test J)

The exact program refuses rules with many exceptions. A block model finds the groups, then says "most members of group 1 are linked to most members of group 2".

| 10 new graphs per cell, relations moved | 10 % | 20 % | 40 % | 60 % |
|---|---|---|---|---|
| **qwen4-35b** exact program | 0.90 | 0.68 | 0.54 | 0.53 |
| **tolerant program** | 0.85 | **0.77** | 0.64 | 0.67 |
| list by hub | 0.63 | 0.62 | 0.70 | 0.66 |
| tolerant list, then the model writes | 0.60 | 0.64 | 0.59 | 0.54 |
| paper's prompt | 0.53 | 0.53 | 0.50 | 0.49 |

- Main tests, 20 to 60 % pooled: tolerant minus exact +0.11 (p = 0.002), and +0.05 (p = 0.004) with `gemma4-26b`: met. Tolerant first minus paper's prompt: +0.08 (p = 0.004) and +0.02 (p = 0.12): only with one model.
  Tolerant minus list by hub: +0.03 (p = 0.04) and -0.01 (p = 0.29): not shown. At 60 % no group is found and the program falls back to the list by hub.
- **Rewriting costs** 0.10 and 0.09 (p = 0.002 both, not a planned test). `qwen4-35b` adds things that are false, for example groups called "near-cliques" when their members are not linked to each other.
- On public graphs, a perfect reader of the tolerant text would recover 55 to 88 % of three family relations in 200 words, against 26 or 27 % with the list by hub (added, no model).

## 15. Do earlier results hold outside OpenAI? (`replicate.py`, `cross.py`, test F)

News graph, 256 nodes, 1,000 words, paper's prompt, 10 briefs per writer. "Stated" = both nodes named in one sentence, synonyms merged. Reader: `qwen4-35b` for all (`gemma4-26b` gives the same order).

| Writer | Links stated | Reader, synthesis | Reader, random list | Difference |
|---|---|---|---|---|
| gemma4-26b-moe | 18 % | 0.63 | 0.82 | -0.18, p = 0.002 |
| mistral-5-nano | 42 % | 0.71 | 0.82 | -0.12, p = 0.002 |
| gpt-6-luna (round 1) | 45 % | 0.73 | 0.85 | -0.13, p = 0.002 |
| qwen4-35b-moe | 66 % | 0.85 | 0.83 | +0.01, p = 0.39 |
| deepseek-4-1-flash | 68 % | 0.82 | 0.81 | +0.01, p = 0.21 |

- **"A synthesis tells less than a random list" depends on the writer.** It holds for three of these five, and for `gpt-6.1-terra` in round 1. The random lists state 56 to 68 %.
- **What a reader learns follows the share of links stated**, whoever writes. No writer scores above a list that states as much. This is what loss predicts, not abstraction. The cross-reading was added after two models gave opposite results.
- Logic test, invented names, derivable share: 6, 21, 25 and 28 % for the four free models against 34 to 38 % for the random list. Same direction everywhere; the 0.01 threshold is met for `gemma4-26b` (p = 0.002) and `mistral-5-nano` (0.005), not for `deepseek` (0.015) and `qwen4-35b` (0.066).

## 16. Told that groups exist (`rules.py told`, test H)

One more sentence in the guided prompt: there are hidden groups, find them first. Relations moved 0 / 10 / 20 / 40 %.

- `gemma4-26b`: 0.54 / 0.53 / 0.48 / 0.48. Told minus guided: -0.00 (p = 0.80).
- `qwen4-35b`: 0.74 / 0.57 / 0.57 / 0.54, on 21 briefs only: 19 of 40 came back empty, the model still reasoning after 24,000 tokens. Told minus guided on those: +0.01 (p = 0.78). Too many missing to conclude; far below the program's list in any case.

## 17. Does measured regularity predict when condensing helps? (`which_graphs.py`, test I)

24 graphs, invented names, 5 shuffles each. Rank correlation between the excess saving of test D and the advantage of the program's text over the list by hub: -0.34 (p = 0.10) and 0.03 (p = 0.91). **Our prediction fails.**
Condensed first minus paper's prompt: 0.33 (p = 0.11) and 0.49 (p = 0.015), below the threshold.

- Even a perfect reader gives 0.19 (p = 0.36): the exact program can need more than 200 words, and saving says nothing about what fits in a given length.
- **By family, `qwen4-35b`** (paper's prompt / condensed first / list by hub): medicine 0.61 / 0.89 / 0.84, family relations 0.56 / 0.67 / 0.66, news 0.58 / 0.72 / 0.82, WordNet 0.66 / 0.71 / 0.71. Condensed first is above the paper's prompt on 19 of 22 public
  graphs (18 with `gemma4-26b`), but hardly above a plain list by hub. Descriptive, not a planned test.
- **Stars are the exception where the paper's prompt wins:** when one node is linked to almost all others, it scores 0.88 to 1.00 with `qwen4-35b` and 0.73 to 1.00 with `gemma4-26b`, and lists do worse because they enumerate.

## 18. Which regularities does a model state by itself? (`kinds.py`, test M)

64 nodes, 10 % of relations moved, invented names, 10 graphs per kind.

| | Communities | 8 hubs | Linked groups |
|---|---|---|---|
| `qwen4-35b`, paper's prompt | **0.74** | 0.57 | 0.55 |
| `qwen4-35b`, guided prompt | **0.88** | 0.65 | 0.55 |
| `qwen4-35b`, program | 0.94 | 0.96 | 0.90 |
| `gemma4-26b`, paper's prompt | 0.48 | 0.55 | 0.49 |

We predicted hubs first. Instead, `qwen4-35b` finds groups whose members are linked to each other (communities minus linked groups +0.19, p = 0.002), not hubs (+0.02, p = 0.23). With 8 hubs it names the right ones, then says the others
have "one or two edges" to them, while they are linked to nearly all 8. The planned main test (hubs minus linked groups) fails with both models (p = 0.048 and 0.23).

## 19. Groups with a meaning (`meaning.py`, `false_groups.py`, `medical.py`, tests L and N)

Same planted graphs, but each hidden group is a familiar category (metals, fruits, sports...). Control: the same names dealt at random.

| Guided prompt, relations moved 0 / 10 / 20 / 40 % | Meaningful groups | Same names at random | Difference, pooled |
|---|---|---|---|
| `qwen4-35b` | 0.93 / 0.78 / 0.66 / 0.55 | 0.56 / 0.51 / 0.53 / 0.56 | **+0.19, p = 0.002** |
| `deepseek-4-1-flash` (writes only, read by `qwen4-35b`) | 0.89 / 0.70 / 0.61 / 0.52 | 0.53 / 0.54 / 0.51 / 0.49 | **+0.16, p = 0.002** |
| `mistral-5-nano` (same) | 0.89 / 0.70 / 0.57 / 0.51 | 0.55 / 0.49 / 0.52 / 0.51 | **+0.15, p = 0.004** |
| `gemma4-26b` | 0.55 / 0.53 / 0.51 / 0.51 | 0.52 / 0.50 / 0.48 / 0.52 | +0.02, p = 0.07 |

- **Paper's prompt (main test):** +0.14 (p = 0.002) `qwen4-35b`, +0.05 (0.002) `mistral`, +0.03 (0.04) `deepseek`, +0.02 (0.09) `gemma4-26b`. Met for two of four; we had predicted `deepseek`.
- Names do not give links away: without text the reader scores below 0.5 on meaningful groups (0.34 to 0.45), because it expects links inside a category. The list by hub gains nothing from meaning (+0.01, p = 0.48), so the gain is the writer's.
- **The writers follow the names more than the links** (`false_groups.py`, added). Share of briefs that list at least 6 of the 8 members of a category in a row, when names are dealt at random:

| | `qwen4-35b` | `deepseek` | `mistral` | `gemma4-26b` |
|---|---|---|---|---|
| Paper's prompt, meaningful / random | 100 / 98 % | 100 / 85 % | 100 / 85 % | 50 / 18 % |
| Guided prompt, meaningful / random | 100 / 100 % | 98 / 98 % | 98 / 92 % | 75 / 45 % |

  Listing a category in a row is not always a claim about links. Several briefs do claim it ("six recurring clusters explain most links"), and at least one says correctly that links inside a category are rare.
- **Real medical graph** (`medical.py`): 5 UMLS relations, real names against the same names shuffled, score minus no-text score. Paper's prompt -0.02, guided -0.03, list by hub -0.02. No gain from meaning there. Descriptive, 5 shuffles.

## 20. A program protects against most false groups (`meaning.py program`, test O)

Writer and reader `qwen4-35b`, same graphs as test 19, relations moved 0 / 10 / 20 / 40 %.

| | Meaningful groups | Same names at random |
|---|---|---|
| Guided prompt (test 19) | 0.93 / 0.78 / 0.66 / 0.55 | 0.56 / 0.51 / 0.53 / 0.56 |
| **Condensed first** | 0.97 / 0.88 / 0.77 / 0.62 | **0.89 / 0.80 / 0.65 / 0.57** |
| Program's text alone | 0.99 / 0.90 / 0.65 / 0.55 | 0.96 / 0.91 / 0.66 / 0.54 |

- **Main test met:** with names at random, condensed first minus guided, +0.19 (p = 0.004).
- The pull of names does not vanish: aligned minus shuffled is still +0.08 with the program's list (p = 0.004).
- Categories listed in a row per brief, names at random: 1.0 with the program's list, 7.2 without.

**Other writers (added after test Q, planned before the calls).** Condensed first minus guided prompt, names at random: `deepseek` +0.27 (p = 0.002), `mistral` +0.24 (p = 0.002), both read by `qwen4-35b`; `gemma4-26b`, reading itself, +0.03
(p = 0.023), not met. So the remedy holds for three writers of four. At 10 % moved: 0.83 and 0.81 for the first two, against 0.54 and 0.49 with the guided prompt.

## 21. On news, does the brief follow the graph or the names? (`names_news.py`, test P)

256-node news graph, labels dealt at random, paper's prompt, 1,000 words, 10 briefs per writer. Share of pairs named in one sentence:

| Writer | Links given to the model | Links of the original graph, never shown | Same, by chance | Leak | Given links, true names |
|---|---|---|---|---|---|
| `gemma4-26b` | 7 % | 8 % | 2 % | **+6 points** | 18 % |
| `mistral-5-nano` | 23 % | 11 % | 3 % | **+8** | 42 % |
| `qwen4-35b` | 54 % | 18 % | 10 % | **+8** | 66 % |
| `deepseek-4-1-flash` | 59 % | 18 % | 8 % | **+9** | 68 % |

- Main test met for the four writers (p = 0.002 each). `gemma4-26b` names together as many pairs of the graph it never saw as of the one it was given.
- Every writer keeps fewer of the given links when names are shuffled: part of the fidelity measured on the true graph comes from what the model already finds natural.
- Naming two things in one sentence is not always claiming a link. "Chance" = 200 other random deals of the same labels.

## 22. Hiding the names while the model writes (`codes.py`, test Q)

The writer sees a meaningless word for each name; a program puts the names back; the reader sees names. Planted graphs, new seeds, writer and reader `qwen4-35b`, moved 0 / 10 / 20 / 40 %.

| | Meaningful, names | Meaningful, codes | Random, names | Random, codes |
|---|---|---|---|---|
| Guided prompt | 0.89 / 0.78 / 0.68 / 0.57 | 0.64 / 0.58 / 0.53 / 0.53 | 0.61 / 0.51 / 0.52 / 0.50 | 0.67 / 0.56 / 0.54 / 0.52 |
| Condensed first | 0.98 / 0.92 / 0.79 / 0.63 | 0.93 / 0.85 / 0.70 / 0.59 | 0.89 / 0.84 / 0.73 / 0.60 | 0.93 / 0.83 / 0.69 / 0.59 |

- Codes remove the false groups (6.6 categories in a row per brief with names, 0 with codes) **but do not make the text more useful**: +0.04 (p = 0.045) with the guided prompt, -0.01 (p = 0.51) with the program's list. Main tests not met.
- When names agree with the graph, codes cost 0.16 (p = 0.002), and 0.06 with the program's list (p = 0.008).
- The names columns repeat tests L and O on new graphs, with the same result.

News graph, true names, 1,000 words, reader `qwen4-35b`:

| Writer | Links stated, names / codes | Reader, names / codes |
|---|---|---|
| `qwen4-35b` | 66 / 50 % (p = 0.006) | 0.85 / 0.69 (p = 0.002) |
| `deepseek-4-1-flash` | 68 / 59 % (p = 0.005) | 0.81 / 0.77 (p = 0.002) |
| `mistral-5-nano` | 42 / 39 % (p = 0.41) | 0.70 / 0.71 (p = 0.40) |
| `gemma4-26b` | 18 / 31 % (p = 0.021) | 0.64 / 0.67 (p = 0.026) |

As predicted for the two most faithful writers, names help when they agree with the graph. Texts with codes are longer once names are back (up to 1,199 words against 988), which should favour codes.

## 23. A denser news graph (`dense_news.py`, test R)

Political events of 2014 (ICEWS), real names, 1,000 words, reader `qwen4-35b`. Year: 10 samples of 256 actors, about 1,300 links. Core: the 100 most linked actors, 1,345 links, one graph with 10 orders and question sets.

| Reader's score | Year | Core |
|---|---|---|
| No text, names only | 0.73 | 0.66 |
| List by hub | 0.77 | 0.74 |
| Exact program / tolerant program | 0.74 / 0.71 | 0.72 / 0.61 |
| `qwen4-35b`: paper's prompt / condensed first | 0.79 / 0.79 | 0.71 / 0.71 |
| `deepseek-4-1-flash`: paper's prompt / condensed first | 0.78 / 0.74 | 0.67 / 0.74 |

- **Condensed first shows no gain** over the paper's prompt in any of the four cases (p from 0.03 to 0.79) nor over the list by hub (p from 0.14 to 0.87). First prediction not met. With real names, the remedy found on planted graphs shows nothing here; section 24 says why.
- The paper's prompt is below the list by hub in one case of four: `deepseek-4-1-flash` on the core, -0.07 (p = 0.006).
- The tolerant program is worse than the list by hub on the core (-0.13, p = 0.004), against our prediction: approximate groups mislead when the graph has none that are clean.
- Names alone already give 0.66 to 0.73, so every text adds little: at most 0.08 here. With 10 samples and a spread of about 0.06, gains under about 0.06 would be missed.

## 24. The same graph with invented names (`dense_news.py ... invented`, `dense_short.py`, test S)

Designed after seeing test R: names alone gave 0.66 to 0.73. Same graphs and questions, one invented word per actor.

| Reader's score, invented names | Year | Core |
|---|---|---|
| No text | 0.52 | 0.51 |
| **List by hub, 1,000 words** | **0.86** | **0.83** |
| List by hub, 650 words (added after the results) | 0.77 | 0.76 |
| Exact program | 0.77 | 0.75 |
| `qwen4-35b`: paper's prompt / condensed first | 0.58 / 0.70 | 0.53 / 0.70 |
| `deepseek-4-1-flash`: paper's prompt / condensed first | 0.56 / 0.66 | 0.54 / 0.67 |

- **Condensed first beats the paper's prompt in the four cases**, by +0.10 to +0.16 (p from 0.004 to 0.0099). First prediction met. One text of 80 is missing (`qwen4-35b`, core, wrong format six times).
- **But it is far below the plain list by hub**: -0.13 to -0.20 (p from 0.002 to 0.012). Part of this is length: the models wrote 690 to 850 words on average, not 1,000. Against a list of 650 words, condensed first is still 0.06 to 0.11 lower (p from 0.002 to 0.07) and the paper's prompt 0.19 to 0.22 lower (p = 0.002 each).
- The paper's prompt gives 0.02 to 0.05 more than no text at all (p from 0.05 to 0.49). So with real names, most of the 0.67 to 0.79 seen in test R was already in the names.
- The same control on the paper's own news graph is in section 25, with a milder result.

## 25. The paper's graph with invented names (`paper_invented.py`, test T)

Same graph (256 nodes), orders, questions, prompt and reader (`qwen4-35b`) as test F. Each node gets an invented label with as many words as its real one. Lists are cut to the length of each synthesis. No text: 0.47 (chance is 0.50; 0.64 with real names).

| Writer | Synthesis | Grouped list | Random list | Synthesis, real names (test F) | Links in one sentence, synthesis / grouped list |
|---|---|---|---|---|---|
| `deepseek-4-1-flash` | 0.70 | 0.85 | 0.74 | 0.82 | 54 / 78 % |
| `qwen4-35b` | 0.63 | 0.84 | 0.72 | 0.85 | 39 / 74 % |
| `mistral-5-nano` | 0.62 | 0.77 | 0.69 | 0.71 | 33 / 63 % |
| `gemma4-26b` | 0.57 | 0.78 | 0.72 | 0.63 | 20 / 67 % |

- **The synthesis does carry information about the graph**: +0.10 to +0.24 over no text, for the four writers (p from 0.002 to 0.008). We expected it for two only. This differs from test S, where the paper's prompt added almost nothing.
- **A grouped list of the same length carries more**, for the four writers: +0.15 to +0.22 (p from 0.002 to 0.006). Prediction met.
- `qwen4-35b`, level with the random list with real names, falls below it with invented ones (-0.09, p = 0.0098). No difference shown for `deepseek-4-1-flash` (-0.04, p = 0.16).
- "The synthesis loses more than the lists when names are invented" is **not general**: true for `qwen4-35b` (p = 0.0098), not shown for the three others.
- With invented names the lists also lose 0.07 to 0.13: the reader no longer completes them with what it knows, and synonyms become unrelated words.
- The questions are about single links, which suits lists; section 26 asks overall questions. This says nothing about how readable or useful a text is to a person.

## 26. Overall questions on the paper's graph (`overall.py`, test U)

Texts of test T (invented names), reader `qwen4-35b`. Central nodes = is it among the 20 most linked? Groups = are two unlinked nodes in the same group found by a program? Between = do two groups have more links than most pairs of groups? Overall = mean of the three.

| Writer | Overall: synthesis / grouped list / random list | Central nodes | Groups | Between groups |
|---|---|---|---|---|
| `deepseek-4-1-flash` | 0.84 / 0.86 / 0.81 | 0.98 / 1.00 / 0.98 | 0.63 / 0.73 / 0.58 | 0.92 / 0.85 / 0.87 |
| `mistral-5-nano` | 0.82 / 0.83 / 0.80 | 0.96 / 0.98 / 0.98 | 0.60 / 0.63 / 0.56 | 0.89 / 0.88 / 0.85 |
| `qwen4-35b` | 0.78 / 0.84 / 0.80 | 0.91 / 0.99 / 0.97 | 0.57 / 0.70 / 0.56 | 0.87 / 0.83 / 0.86 |
| `gemma4-26b` | 0.72 / 0.82 / 0.79 | 0.87 / 0.98 / 0.97 | 0.50 / 0.66 / 0.55 | 0.78 / 0.84 / 0.86 |
| No text | 0.50 | 0.52 | 0.51 | 0.48 |

- **On overall questions the synthesis nearly catches up with the grouped list.** The gap falls from 0.15-0.22 on single links to 0.01-0.10. It is shown for `gemma4-26b` only (p = 0.006), not for `qwen4-35b` (-0.06, p = 0.018), `mistral-5-nano` (p = 0.35) or `deepseek-4-1-flash` (p = 0.55).
  Prediction half met: the gap is smaller, but the list is not ahead for the four writers.
- All four syntheses tell far more than no text (+0.22 to +0.34, p = 0.002 each).
- By kind (secondary), the list is ahead on groups for `qwen4-35b` and `gemma4-26b`. On links between groups the synthesis has the higher mean for three writers of four, but no difference is shown (p from 0.18 to 0.83).
- **The synthesis is never shown to be better than either list.** "No difference shown" is not "equal": with 10 repetitions, gaps under about 0.05 to 0.07 would be missed.
- Limits: central nodes are nearly solved by every text, so they separate little. Links between groups rest on the same 21 pairs in every repetition. Groups are a program's, and each is named by five members. Storyline and readability are not measured.

## 27. Overall questions on real graphs with much to condense (`structured.py`, `structured_check.py`, tests V and V2)

Two public graphs with invented names, 20 repetitions, reader `qwen4-35b`: a sample of FB15k-237 (256 nodes, 1,158 links, 600 words) and one relation of Kinship (104 nodes, 754 links, 400 words). Questions: central nodes, nodes linked to the same others, densely linked sets. None uses the program's groups. Overall score = mean of the three.

| | FB15k-237: paper's prompt / condensed first / list by hub | Kinship: paper's prompt / condensed first / list by hub |
|---|---|---|
| `qwen4-35b` | 0.73 / **0.91** / 0.77 | 0.67 / 0.82 / 0.93 |
| `mistral-5-nano` | 0.71 / 0.84 / 0.79 | 0.68 / 0.74 / 0.90 |
| `deepseek-4-1-flash` | 0.70 / 0.84 / 0.79 | 0.70 / 0.69 / 0.91 |
| `gemma4-26b` | 0.67 / 0.74 / 0.76 | 0.62 / 0.79 / 0.92 |
| Program's text alone, no model | 0.92 | 0.92 |
| No text | 0.60 | 0.58 |

- **Paper's prompt: below a list of the same length everywhere.** Threshold met in 7 cases of 8 (-0.07 to -0.30); for `qwen4-35b` on FB15k-237 p = 0.042, and p < 0.001 against the fairer list below.
- **Condensed first: above the list for `qwen4-35b` on FB15k-237 only** (+0.14, p < 0.001). On Kinship it is below for the four writers (-0.11 to -0.22). Prediction (above on both graphs for two writers) not met.
- **The program's text alone does as well or better.** `qwen4-35b` equals it on FB15k-237 (-0.01, p = 0.74) and every other case is below. With this reader, no writing by a model improved the program's text. With faster readers it does (section 28).

**Control (V2), written after three writers were read.** The list by hub is a weak opponent on central nodes, and the questionnaire leaks them (no text already gives 0.87 on FB15k-237). New opponent: random links grouped by node, same length, without the central questions.

| FB15k-237, *alike* and *between* only | Condensed first | Grouped list | Difference |
|---|---|---|---|
| `qwen4-35b` | 0.87 | 0.79 | **+0.07** (p = 0.0085) |
| `mistral-5-nano` | 0.78 | 0.79 | -0.01 (p = 0.73) |
| `deepseek-4-1-flash` | 0.76 | 0.78 | -0.01 (p = 0.71) |
| `gemma4-26b` | 0.64 | 0.77 | -0.12 (p < 0.001) |

- The advantage remains for `qwen4-35b`, as predicted. It is the first real graph where we show, with a test fixed in advance, that a text written by a model tells a reader more than a list of the same length (planted graphs already showed it, tests E and J). That writer is also the reader; section 28 changes the reader.
- Missing: 7 condensed-first texts of 80 on Kinship (2 or 3 of 20 for three writers), and 9 program texts of 20, because the reader gave no valid answer in six tries.

## 28. Other readers (`other_reader.py`, `other_reader_hub.py`, test W)

Same texts as test V, read by two models that answer at once, without reasoning: `deepseek-4-1-flash` (mean of 3 readings) and `gemma4-26b`. Scores on *alike* and *between* only. All of them are lower than with `qwen4-35b`, which reasons before it answers.

Condensed first **written by `qwen4-35b`**, against:

| Reader | Graph | Text | Grouped list | List by hub (added) | Program's text |
|---|---|---|---|---|---|
| `deepseek-4-1-flash` | FB15k-237 | 0.74 | 0.66 (**+0.08**, p = 0.002) | 0.69 (+0.05, p = 0.048) | 0.64 (**+0.10**, p = 0.003) |
| `deepseek-4-1-flash` | Kinship | 0.83 | 0.61 (**+0.22**, p < 0.001) | 0.77 (**+0.06**, p = 0.002) | 0.71 (**+0.12**, p < 0.001) |
| `gemma4-26b` | FB15k-237 | 0.63 | 0.62 (+0.01, p = 0.47) | 0.66 (-0.03, p = 0.25) | 0.61 (+0.03, p = 0.28) |
| `gemma4-26b` | Kinship | 0.71 | 0.55 (**+0.16**, p < 0.001) | 0.71 (0.00, p = 0.86) | 0.59 (**+0.12**, p < 0.001) |

- **The advantage of the text by `qwen4-35b` does not come from reading itself**: it holds with `deepseek-4-1-flash` as reader, the main test. It is not shown with `gemma4-26b` on FB15k-237.
- **For a reader that does not reason, the model's text is better than the program's** in three cases of four. The program's text gives rules to apply one by one; a reasoning model does so, a fast one does not. So a good writer turns rules into something easier to use.
- **It depends on the writer.** None of the three others beats both lists on any graph, with any reader. `gemma4-26b` beats the grouped list on Kinship with one reader (+0.09, p = 0.002), but not the list by hub.
- The paper's prompt never beats the grouped list. It is below in 10 of the 16 cases at the 0.01 threshold, 8 of them on FB15k-237.
- With central nodes included, `qwen4-35b` stays ahead of the list by hub on FB15k-237, but not on Kinship, where its texts say little about who has most links.

## 29. Eight other graphs (`more_graphs.py`, test X)

Four other Kinship relations, two other samples of FB15k-237, two UMLS relations; none used before for this. Texts written by `qwen4-35b`, read by `deepseek-4-1-flash` without reasoning, 8 repetitions. *Alike* and *between* questions. The unit is the graph (n = 8), so p cannot go below 0.008.

| Condensed first (0.74) against | Mean difference | Graphs above | p |
|---|---|---|---|
| Grouped list, same length | +0.07 | 6 of 8 | 0.078 |
| List by hub, same length | -0.01 | 4 of 8 | 0.79 |
| Program's text, same length | +0.08 | 7 of 8 | 0.031 |
| Paper's prompt | +0.13 | 7 of 8 | 0.031 |

- **The advantage found on two graphs is not confirmed as a general rule.** The direction is the same against the grouped list and the program's text, but no main test meets the threshold. Against the list by hub there is no advantage. UMLS relation 0, where the written text is the worst of all, is the clearest exception.
- By kind (secondary), nodes that are linked to the same others are better conveyed than by a grouped list on 8 graphs of 8 (+0.13, p = 0.008). Links between sets are not (+0.01).

## 30. A summary, or the whole graph? (`whole_graph.py`, test Y)

Same eight graphs, questions and fast reader. The whole graph holds every link; the summary is 42 % as long as the sorted list.

| Text | *Alike* and *between* | Central nodes |
|---|---|---|
| Summary, condensed first | 0.74 | 0.76 |
| Whole graph, links in random order | 0.67 | 0.95 |
| Whole graph, list by hub | **0.86** | 0.78 |

- Main test not met: the summary is above the links in random order on 7 graphs of 8 (+0.07, p = 0.031), as predicted, but short of our threshold.
- The complete list by hub is above the summary on 8 graphs of 8 (+0.12, p = 0.008).
- **Sorting the same links changes more than summarizing them** (comparison added after the results): +0.19 on 8 graphs of 8 (p = 0.008) on *alike* and *between*, and -0.17 on central nodes, because a sorted list writes each link once, under one node only, which hides the degree of the others.
- One fast reader only. A reader that reasons may sort the links by itself.

## 31. Does sorting the links help? (`sorting.py`, test Z)

Planned after test Y, on ten graphs not used there: the paper's news graph, political events (2), FB15k-237 (3), WordNet (2), UMLS and Kinship. Invented names; **every text holds all the links**, only their order and grouping change. Unit: the graph (n = 10).

| All the links, | Words | Fast reader: neighbours and sets | Fast reader: central nodes | Reader that reasons: neighbours and sets |
|---|---|---|---|---|
| in random order | 5,195 | 0.66 | 0.98 | 0.93 |
| random order of nodes, each link once | 1,791 | 0.76 | 0.97 | 0.93 |
| sorted by hub, each link once | 1,324 | 0.78 | 0.84 | 0.95 |
| **each node with all its neighbours** | 2,940 | **0.82** | 0.97 | **0.99** |

- **Both main tests met with the fast reader** (`deepseek-4-1-flash` without reasoning). Sorted by hub minus random order: +0.12, 9 graphs of 10, p = 0.004. Each node with all its neighbours minus random order, the three kinds together: +0.10, 10 of 10, p = 0.002.
- On the paper's graph: 0.62 in random order, 0.70 sorted by hub, 0.77 with full neighbour lists.
- As predicted, the full neighbour list keeps central nodes readable where the list by hub hides them (+0.13, 10 of 10, p = 0.002).
- **With a reader that reasons** (`qwen4-35b`, 2 repetitions), the gain of the full neighbour list is small and short of the threshold (+0.05, 7 of 8, p = 0.031). It is already near the maximum, whatever the order. 5 of its 80 readings are missing, all on UMLS and Kinship, so two graphs drop out of this comparison.
- **Not new in itself.** On graphs of 5 to 20 nodes, [Fatemi et al.](https://arxiv.org/abs/2310.04560) already found that listing each node with its neighbours usually works best, and [Ge et al.](https://arxiv.org/abs/2402.07140) that ordered edges beat random ones. What we add: graphs of 44 to 256 nodes, real knowledge graphs with invented names, overall questions, and the comparison with a summary.
- For the paper: its prompt gives the edges as a plain list. The order of that list is a choice that can change what a fast model draws from the graph.

## 32. The layout of the links changes the summary (`layout_summary.py`, `layout_lists.py`, test AA)

Same links, same prompt (the paper's), 600 words; only the layout given to the writer changes: one link per line in random order, as in the paper, or each node with all its neighbours. Reader: `deepseek-4-1-flash` without reasoning. Overall score = mean of the three kinds. Unit: the graph.

| Writer | Graphs | One link per line | Each node with its neighbours | Difference |
|---|---|---|---|---|
| `deepseek-4-1-flash`, no reasoning | 10 of test Z | 0.66 | 0.67 | +0.01 (p = 0.44) |
| `gemma4-26b`, no reasoning | 10 of test Z | 0.62 | 0.63 | +0.02 (p = 0.38) |
| `qwen4-35b`, reasons | 10 of test Z | 0.71 | 0.76 | +0.05 (8 of 10, p = 0.014) |
| **`qwen4-35b`, replication** | **8 of test X** | 0.73 | **0.83** | **+0.09 (8 of 8, p = 0.008)** |

- **First prediction wrong:** no gain is shown for the two writers that do not reason. For `qwen4-35b`, where we expected none, the gain was just short of the threshold. We fixed a replication on eight other graphs, and it is met.
- These summaries state 42 % of the links against 32 %, but that second test is not met (6 of 8, p = 0.086).

**Against lists of the same length,** on the eight graphs (fixed after the replication):

| | Overall | Neighbours and sets only | Central nodes only |
|---|---|---|---|
| Summary, from each node with its neighbours | **0.83** | 0.77 | 0.95 |
| Summary, from one link per line | 0.73 | 0.65 | 0.92 |
| List by hub | 0.74 | 0.77 | 0.68 |
| Grouped list | 0.74 | 0.71 | 0.80 |

- With the better layout, **the paper's own prompt beats the list by hub overall** (+0.09, 8 of 8, p = 0.008). Against the grouped list the gain is the same size but short of the threshold (7 of 8, p = 0.031).
- **The advantage comes from central nodes**, which a summary names and a short list hides, and which the questionnaire partly gives away (section 27). On neighbours and sets the summary is level with the list by hub (0.00, p = 0.95).
- With one link per line, as in the paper, the summary is level with both lists overall. So part of what earlier sections call a weakness of the summary comes from the layout of its input.
- One writer, one reader, invented names. On the paper's own graph and measure, the layout shows no effect (section 33).

## 33. The layout on the paper's graph and measure (`layout_paper.py`, `layout_extract.py`, test AB)

The paper's news graph, real names, 1,000 words, 10 texts per case. Share of the relations kept, one relation per line / each node with its neighbours:

| Nodes | `qwen4-35b`, named in one sentence | `qwen4-35b`, extracted, names one to one | `deepseek-4-1-flash`, named in one sentence | `deepseek-4-1-flash`, extracted, names one to one |
|---|---|---|---|---|
| 32 | 96 / 97 % | 94 / 91 % | 100 / 100 % | 90 / 86 % |
| 64 | 97 / 95 % | 82 / 85 % | 95 / 99 % | 77 / 85 % (p = 0.006) |
| 128 | 84 / 87 % | 68 / 73 % | 81 / 82 % | 63 / 67 % |
| 256 | 63 / 59 % | 45 / 43 % | 56 / 57 % | 36 / 41 % |

- **No main test met.** `qwen4-35b`: +3 points at 128 nodes (p = 0.19), -4 at 256 (p = 0.25). The predicted gain at 256 nodes is not there.
- **The layout does not reduce the fall with size:** gain at 256 minus gain at 64, -3 points (p = 0.50); -5 with extracted relations (p = 0.27).
- One secondary comparison of many is below 0.01 (`deepseek-4-1-flash`, 64 nodes, extracted, +8 points), not matched by the first measure.
- So the gain of section 32 is about overall questions, on graphs denser than this one and with invented names. It does not carry over to the number of relations kept. We see no sign that the paper's result depends on this choice of layout, for these two writers. With 10 texts, effects under about 8 points at 256 nodes would be missed.

## 34. From what size is a summary better than the whole graph? (test AC)

Protocol: `PROTOCOL_24.md`, committed before any call. Script: `growing.py`. Ten graphs that grow from about 200 to 3,200 links (40 to 2,377 nodes), invented names, two repetitions. The reader is `deepseek-4-1-flash` without reasoning. The summary has at most 600 words, by `qwen4-35b`, with the paper's prompt and every node listed with its neighbours. No text is missing.

Score on overall questions (mean of three kinds, chance 50%):

| Links | Whole graph, neighbours | Whole graph, random order | Summary | Neighbours cut at the summary's length |
|---|---|---|---|---|
| 200 | 86 | 80 | 84 | 83 |
| 400 | 88 | 79 | 82 | 82 |
| 800 | 89 | 77 | 76 | 77 |
| 1,600 | 86 | 76 | 71 | 72 |
| 3,200 | 84 | 75 | 64 | 70 |

- **Main test 1, as predicted:** at 3,200 links the summary is 20 points below the whole graph with neighbours (ten graphs of ten, p = 0.002). The gap is also shown at 400 (p = 0.006), 800 and 1,600 links; it is not shown at 200 (-2 points, p = 0.32).
- **Main test 2, as predicted:** the gap widens by 18 points from 200 to 3,200 links (ten of ten, p = 0.002). We find no size from which the summary wins.
- **Main test 3, prediction not confirmed:** listing neighbours gains 6 to 12 points at every size (ten graphs of ten each time, p = 0.002), but the gain is not shown to grow with size (+3 points, p = 0.22).
- At 3,200 links the summary still tells the central nodes (98%), but nothing on nodes with the same neighbours (48%) or linked sets (47%). Even the whole graph in random order is then better (+11 points, p = 0.004).
- The summary is never shown to beat a list cut at its length, at any size.

**Limits.** The summary's length is fixed; a longer one would keep more. One writer and one reader. The questions are built again at each size, so the columns compare within a row better than down a column. The questionnaire partly gives away the central nodes. The largest text has about 16,000 words (35,000 tokens for the reader, about 3 seconds); we do not know what happens near the limit of the reader's window. A person cannot read 16,000 words, so none of this says that summaries are useless to people.

## 35. Only the links that matter to the question (`selected.py`, test AD)

Protocol: `PROTOCOL_25.md`, committed before any call. Same graphs, questions and reader as section 34. A program keeps one line, with all its neighbours, for every node named in the questionnaire.

| Links | Selected | Whole graph, neighbours | Summary | Words: selected / whole |
|---|---|---|---|---|
| 200 | 87 | 86 | 84 | 664 / 750 |
| 400 | 90 | 88 | 82 | 1,084 / 1,405 |
| 800 | 89 | 89 | 76 | 1,667 / 2,653 |
| 1,600 | 87 | 86 | 71 | 2,579 / 5,081 |
| 3,200 | 87 | 84 | 64 | 3,992 / 9,843 |

- **No main test met.** At 3,200 links selection is 3 points above the whole graph (8 graphs of 10, p = 0.014), short of the threshold. The growth of this gap with size is not shown either (+2 points, p = 0.07).
- No loss is shown at any size, with 41% of the words at 3,200 links.
- Selection beats the summary from 400 links on (ten graphs of ten each time, p = 0.002), but its texts are longer and it sees which nodes are asked about.
- Giving the number of links of each node does not help the overall score.

**Limits.** One questionnaire names up to 240 nodes, so half of a large graph is selected. With one question at a time the text would be much shorter; not tested. One reader.

## 36. One question at a time, and a second reader (`one_question.py`, test AE)

Protocol: `PROTOCOL_26.md`, committed before any call; the second reader was replaced before its first answer because `gemma4-26b-moe` was down. Same ten graphs at 3,200 links, two repetitions, no missing text. Score: mean of shared neighbours and linked sets, one answer per case. Central nodes are left out.

| Text | Words | `deepseek-4-1-flash` | `qwen3-8-27b`, without reasoning |
|---|---|---|---|
| One question at a time, only the links of its nodes | 296 | 82 | 84 |
| Selection for the whole questionnaire | 3,992 | 76 | 81 |
| Whole graph, neighbours | 9,843 | 73 | 79 |
| Whole graph, random order | 16,001 | 59 | 66 |
| Summary | 521-526 | 48 | 50 |

- **Main test, met for one reader of two:** one question at a time beats the whole graph for `deepseek-4-1-flash` (+9 points, 9 graphs of 10, p = 0.006). For `qwen3-8-27b` the gain is short of the threshold (+5, 8 of 10, p = 0.020).
- **Both replications hold on the second reader:** whole graph above summary (+29 points, ten of ten, p = 0.002), neighbours above random order (+14, nine of ten, p = 0.004). That reader did not write the summaries.
- The gain of one question at a time is shown for shared neighbours (both readers, p < 0.01), not for linked sets.

**Limits.** Two things change together: less text, and one question instead of 72. We do not know which one matters. A program could compute these answers exactly from the same links.

## Limits of the third round

Groups of nodes are the main regularity tested; sequences, time and conditional rules are not. Planted graphs are artificial. In most tests the same model writes and reads. Two to four free models, whose exact versions are set by the service. Several tests were
designed after seeing earlier ones the same night, each with its own protocol; no correction across tests.
