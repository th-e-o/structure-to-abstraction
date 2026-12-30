# Protocol of the twenty-second round: does the layout of the links change the summary?

Written before any call. Test Z showed that a fast reader draws more from a graph when each node comes with all its neighbours. The paper gives its writer the links one per line. Would the summary itself be better with the other layout?

## Test AA (`layout_summary.py`)

- The ten graphs of test Z, invented names. Paper's prompt, 600 words asked, texts cut at 600.
- **Two layouts of the same links:** one link per line in random order (as in the paper), or each node with all its neighbours, nodes in random order.
- **Writers:** `deepseek-4-1-flash` without reasoning, `gemma4-26b`, `qwen4-35b` with low effort. 3 repetitions each, with new names and orders.
- Reader: `deepseek-4-1-flash` without reasoning, mean of 3 readings, questions of test V.
- Unit: the graph (n = 10), sign-flip, threshold 0.01.
- **Main test, per writer:** reader's overall score (mean of the three kinds), neighbours minus one per line.
- Secondary: links stated (both names in one sentence), share of the pairs named in one sentence that are true links, length.
- **Prediction:** a gain for the two writers that do not reason, not shown for `qwen4-35b`.

## Replication, fixed after the results above were seen

The prediction failed: no gain shown for the two writers that do not reason, and for `qwen4-35b` a gain just short of the threshold (+0.05, 8 graphs of 10, p = 0.014), with more links stated (+11 points, p = 0.0098). To settle it: `qwen4-35b` only, **the eight graphs of test X**, not used here yet, 4 repetitions, everything else unchanged.

- **Main test:** reader's overall score, neighbours minus one per line, n = 8 graphs, threshold 0.01. Second test, same threshold: links stated.
- **Prediction:** both positive.

## Comparison with lists, fixed after the replication and before its calls

The replication confirmed the gain (+0.09, 8 graphs of 8, p = 0.008). Do these better summaries, still written with the paper's prompt, beat a list? For each summary of the replication written from the neighbours layout: a grouped list and a list by hub of the same length, same reader and questions. Unit: the graph (n = 8), overall score, threshold 0.01.

- **Prediction:** above the list by hub, which hides central nodes; not shown against the grouped list.
