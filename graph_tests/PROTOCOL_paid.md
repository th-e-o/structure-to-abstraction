# Protocol: two tests that call a model

Written and committed before any call. Budget: hard stop at $4.50 over both tests. Small model `gpt-6-luna` for most calls,
`gpt-6.1-terra` as a check.

## Test A: does the judge behind Table 1 detect merging, or does it answer "abstractive" by default?

Same judge prompt as `experiments/judge_table1.py`. The judge sees pairs of names, never the wording of the relation. Published
TNL graphs with 16 nodes or more. Each batch mixes, in random order and without telling the judge, two items of each type:
1. **real**: a relation of the published G2, both ends matched to G1, not an edge of G1, in the wording of the brief;
2. **real, source names**: the same relation written with the matched G1 labels;
3. **control**: two random G1 nodes at the same distance in G1 as that relation, from the same graph;
4. **edge**: a true edge of G1 (right answer: direct);
5. **foreign**: a G1 node with a corpus entity absent from this G1 (cosine below 0.45; right answer: unsupported).

Main quantity: share of "abstractive" for real (source names) minus control, graphs of 128 nodes or more, bootstrap over graphs and briefs.
If the interval includes 0, the label does not separate summary relations from random pairs at the same distance. The same with the
brief's wording, and by size. Judge `gpt-6-luna`, three batches per brief; `gpt-6.1-terra`, one.

## Test B: can a reader recover from a short synthesis the relations it leaves out?

Listing every relation recreates the graph trivially, so length is fixed. If a synthesis carries relations at a higher level, a reader
should recover more of the graph from it than from a plain selection of relations of the same length.

- **Source graphs:** TNL, 4 themes, 64, 128 and 256 nodes, prompt order shuffled for each brief. Lengths: 300 and 1,000 words.
- **Syntheses:** the paper's prompt by `gpt-6-luna` and by `gpt-6.1-terra`; and, by `gpt-6-luna`, a prompt that asks for
  higher-level statements from which a reader can infer the relations not listed (best case for abstraction). 10 briefs per cell.
- **Controls, for each synthesis, same number of words:** (i) *random list*: relations drawn at random, one sentence each;
  (ii) *grouped list*: the same draw, sentences grouped by entity ("A influences B, C and D"), so more relations fit.
- **No text:** the reader answers from general knowledge only.
- **Questions:** for each brief number, 40 true relations drawn at random (inferred artificial connectors excluded) and 40 false ones. Each false
  one replaces an end of a true one by a node of the same theme with the closest degree, not linked to the other end in G1 nor in the
  corpus graph. Same 80 pairs for all texts of that number.
- **Reader:** `gpt-6-luna` gives, for each pair, the probability that the source graph links them, and is told to use what is stated and what
  can be inferred. It does not see the source.
- **Score:** area under the curve (AUC) over the 80 pairs; 0.5 is chance. It uses no label matching, so neither formula of the paper is involved.
- **Main comparison:** 256 nodes, 300 words, synthesis with the paper's prompt by `gpt-6-luna` minus random list. Sign-flip test over the
  10 briefs, threshold 0.01. Above: the synthesis carries more than a plain selection. Below: it carries less. Otherwise: not shown.
- **Omitted relations:** AUC restricted to true pairs the text does not state (no extracted triple joins them, exact labels, and they are
  not named in one sentence; for lists, not listed) against the same false pairs, minus the no-text AUC on the same pairs. Positive means that the text helps
  infer what it does not say. Same threshold.
- Other cells and writers are secondary.
