# Protocol: do briefs keep the direction of relations, and the shape of the graph?

Written and committed before computing any of these measures. Already known when writing: the published scores ignore direction
(edges are unordered pairs), the results in `exploration/` and `omissions/`, and the list of relation wordings in the
re-extracted triples (about 60 % "influences", most others "linked to" or "connected to"). No API call.

## Data

- 36 briefs of the prompt-order test by `gpt-6.1-terra` and 36 by `gpt-6-luna` (128 and 256 nodes, 18 briefs per size and model).
- `reproduction/out_rerun/graphs.json`: paper's prompt and exhaustive prompts on 4 themes from 16 to 256 nodes, and the `template`
  condition (one plain sentence per edge), which gives the error of the extractor alone.
- Every prompt gave each relation once, as "A --influences--> B". The explorer lost the original directions, so the arrow
  follows the node numbering. It is an instruction the model was given, not a fact about the world.

## Study 1: direction

Triples are matched to source relations on normalised labels (exact string, no embedding), so some kept relations are missed.
For each source relation found in a brief:
- **same**: every triple with a directed wording has the direction of the prompt;
- **reversed**: every triple with a directed wording has the opposite direction;
- **both**: directed triples in both directions;
- **unstated**: only symmetric wordings (linked, connected, associated, tied).

Directed wordings: influence, affect, feed, shape, drive, lead to. Anything else is symmetric or unclassified, reported apart.

Predictions at 256 nodes, both models: (a) more than a quarter of found relations are unstated; (b) among directed ones, reversal
exceeds the `template` rate. Thresholds: interval over briefs (bootstrap) entirely above 25 %, and above the template rate.
Then I read 40 reversed relations drawn at random (seed 0) in their brief and say whether the text or the extractor reversed them.

## Study 2: shape

If large briefs move to a higher level instead of merely losing relations, the kept relations should preserve the overall shape
of the graph better than a random loss of the same size. Measures, on the source nodes, kept relations as in the order test:
1. **Hubs**: share of the 10 best connected source nodes that are among the 10 best connected in the kept graph.
2. **Importance**: Spearman correlation of node degree, source against kept, all nodes.
3. **Blocks**: groups found by Louvain on the source graph (seed 0); correlation between the number of relations for each pair of
   groups, within groups included, source against kept.
4. **Groups**: adjusted Rand index between source groups and Louvain groups of the kept graph (mean over 5 seeds), isolated nodes
   counted as their own group.

Controls, 200 draws each per brief: same number of relations drawn (i) uniformly, (ii) within the same theme pair and third of the prompt.
Quantity: brief minus mean of control (i), averaged over briefs. **Decision:** shape is better preserved than chance if at least three of the four
differences are positive at 256 nodes, with p < 0.01 (sign-flip over briefs), in both models. Worse than chance if at least three are
negative under the same rule. Otherwise: not shown. Repeated without the inferred artificial connectors.
