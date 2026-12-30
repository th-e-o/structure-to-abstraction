# Protocol of the seventh round: which regularities does a model state by itself?

Written after the results of test I with `gemma4-26b-moe`. There, one kind of public graph went the other way: single relations of Freebase, where one node is linked to almost all others. The paper's prompt then scored 0.73 to 1.00, above every list.
So the model does generalise when the regularity is a hub ("everything is linked to X"). This test checks it on planted graphs.

## Test M: hubs, communities, linked groups (`kinds.py`)

- 64 nodes, invented names, 10 % of relations moved at random, 10 new graphs (30 to 39) per kind, 200 words:
  **hubs** (8 nodes linked to all the 56 others, 448 relations); **communities** (4 groups of 16, all linked inside, 480); **linked groups** (as in test E, 512: groups are linked to other groups and not inside).
- Texts: paper's prompt, guided prompt, hub list, exact program. Same reader questions. Both free models.
- **Main test, threshold 0.01:** paper's prompt, hubs minus linked groups. **Second:** hubs minus communities. **Prediction:** hubs well above, the two others near 0.5.
- Kinds differ in how easy the questions are. The exact program's text gives the reachable level for each, so the share of the way from 0.5 to that level is reported too.
