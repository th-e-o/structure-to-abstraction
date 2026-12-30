# Protocol of the fifteenth round: overall questions on the paper's graph

Written before any call, after seeing test T. Questions about single links suit lists. Does the synthesis catch up when the questions are about the whole graph?

## Test U (`overall.py`)

- Texts of test T, already written: 10 syntheses by each of four writers (invented names, paper's prompt), the grouped and random lists of the same length. Also no text. Reader `qwen4-35b`.
- Three kinds of questions, answers computed from the graph:
  - **Central nodes:** 40 nodes, 20 of the 20 most linked and 20 drawn from the others that have at least 2 links. Is this node among the 20 most linked?
  - **Groups:** groups found by a standard program (Louvain, seed 0, undirected). 40 pairs that are not directly linked, 20 in the same group and 20 in different groups, the second node matched on degree. Are they in the same group?
  - **Links between groups:** every pair of groups of at least 5 nodes, at most 40 pairs, each group shown by its 5 most linked nodes. Do these two groups have more links between them than most pairs of groups (above the median)?
- Score of each kind = how often a true case is ranked above a false one (AUC). **Overall score = mean of the three.**
- **Main test, per writer, threshold 0.01, sign-flip over 10 repetitions:** overall score, synthesis minus grouped list. Secondary: each kind; minus random list; minus no text.
- **Prediction:** the grouped list stays ahead for the four writers, by less than on single links (0.15 to 0.22).
- The graph has 247 linked nodes and 7 groups of at least 5 nodes, so 21 pairs of groups, the same in every repetition.
- Groups are those of a program, not themes a person would name. The narrative and the readability of the text are not measured.
