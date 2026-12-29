# What does an LLM lose when it summarises how a graph evolves?

**Status: design ready, no model call made yet, no result.** The design, the predictions and the thresholds are in `PROTOCOL.md`.

48 invented graphs of 64 press narratives over 8 months. In each, 40 relations change in a known way: they appear, vanish, reverse, or
reverse for two months and return. A model writes 300 words on how the narratives evolved, and we count which changes survive.

```bash
pip install -r requirements.txt
python evolution/graphs.py          # checks the graphs, no call
python evolution/run.py mock        # whole chain with a stand-in whose losses are known, no call
python evolution/run.py power       # with 48 graphs: a true gap of 10 points is seen 89 % of the time (weak against strong)
                                    # or 69 % (between two types)
python evolution/run.py estimate    # cost
python evolution/run.py run         # paid calls
```

## Related work

- [FinDKG](https://arxiv.org/abs/2407.10909) builds a dynamic graph from about 400,000 Wall Street Journal articles.
- [Miori and Petrov](https://arxiv.org/abs/2311.14419) follow weekly graphs from about 21,590 articles. GPT-3.5 summarises communities; the paper
  reports no formal evaluation of these summaries.
- [Lange et al.](https://arxiv.org/abs/2506.20269) ask a model whether 68 detected changes are narrative shifts: 57 % correct.
- [SUMIE](https://aclanthology.org/2025.coling-main.721/) scores tables of facts updated as new, repeated and conflicting paragraphs arrive.
- [Detect, Remask, Repair](https://arxiv.org/abs/2606.12807) repairs summaries made stale by an update, and scores by kind of revision.
- [Mutation analysis of code summaries](https://arxiv.org/abs/2602.17838) plants known changes in code and checks whether the summary shows them.
  Closest method, other domain.

In a short search, not a systematic review, we found no measure of which types of change disappear when a model summarises
the evolution of a graph.
