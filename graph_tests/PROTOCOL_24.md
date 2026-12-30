# Protocol of the twenty-fourth round: from what size is a summary better than the whole graph?

Written before any call. Our page advises to summarize only if the whole graph does not fit. That advice rests on graphs of 44 to 256 nodes. A model may get lost in a very long list of links; a summary of fixed length then could win.

## Test AC (`growing.py`)

- **Ten graphs that grow**, each a random walk with nested sizes: about 200, 400, 800, 1,600 and 3,200 links. Four walks on Freebase (FB15k-237), four on political events (ICEWS 2014), two on WordNet (WN18RR). Names are invented. Two repetitions per graph and size (new names, orders and questions).
- **Texts given to the reader:** (1) all the links in random order; (2) every node with all its neighbours; (3) a summary of at most 600 words by `qwen4-35b`, low effort, paper's prompt, written from layout 2; (4) layout 2 cut at the length of that summary.
- **Reader:** `deepseek-4-1-flash` without reasoning, mean of three answers. Questions as in test AA, built again for each size: central nodes, nodes with the same neighbours, sets that are strongly linked.
- **Score:** mean of the three kinds. Unit: the graph, two repetitions averaged. Exact sign-flip test, ten graphs, threshold 0.01.
- **Main tests:**
  1. summary minus whole graph with neighbours, at 3,200 links;
  2. the same difference at 3,200 links minus at 200 links: does the summary catch up as the graph grows?
  3. gain from the layout (neighbours minus random order) at 3,200 links minus at 200 links.
- Checked before any call: 40 to 2,377 nodes; the whole graph takes 1,000 to 16,000 words in random order, 560 to 15,900 with neighbours; 12 true and 12 false cases of each kind everywhere.
- Secondary: every size, each kind of question, summary minus cut list.
- **Predictions:** the whole graph stays ahead at every size (1 negative); the summary does not catch up, because its length is fixed while the graph grows (2 not positive); the layout matters more in large graphs (3 positive).
- A text that is missing after six attempts is reported and its graph is left out of that comparison. If a text does not fit in the reader's window, that size is reported as not feasible, not as a loss.
