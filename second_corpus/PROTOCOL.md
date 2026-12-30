# A second news corpus, and one measure for all writers. Protocol

Written after looking at the structure of the new graph, before any brief on it and before any new score.

**Questions.** (1) With one extractor and one measure for every writer, does the size of the fall still depend on the writer on the paper's corpus? (2) Do the rise, the fall, and the loss of source relations appear on another news corpus?

**Second corpus.** ICEWS 2014 (`huggingface.co/datasets/linxy/ICEWS14`, training part): events between political actors, coded from news by a program, not by an LLM. Two actors are linked in G0 if they interact in at least 4 different months: 995 nodes and 1,609 links, close to the 977 nodes of the paper's G0. Themes: the four largest communities (Louvain, seed 0), largest first. Source graph: the 4, 8, 16, 32 or 64 most linked nodes of 1 to 4 themes, with all their G0 links. No artificial edge is added. Differences from the paper: G1 is a part of G0, themes come from the links, links have no direction.

**Briefs.** The paper's prompt, 1,000 words; the relation is written "interacts with" for the second corpus. Theme names there are written by hand from the most linked actors: East Asia, Nigeria, India, Iran and Europe. The fourth community has only 62 actors, so the largest graph has 254 nodes. Writers: `qwen4-35b-moe`, `mistral-5-nano`, `gemma4-26b-moe`, `deepseek-4-1-flash`, 3 repetitions of the 20 sizes on each corpus. On the paper's corpus, briefs that exist are used again: repetitions 0 to 2 of `names_control/`, the published ones (`gpt-5-mini`) and those of `gpt-6.1-terra`.

**One measure.** Every brief is read by the same extractor (`qwen4-35b-moe`), names are matched with the same embeddings and threshold as in `names_control/` (0.75), and G0 is reached through G1. Control for the second corpus: texts that list every link, four themes, one per size. If less than 80 % of the links come back at any size, the measure is judged unfit there.

**Tests**, per writer and corpus, 12 values (4 theme counts, 3 repetitions), exact sign-flip, threshold 0.01. The middle size (16 nodes per theme) is the reference on both corpora, so that no peak is chosen from the data:

1. rise = recovery of G0 at 16 minus at 4 nodes per theme;
2. fall = recovery of G0 at 16 minus at 64;
3. survival = share of G1 relations recovered at 16 minus at 64.

**Predictions.** Rise: all writers, both corpora. Survival falls: all writers, both corpora. Fall of G0 recovery: shown for `gpt-5-mini`, `mistral-5-nano` and `gemma4-26b-moe`, not for `qwen4-35b-moe`, `deepseek-4-1-flash` and `gpt-6.1-terra`, and the same four free writers split the same way on the second corpus.

**Limits known in advance.** The extractor is also one of the writers. Sizes are nested. Two corpora are not a sample of corpora. The second one is a graph of interactions, denser among its central nodes.
