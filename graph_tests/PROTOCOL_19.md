# Protocol of the nineteenth round: eight other graphs

Written before any call. Tests V and W found one combination where a written text beats lists: the program's groups, written up by `qwen4-35b`. It was found on two graphs, after looking at four writers. Does it hold on graphs not used so far for this?

## Test X (`more_graphs.py`)

- **Eight graphs:** the four other Kinship relations, FB15k-237 samples 2 and 3, and UMLS relations 0 and 2. Chosen before any call, for their type and size. Invented names.
- 8 repetitions each. Length: 42 % of the words of the full list by hub, at least 200, as in test V. Writer `qwen4-35b`: condensed first, and paper's prompt. Reader: `deepseek-4-1-flash` without reasoning, mean of 3 readings. Same questions as test V.
- Compared, at the length of each condensed-first text: grouped list, list by hub, program's text. For the paper's prompt: grouped list.
- **The unit is the graph** (n = 8): mean over repetitions, then sign-flip over graphs. The smallest possible p is 0.008.
- **Main tests, *alike* and *between*, threshold 0.01:** condensed first minus grouped list; minus list by hub; minus program. With 8 graphs, the threshold is met only if all eight, or nearly, go the same way.
- **Prediction:** above the grouped list and the program's text; not shown against the list by hub.
