# Protocol of a control for test V

Written after three of the four writers of test V were read, before any call of the control. On FB15k-237, condensed first beat the list by hub for `qwen4-35b` (+0.14), mostly on central nodes (+0.30). Two flaws appeared:

1. **The list by hub is a weak opponent on central nodes.** It writes all the links of the first hubs, then stops, so the other hubs look poorly linked: it scores 0.69 to 0.76, below the 0.87 of no text.
2. **The questions leak.** Names of central nodes come back in the other lists of the same questionnaire, so no text already gives 0.87 on central nodes.

## Test V2 (`structured_check.py`)

- FB15k-237, same names, questions, reader and 20 repetitions. New opponent, as in test T: a **grouped list**, that is links drawn at random, put under their most linked node, cut to the length of each condensed-first synthesis.
- **Main test, per writer, threshold 0.01:** condensed first minus grouped list on the mean of *alike* and *between* only, which leaves out the leaking questions. Secondary: the overall score; the exact program minus condensed first.
- **Prediction:** the advantage remains for `qwen4-35b` and is not shown for the others.
