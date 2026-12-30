# Protocol of the twenty-sixth round: one question at a time, and a second reader

Written before any call. Test AD kept the links of all the nodes named in a questionnaire of 72 cases, about half of the largest graphs. In practice one asks one question. Then the program can keep two to eight nodes.

## Test AE (`one_question.py`)

- Same ten graphs at 3,200 links, same names, two repetitions and questions as tests AC and AD.
- **New way of working:** one call per case, with only the lines (node and all its neighbours) of the nodes in that case. Cases: nodes with the same neighbours (two nodes), linked sets (eight nodes). Central nodes are left out, because one node's line does not say how the others compare.
- **Readers, both without reasoning:** `deepseek-4-1-flash`, and `gemma4-26b-moe` as second reader. The second reader also reads the four texts of tests AC and AD: whole graph with neighbours, whole graph in random order, summary, selection for the whole questionnaire.
- **Score:** mean of the two kinds. One answer per case; to be fair, the texts read three times by `deepseek-4-1-flash` are scored one answer at a time and averaged.
- Unit: the graph, two repetitions averaged. Exact sign-flip test, ten graphs, threshold 0.01.
- **Main tests:** for each reader, one question at a time minus the whole graph with neighbours.
- **Replication on `gemma4-26b-moe`:** whole graph with neighbours minus summary; neighbours minus random order.
- Secondary: one at a time minus selection for the questionnaire; each kind.
- **Prediction:** one question at a time wins for both readers; both replications hold.
- The answers can be computed exactly by a program from the same links. The test is about what a model gets from a text, not about the best way to answer these questions.

## Change made before any answer of the second reader

`gemma4-26b-moe` did not answer on the service that day, not even a one-word request. The second reader is `qwen3-8-27b` without reasoning, one answer per text. It did not write the summaries. The tests and the threshold do not change.
