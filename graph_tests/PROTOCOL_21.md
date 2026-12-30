# Protocol of the twenty-first round: does sorting the links help?

Written before any call. In test Y, a fast reader given every link did better when they were sorted by hub than in random order (+0.19 on overall questions about neighbours and sets). That comparison was added after the results, on eight graphs. Here it is planned, on graphs not used in test Y.

## Test Z (`sorting.py`)

- **Ten graphs:** the paper's news graph (216 nodes once connectors are left out), two samples of political events of 2014, FB15k-237 samples 0, 1 and 4, WN18RR samples 0 and 2, UMLS relation 1, Kinship relation 1. Invented names, no direction. Questions of test V.
- Every text holds **all the links**, in one of four orders:
  1. random order;
  2. list by hub: each link once, under one of its two nodes;
  3. **full neighbour list:** each node with all its neighbours, so each link twice;
  4. random links grouped by their first node, in random order of nodes: each link once.
- Readers: `deepseek-4-1-flash` without reasoning (6 repetitions, mean of 3 readings); `qwen4-35b`, low effort (2 repetitions).
- Unit: the graph (n = 10), sign-flip, threshold 0.01.
- **Main tests, fast reader:** (1) list by hub minus random order, *alike* and *between*; (2) full neighbour list minus random order, the three kinds together.
- Secondary: the same with the reader that reasons; (3) against (2).
- **Prediction:** both positive with the fast reader. The full list keeps central nodes readable, where the list by hub hides them. The gain is smaller with a reader that reasons.
