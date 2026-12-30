# Protocol of the thirteenth round: the denser news graph with invented names

Written before any call, after seeing test R. In test R, names alone gave the reader 0.66 to 0.73, which leaves little room for any text. Here the same graphs get invented names.

## Test S (`dense_news.py ... invented`)

- Same graphs, orders, question sets, writers and reader as test R; each actor gets an invented one-word name, drawn again for each sample. The prompts speak of objects, not of political actors.
- 1,000 words. Computed: no text, list by hub, exact program. Written: paper's prompt, condensed first. One-word names leave room for more links than real names, so scores are compared within this test, not with test R.
- **Main tests, per writer and graph, threshold 0.01, sign-flip over 10 samples:** (1) condensed first minus paper's prompt; (2) condensed first minus list by hub.
- **Prediction:** (1) positive for both writers on the core; (2) not shown. If (1) fails too, the lack of gain in test R does not come from what the names give away.
