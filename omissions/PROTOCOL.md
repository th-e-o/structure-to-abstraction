# Protocol: which relations do the briefs omit, and does it matter?

Written and committed before looking at what is kept or lost, except for two results already in `exploration/`:
theme position changes what is kept, and node degree did not predict survival in the published briefs
(`edge_selection.csv`, raw rank correlations, no control for position). No API call.

## Data

- Main: the 36 briefs of the prompt-order test (`gpt-6.1-terra`, paper's prompt, TNL, 4 themes, 18 briefs per size).
  Order was randomised, so position is independent of what a relation is about.
- Replication: the published briefs (`gpt-5-mini`, same graphs, 3 briefs per size, one fixed order).
- If briefs of a smaller model become available from the order test, the same analysis is repeated on them.

A relation is **kept** if the order test found it in the graph extracted from the brief. Second measure, without
extractor: both labels named in one sentence of the brief.

## Properties of a relation, computed from the source graph only

1. **Central:** mean of log2(degree) over its two ends.
2. **Corroborated:** the same pair is linked in the corpus graph G0 (labels matched at cosine 0.45, as in the paper).
   This stands in for "consensual", which the data does not hold: edge strengths and sources are not in the public
   files. G0 keeps pairs seen at least twice, or in two sources, or between two anchor entities that co-occur.
   It measures agreement of repeated extractions on the same headlines, not agreement between people.
3. **Cross-theme:** its ends belong to different themes.
4. **Redundant:** its ends share a neighbour, so a two-step detour exists.
5. **Artificial connector:** `_stitch` in `build_scope_granularity.py` ties stray components to the most connected node
   of another theme, without support in the corpus. The public files dropped the flag, so connectors are inferred: a
   cross-theme edge whose removal disconnects the graph and that ends on the most connected node outside the other
   end's theme. 17 of 235 edges at 128 nodes, 42 of 399 at 256. Properties 1 to 4 are tested without them.

## Tests

- Linear probability model: kept ~ brief + rank in the prompt (and its square) + themes + properties 1 to 4 together.
  Rank of theme comes with rank in the prompt, since blocks are ordered by theme.
- Relations that share an entity are not independent: standard errors are clustered on both ends (dyadic).
- Connectors against the other relations: same model, one property.
- **Decision rule.** Main size 256 nodes, five tests, threshold 0.01. A property counts if it passes at 256, has the same
  sign at 128, and the same sign with the text measure. Anything else is reported as not shown.
- Checks: each property alone; without the largest hub; published briefs.

## Does it matter? Criteria

- **Trust:** the loss is worse if corroborated relations are lost as often as the others.
- **Structure:** share of lost relations whose ends are still joined within two steps by the kept relations,
  against random losses of the same number in the same theme and third of the prompt. Below the control is worse
  than chance, above is better.
- **Silence:** share of lost relations whose two ends are both named in the brief (the reader sees both and is not told
  of the link), and whether the brief says that it leaves relations out.
- **Repeatability:** spread of keep rates across relations against a simulation where only brief, position and theme
  matter. Share of relations lost in all 18 briefs. A systematic loss cannot be repaired by asking again.

## Prediction for the smaller model

Added after the results on `gpt-6.1-terra` and before any brief of the smaller model was available here. On those briefs,
at 256 nodes: corroborated relations are kept more, artificial connectors are kept less, and the spread of keep rates
exceeds the simulation. Same model, same thresholds, `python omissions/omissions.py order_luna_`.
