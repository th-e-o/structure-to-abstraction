# Protocol of the fifth round: rules that tolerate exceptions

Written after tests D, G and the results of test E with `gemma4-26b-moe` (seen), before anything below. In test E, the exact program is best when few relations are moved (0.77 at 0 %) but falls to the level of a random list at
40 % (0.55): it refuses any rule with many exceptions, so it states tiny groups.

## Test J: a tolerant program (`tolerant.py`)

- **Program:** nodes are put in groups by a stochastic block model; the number of groups is the one with the shortest description in bits (partition + number of links per pair of groups + which ones). Then it says "most members of group A are linked
  to most members of group B" for every pair of groups at least twice as dense as the graph and at least 30 % full, by decreasing number of links covered. No exceptions are listed. When no group is worth its description, it gives the hub list instead (seen on one trial graph at 60 %).
- **J1, no model.** Bits saved compared with a single group, minus the mean of 20 rewired graphs, for the graphs of test D (sample 0). This answers an objection to test D: that it only sees nearly full blocks.
  **Prediction:** the news graph gains something here (its four themes), less than 10 % of its description.
- **J2, texts.** New planted graphs (10 to 19), 10, 20, 40 and 60 % moved, 200 words, invented names. Texts: exact program, tolerant program, hub list, paper's prompt, tolerant first (guided prompt plus the tolerant list). Same reader questions. Free models as before.
- **Main tests, 20 to 60 % pooled, threshold 0.01:** (1) tolerant minus exact program; (2) tolerant first minus paper's prompt; (3) tolerant program minus hub list.

## Test K: another graph made from news (`events.py`, no model)

Written before opening the data. ICEWS 2014 records dated events between political actors, coded from news reports. If the paper's graph is thin only because of how it was built (headlines of a short period, about 1,000 relations), another
news graph should show more regularity.

- Actors linked by at least one event, untyped and undirected, training part. Whole year, and one month (the first and the seventh). 5 samples of 256 actors by random walk each, as in test D.
- Same two measures: names saved by the exact program (test D) and bits saved by the block model (test J1), each minus the mean of 10 rewired graphs.
- To compare at equal density: relations of the yearly samples drawn at random down to 357, the number in the 256-node news graph.
- **Prediction:** more than 5 points of excess in bits for the year; close to zero once thinned to 357 relations. If so, what is missing is density, not something about news.

## Added to test F, after its first results

Test F gave opposite results on the news graph for the two first free models, and `cross.py` traced this to the writer: the share of links it states. Two more writers, `mistral-5-nano` and `deepseek-4-1-flash` (low effort), are added to see
whether the reader's score follows that share across writers. No threshold; descriptive.
