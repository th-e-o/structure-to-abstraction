# Protocol of the twentieth round: a summary, or the whole graph?

Written after test X, before any call. All tests so far compare texts of the same length. But a reader could be given the whole graph. If a fast reader answers overall questions better from a summary than from the complete graph, then the summary does part of the work for it, and that would be a use of condensing that a list cannot have.

## Test Y (`whole_graph.py`)

- The eight graphs, 8 repetitions, names, questions and reader (`deepseek-4-1-flash` without reasoning, mean of 3 readings) of test X.
- New texts: **the whole graph**, as links in random order, and as the complete list by hub. Compared with the condensed-first texts of `qwen4-35b` already read (42 % of the length of the complete list).
- Unit: the graph (n = 8), sign-flip, threshold 0.01, *alike* and *between*.
- **Main test:** condensed first minus whole graph in random order. Secondary: minus the complete list by hub.
- **Prediction:** the summary is above the links in random order, and below or level with the complete list by hub.
