# Protocol of the fourth round: where could abstraction come from?

Committed before any result of these tests, and before the full results of tests E and F (seen: one trial graph per model, and the quick check of test D: the news graph saves about 3 %).
Free models only: `gemma4-26b-moe` (no reasoning) and `qwen4-35b-moe` (low effort). Threshold 0.01, sign-flip tests.

## Test G: do categories reveal a regularity that the bare graph hides? (`categories.py`)

"Countries act on commodities" cannot be seen in the graph alone: it needs to know what is a country. Each of the 256 labels of the news graph is put by a model in one of 12 fixed categories
(country or bloc; leader or official; institution; company; energy or commodity; market or asset; economic variable; military action or weapon; talks or agreement; place or infrastructure; policy, law or sanction; other event). Two models, apart.

- **Bits per relation** gained by knowing the two categories, given the degrees; minus the mean of 200 rewired graphs. Same for the four themes, and for theme x category.
- **Guessing:** 10 % of relations hidden, 200 draws; link density between categories learned on the rest, degree taken into account; AUC against absent pairs of matched degree. Compared with themes, and with shared neighbours.
- **Main test:** guessing AUC of theme x category minus themes alone, over draws, with the 200 category shuffles within theme as control (rank). **Prediction:** a small gain, below 0.05.

## Test H: told the rule, does a model find the groups? (`rules.py`, text "told")

As test E, plus one sentence in the guided prompt: the objects fall into hidden groups, the members of a group are linked to the same other groups, with some exceptions; find the groups first, then state the groups and the
links between groups. Levels 0, 10, 20, 40 %, 10 graphs. **Main:** told minus guided, levels pooled. Second: told minus condensed first (is the program needed?).

## Test I: does the graph decide whether condensing helps? (`which_graphs.py`)

- All graphs of test D with 100 to 700 relations and at most 256 nodes (sample 0; single relations included), plus the planted ones at 10 and 40 %. **Invented names everywhere**, so only structure counts. 200 words, 5 shuffles per graph.
- Texts: hub list, program, paper's prompt, condensed first. Same reader questions as test E.
- **Main:** over graphs, rank correlation between the excess saving of test D and the advantage of the program's text over the hub list. **Prediction:** strongly positive, and about zero advantage on news.
- Second: the same with condensed first minus paper's prompt.
