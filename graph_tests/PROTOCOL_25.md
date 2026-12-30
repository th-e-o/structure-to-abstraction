# Protocol of the twenty-fifth round: only the links that matter to the question

Written before any call. Test AC: the whole graph beats a summary, up to 3,200 links. A third option is common in practice: a program selects the links of the nodes the question names, and gives only those.

Checked before any call: the questionnaire names 40 to 240 nodes, so the selection is about half of the largest graphs in words. A real use, with one question at a time, would select far less.

## Test AD (`selected.py`)

- Same ten growing graphs, sizes, repetitions, names, questions and reader as test AC (`deepseek-4-1-flash` without reasoning, mean of three answers). The answers for the whole graph and the summary are those of test AC.
- **New texts:**
  1. *selected*: for every node named in the questionnaire, one line with all its neighbours, in the same order as in the whole graph;
  2. *selected, with counts*: the same, each line starting with the number of links of the node.
- The program sees which nodes are asked about, but not the answers. A summary written in advance cannot do that, so this compares ways of working, not equal amounts of information.
- **Score:** mean of the three kinds of questions. Unit: the graph, two repetitions averaged. Exact sign-flip test, ten graphs, threshold 0.01.
- **Main tests:** (1) selected minus whole graph with neighbours, at 3,200 links; (2) the same difference at 3,200 minus at 200 links.
- Secondary: every size, each kind, with counts minus without.
- **Predictions:** selection wins at 3,200 links; its advantage grows with size, because at 200 links the questionnaire names most nodes anyway; counts help on central nodes only, already near the ceiling.
