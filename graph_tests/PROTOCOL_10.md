# Protocol of the tenth round: on news, does the brief follow the graph or the names?

Written after tests L and N. If writers group by name against the links on planted graphs, they may do the same on news: state links that are plausible in the world but absent from the graph.

## Test P (`names_news.py`, no reader)

- 256-node news graph, paper's prompt, 1,000 words, 10 briefs per writer (`qwen4-35b`, `deepseek`, `mistral`, `gemma4-26b`). Same structure, but the labels are dealt at random among the nodes (a new deal per brief). So the graph given to the model says, for
  instance, that "wildberries" influences "bank of japan".
- Pairs named in one sentence (strict definition, synonyms merged) are compared with two graphs: the one **given**, and the **original** one, which the model never sees. Pairs linked in both are left out.
- **Leak** = share of the original graph's links found in the brief, minus the share for the links of 200 other random deals of the same labels (what chance co-naming gives). Main test per writer: leak above 0, sign-flip over 10 briefs, threshold 0.01.
- Reported beside it: the share of the given links found, with true and with shuffled labels (does nonsense cost fidelity?).
- **Prediction:** a leak above 0, but small next to the given links.
