# Protocol of the sixteenth round: overall questions on real graphs with much to condense

Written before any call. On the paper's graph, which holds little regularity, a synthesis nearly catches up with a list on overall questions but is never shown to be better (test U). Is it better when the graph has much to condense?

## Test V (`structured.py`)

- **Two public graphs**, picked for what a program saves on them beyond a rewired graph (test D): Kinship, second largest relation (104 nodes, 754 links, 30 points saved) and a sample of FB15k-237 (256 nodes, 1,158 links, 20 points). Invented one-word names, drawn again for each of **20 repetitions**. No type, no direction.
- **Length:** 400 words for Kinship, 600 for FB15k-237, under half of the full list by hub (950 and 1,354 words).
- **Written texts:** paper's prompt; condensed first (guided prompt plus the program's exact list). Writers `qwen4-35b`, `gemma4-26b`, `deepseek-4-1-flash`, `mistral-5-nano`. Cut at the length asked.
- **Compared with** the list by hub **cut to the length of each synthesis**. Also the exact program cut at the length asked, and no text. Reader `qwen4-35b`.
- **Three kinds of overall questions,** 24 cases each, 12 true, none taken from the program's groups:
  - *Central:* is this node among the 12 most linked?
  - *Alike:* are these two nodes linked to mostly the same nodes? True = overlap of neighbours in the top tenth of all pairs; false = same first node, a second node of closest degree, overlap at or below the median.
  - *Between:* two sets of 5 nodes (a node and the 4 most like it): are they densely linked to each other? True = top tenth of densities; false = at or below the median, closest mean degree.
- Overall score = mean of the three AUCs.
- **Main tests, per graph and writer, threshold 0.01, sign-flip over 20 repetitions:** condensed first minus list by hub of the same length; paper's prompt minus list by hub of the same length.
- **Prediction:** condensed first beats the list on both graphs for `qwen4-35b` and `deepseek-4-1-flash`; the paper's prompt beats it nowhere.
