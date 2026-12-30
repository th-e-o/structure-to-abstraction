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
