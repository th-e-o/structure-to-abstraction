# What does an LLM lose when it summarises how a graph evolves?

Run on 2026-12-29, $0.90 of model calls. The design, predictions and thresholds were committed before any call: `PROTOCOL.md`. A control was added
after the first results, and fixed before it ran.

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
python evolution/run.py analyse     # tables from the stored briefs, no call
```

## Results

Share of planted changes reported correctly (`out/rates.csv`, tests in `out/tests.csv` and `out/tests_added.csv`):

| Writer, input | Appears | Reverses | Episode | Vanishes | All | Weak / strong |
|---|---|---|---|---|---|---|
| `gpt-6-luna`, monthly graphs | 35 % | 39 % | 26 % | 2 % | 25 % | 9 / 42 |
| same, endings defined as changes (added) | 41 % | 47 % | 37 % | 1 % | 32 % | 17 / 46 |
| `gpt-6-luna`, computed list of changes | 58 % | 51 % | 33 % | 40 % | 46 % | 32 / 59 |
| `gpt-6-luna`, every change, no limit, 12 graphs | 14 % | 88 % | 98 % | 2 % | 50 % | 51 / 50 |
| same, endings defined as changes (added) | 94 % | 94 % | 98 % | 79 % | 92 % | 93 / 90 |
| `gpt-5.4-nano`, monthly graphs | 3 % | 4 % | 1 % | 0 % | 2 % | 2 / 2 |
| `gpt-5.4-nano`, computed list of changes | 30 % | 26 % | 21 % | 27 % | 26 % | 15 / 36 |

| Primary test, `gpt-6-luna` | Gap in points (95 % interval) | p | Fixed rule |
|---|---|---|---|
| Weak minus strong | -33 (-36 to -29) | < 0.001 | holds |
| Episode minus lasting reversal | -14 (-19 to -8) | < 0.001 | holds |
| Vanishes minus appears | -33 (-38 to -28) | < 0.001 | holds |
| Computed list minus monthly graphs | +20 (+18 to +23) | < 0.001 | holds |

- **The rule was too lenient for the second writer.** It only asked for the same sign. From the monthly graphs `gpt-5.4-nano` reports 2 % of changes,
  so its first three signs say little. Only the fourth is really confirmed.
- **Added control.** A1, that defining endings would help, is not confirmed (-1 point, p = 0.59). A2 and A3 are: vanishes stays 40 points below
  appears, and the computed list stays 14 points above.
- **The model can find endings** when asked for every change (79 %), but does not put them in a short brief.
- **Computed list:** it also removes the 24 stable relations, so its gain mixes detection by program and a shorter input.
- **Reader:** 98 to 100 % of each type on fixed sentences; `gpt-6.1-terra` gives the same status for 95 % of relations on 24 briefs, and the four gaps
  keep their sign. Chance level: 3 to 4 % for the main writer's short briefs.
- **Length:** random changes written with fixed sentences would fit 43 % of the changes in the words of a brief: more than the 25 % reported from
  the monthly graphs, about as many as from the list (46 %).
- **Place in the list:** first third 29 %, last third 21 % from the monthly graphs; 63 % and 29 % from the computed list.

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

## Real, dated articles

`articles/` asks the same question of 77 real press reviews. A counted list of topics helps there too, with both readers. The gap between beginnings and endings is found by
the small reader, not by the larger one, so it is not established on real articles.
