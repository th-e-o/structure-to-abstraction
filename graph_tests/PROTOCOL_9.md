# Protocol of the ninth round: does a program protect against false groups?

Written after tests L and N1: writers group nodes by familiar category even when links say nothing of the kind.

## Test O (`meaning.py program MODEL`)

Same graphs and names as test L (aligned and shuffled), 200 words, writer and reader `qwen4-35b-moe`. Two more texts: the exact program's list alone, and **condensed first** (guided prompt plus that list, as in test E).

- **Main, threshold 0.01, levels pooled:** in the shuffled version, condensed first minus guided prompt. **Second:** condensed first, aligned minus shuffled (does the pull of names remain?).
- Also counted, as in `false_groups.py`: categories grouped per brief in the shuffled version, condensed first against guided.
- **Prediction:** the program raises the shuffled score, and briefs group by category less, without going to zero.
