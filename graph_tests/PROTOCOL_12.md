# Protocol of the twelfth round: a denser news graph

Written before any call. Test K showed that a year of political events (ICEWS 2014) is more regular than the paper's news graph. Does condensing help there, and more than a plain list by hub?

## Test R (`dense_news.py`)

- **Year:** 10 samples of 256 actors by random walk (seeds 0 to 9), about 1,200 relations. **Core:** the 100 actors with most links, whole year; one graph, 10 orders and question sets. Real names, undirected, untyped.
- 1,000 words. Computed texts: list by hub, exact program, tolerant program (which falls back to the list by hub when it finds no groups). Written by `qwen4-35b` and by `deepseek-4-1-flash`: paper's prompt, guided prompt, condensed first (guided prompt plus the exact
  program's list), tolerant first. No text. Reader `qwen4-35b`, 40 true and 40 absent pairs of matched degree.
- **Main tests, per writer and graph, threshold 0.01, sign-flip over the 10 samples:** (1) condensed first minus paper's prompt; (2) condensed first minus list by hub; (3) paper's prompt minus list by hub.
  On the core the graph is always the same, so p speaks of variation in order and questions only.
- **Prediction:** (1) positive, (2) not shown, (3) negative. On the core, where density is highest, the tolerant program should beat the list by hub.
