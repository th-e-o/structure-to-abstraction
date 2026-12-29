# Protocol: can a program choose the topics to follow by itself?

In `../articles/`, a counted list of topics helped the brief, but we gave the names. Here nobody does. Part 1 uses no language model.

## Part 1: choosing topics by counting

- **Corpus:** all English Wikinews articles in the windows of `../articles/` (8 periods of 7 or 14 days, 4 periods of history), headline and first 25 words. No subset,
  no hand sorting. A method sees the history and the window only, never what follows.
- **Reference, independent of our counts:** the categories that Wikinews editors gave to each article. A category **enters** or **leaves** by the same counting rule as before
  (present in each of 3 to 5 periods, at least 1.5 articles per period, at most one elsewhere in the history and window). Set aside: categories about contributors or contests, and
  broad ones (more than 150 articles in the whole archive).
- **Match:** a chosen topic matches a category if their article sets in the window overlap (Jaccard) by at least 0.3.

Methods, each giving 10 topics per window. Names come from capitalised words. Names whose article sets overlap by at least 0.5 are merged.

| | Ranking |
|---|---|
| `random` | names with at least 5 articles, drawn at random (mean of 20 draws) |
| `frequent` | most articles in the window |
| `rule` | names that enter or leave by the counting rule, most articles first |
| `burst` | how much better one stretch of high presence explains the counts than a constant rate (Poisson likelihood), best first |

- **Recall:** share of reference changes matched by a chosen topic that also gives the right direction. Primary measure.
- **Precision:** share of the 10 topics that match at least one kept category, whatever its direction.
- **Split:** any setting may be adjusted on windows starting before 2008. Windows from 2008 are looked at once.
- **Primary test:** recall of `burst` minus `frequent`, and `burst` minus `rule`, from 2008, paired by window, sign-flip, threshold 0.025. Weekly and two-weekly windows cover the
  same articles, so they are tested separately on the two-weekly set and repeated on the weekly one.
- **False endings:** among topics that `rule` declares to have left when the window closes, share with at least 2 articles in the 4 following periods, by length of the silence.

## Limit known before

Editors' categories are not a list of what matters. `frequent` has no direction of its own: it receives the one of its best stretch, as `burst` does.

## Settled on the windows before 2008, before opening the others

- One method was added: `mixed`. Clear entries and exits by the counting rule first, then the strongest unfinished ones, then episodes. On the early windows it finds 30 % of
  the reference changes (two-weekly) and 46 % (weekly), against 19 and 38 % for `burst`. No threshold was changed.
- **Primary tests become** recall of `mixed` minus `frequent`, and `mixed` minus `random`, two-weekly windows from 2008, threshold 0.025. The other comparisons are descriptive. `rule` often gives
  fewer than 10 topics.
- `ceiling` takes every candidate name: no ranking can do better.
- On false endings, early windows suggest that silences under 3 periods are mostly false (about two in three return) and longer ones rarely. Prediction for the later windows: same order.
