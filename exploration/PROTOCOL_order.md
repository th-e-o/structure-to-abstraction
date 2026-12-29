# Protocol: does order in the prompt decide what a brief keeps?

Written and committed before any call.

- Graphs: TNL, 4 themes, N = 128 and 256. Paper's prompt, `gpt-6.1-terra`, effort low, same extraction and matching
  as `reproduction/rerun_tnl.py`. Duplicate G1 labels are merged.
- **Blocks:** nodes and edges grouped by theme. Four theme orders forming a balanced Latin square, so each theme
  takes each position once. Three shuffles inside blocks: 12 briefs per size. A cross-theme edge sits in the block of
  whichever of its themes comes first. The sentence naming the themes follows the same order.
- **Mixed:** nodes and edges fully shuffled, 6 briefs per size.
- Primary measure: share of within-theme source edges found in G2, by position of the theme.
- Primary contrast, per size: first position minus the mean of the other three, after subtracting theme means. P-value:
  position orders permuted between briefs (10,000 draws). Two sizes tested, so the threshold is 0.025.
- Secondary: last position minus the others; range of theme means (topic effect); recall by third of the edge list in
  the mixed condition; total recall, blocks against mixed.
- Spending stops before $2.

## Second model

Added on 2026-12-29, after the first result and before any call to this model.

- Same 36 prompts (same orders and shuffles), measures and tests. Only the model that writes the brief changes:
  `gpt-6-luna`, effort low, OpenAI's small model of the same family. The extractor stays `gpt-6.1-terra`.
- Prediction: the first position keeps more, the last position less, at both sizes.
- Comparison of models: difference between the two first-position contrasts, and between the two last-position
  contrasts, with 95 % intervals from resampling briefs. Not significant means not shown, not equal.
- The text check (pairs named in one sentence) and the merge check are repeated.
- Spending in this run, writer and extractor together, stops before $2.
