# Protocol of the third round: is there anything to abstract in the graph?

Committed before any result. Rounds 1 and 2 showed that synthesis loses to a random list of the same length on a news graph, while a logic graph can be
condensed perfectly. Two questions follow: does the news graph contain anything that *can* be condensed, and does it help when a program condenses first?

## Test D: how much can a program condense? (`condense.py`, no model)

Unit: the **name** (one node or group named once). Graphs are taken as undirected and untyped, like the news graph's "influences".

- **Plain list:** every relation, grouped by hub ("a: b, c, d"). Cost: one name per relation plus one per hub used. This already exploits hubs.
- **Condensed text:** the same, plus groups. Defining a group of s nodes costs s + 1. "Group A is linked to group B" costs one item; each exception to it costs 2.
  Nothing is lost: both texts describe the graph exactly. Groups are found by merging, two by two, the nodes that save most, and keeping the best step.
- **Saving** = 1 - condensed / plain. A graph with no regularity beyond its hubs saves nothing.
- **Control:** 20 graphs with the same degrees and links rewired at random. The saving that counts is the excess over them.
- **Graphs:** news source graphs at 32, 64, 128, 256 nodes (four themes, artificial connectors excluded) and the whole news graph. For comparison, public knowledge graphs: Kinship (family relations),
  UMLS (medicine), WN18RR (WordNet), FB15k-237 (Freebase); samples of 256 nodes by random walk (whole graph if smaller), 5 samples each. And the closure of the 274 implications of test A.
- **Planted graphs (positive control):** 64 nodes, 8 hidden groups of 8, 8 linked pairs of groups (512 relations). A share x of relations is moved to random places: x = 0, 10, 20, 40, 100 %. 10 graphs each.
- **Second measure, guessing:** hide 10 % of relations, rank them against as many absent pairs with matched degree by the number of shared neighbours weighted by rarity (Adamic-Adar), on 20 draws. AUC 0.5 = nothing to generalise from.
- **Main test:** saving of the 256-node news graph minus its rewired controls, one-sided rank among 20. **Prediction, written before:** below 5 points, much less than Kinship and UMLS.
- If so, the low abstraction of the briefs is partly a property of this graph and not only of the model, and the paper's question needs graphs with regularities.

## Test E: a program condenses, then the model writes (`rules.py`, needs a model)

Planted graphs above with invented names, x = 0, 10, 20, 40, 100 %; 200 words; 10 graphs per level.

- **Texts:** paper's prompt; guided prompt; **condensed first** (guided prompt, plus the groups, rules and exceptions found by the program, without telling which is right);
  controls: random list, list grouped by hub, program's text alone, no text. All cut at the same length.
- **Reader:** as in round 1, 40 true and 40 absent pairs, both of matched degree; AUC. Names are invented, so no text means 0.5.
- **Main tests, threshold 0.01, sign-flip over the graphs, levels 10 to 40 % pooled:** (1) condensed first minus paper's prompt; (2) condensed first minus the program's text alone (does writing cost anything?);
  (3) paper's prompt minus the hub list.
- Models: the free ones if available, otherwise `gpt-6-luna` within what is left of the budget. A second model is a replication, reported apart.

## Test F: do the earlier results hold outside OpenAI? (free models only)

Same scripts, same questions, same thresholds: reader at 256 nodes and 1,000 words (paper's prompt minus random list), and test A (paper's prompt minus random list, invented names).
Every free model able to follow the output format on three trial calls is kept, at most three, the smallest first.
