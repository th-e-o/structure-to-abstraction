# Does the rise and fall come from the graph or from the names? Protocol

Written after `calibrate.py` (published briefs only) and before any new brief.

**Question.** The share of corpus relations (G0) recovered through text rises with graph size, then falls. Is this shape still there when the names no longer say which nodes go together?

**Arms**, same 20 source graphs (1 to 4 themes, 4 to 64 nodes per theme), same edge and node order within a repetition:

- `true`: real names;
- `shuffled`: the names of the graph dealt at random over its nodes;
- `invented`: each name replaced by an invented one with as many words; themes called "invented fields".

**Pipeline.** The paper's TNL prompt (1,000 words) and extraction prompt. Writers `qwen4-35b-moe` and `mistral-5-nano`, extractor `qwen4-35b-moe`, all free, low effort. 5 repetitions: 600 briefs. A brief under 200 words or an unreadable extraction is asked again, up to 4 times, then counted as missing.

**Main measure.** Share of G0 relations whose two ends reach linked nodes of G2, going through the source graph: G0 node to G1 node with the published matching (real names, the same in all arms), then G1 node to G2 node by the name it was dealt. Free embeddings (`qwen3-embedding-8b`), cosine at least 0.75. On published briefs this gives the published peaks (32, 16, 24, 32 nodes), mean difference 0.002.

**Main tests**, per writer and arm, one value per theme count and repetition (20 values), sign-flip, threshold 0.01:

1. rise = measure at the published peak size minus measure at 4 nodes per theme;
2. fall = measure at the published peak size minus measure at 64 nodes per theme.

The shape is said to survive in an arm if both are above zero.

**Secondary:** size of the peak in each arm; share of G1 relations recovered, by size; true minus shuffled and true minus invented at 64 nodes per theme; same measure with exact names only; leak, the share of real relations of G1, not given, that the shuffled briefs assert, against 50 other deals.

**Prediction.** Rise and fall survive in both arms, for both writers: they come from coverage and from the limit on what a text holds. The levels are lower without the real names, mostly for large graphs.

**Limits known in advance.** The graphs are nested and come from one corpus, so the 20 values are not independent samples of graphs. Sources include about 42 artificial edges at 256 nodes. Shuffled names can mislead, invented names are neutral but unusual: neither is a pure removal of prior knowledge.
