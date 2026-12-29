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
