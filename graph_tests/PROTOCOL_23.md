# Protocol of the twenty-third round: the layout, on the paper's graph and measure

Written before any call. Test AA: with the paper's prompt, `qwen4-35b` writes a more useful summary when each node comes with all its neighbours. Does it also state more of the relations, which is what the paper counts, on the paper's own graph?

## Test AB (`layout_paper.py`)

- The paper's news graph, **real names**, sizes 32, 64, 128 and 256 nodes (59 to 399 relations), paper's prompt, 1,000 words. 10 repetitions per size and layout, same new order of nodes in both.
- **Layouts:** one relation per line in random order (the paper's), or one line per node with what it influences and what influences it. Direction is kept in both.
- Writers: `qwen4-35b` with low effort; `deepseek-4-1-flash` without reasoning.
- **Measure:** share of the relations whose two nodes are named in one sentence, synonyms merged (`strict.py`). It stands in for the paper's extraction by a model, which costs more calls. Texts are not cut; length is reported.
- **Main tests, `qwen4-35b`, threshold 0.01, sign-flip over 10 repetitions:** neighbours minus one per line, at 128 and at 256 nodes.
- Secondary: 32 and 64 nodes; `deepseek-4-1-flash`; number of relations stated; share of the pairs named together that are true relations, because naming many nodes in one sentence would raise the measure without stating anything.
- **Prediction:** a gain at 256 nodes for `qwen4-35b`, none at 32 nodes, where nearly everything fits, none for `deepseek-4-1-flash`.

## Added while the texts were being written, before any result was looked at

- **Interaction, third main test (`qwen4-35b`, threshold 0.01):** gain at 256 nodes minus gain at 64 nodes. It asks whether the layout reduces the fall in the share kept as the graph grows, or raises every size alike. We predict a larger gain at 256.
- **Second measure, closer to the paper:** relations extracted from each text by `qwen4-35b`, then matched to the source, names matched one to one. Same comparisons, reported beside the first; the first remains the main one.
