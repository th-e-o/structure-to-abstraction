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

## Part 2: does the chosen list make the brief better?

Written before any model call. Only free models, not from OpenAI; the names are recorded with the results.

- 18 two-weekly windows with at least one reference change (134 changes). The writer receives **all** the articles of the window, headline and 25 words, and writes 280-320 words.
- Conditions: `articles` (nothing added), `random` (10 names drawn at random, counted the same way), `auto` (the 10 topics of `mixed`), `editors` (up to 10 reference changes: an upper
  bound). Lists have the same format.
- Two readers from different model families say, for each category, whether the brief mentions it and says that it enters or leaves. Up to 8 categories without a clear entry or exit are
  included: the brief should not say that they enter or leave.
- **Primary tests**, share of reference changes stated: `auto` minus `articles` and `auto` minus `random`, paired by window, threshold 0.025, **with both readers**. If the
  readers differ, the result is reported as not established.
- If the service cannot take the longest prompts (about 60,000 tokens), windows that fail are left out in all conditions and counted.

## Part 3: does the first subject of a real press review survive better?

Repeats the prompt-order test of `../../exploration/` on real articles.

- 24 reviews: 4 subjects of 6 articles each, no article naming two of the subjects, no article used twice. Four orders of the subjects, each in each place once: 96 briefs of 130-160 words.
- Two readers say for each article whether the brief reports its specific news, in an order unrelated to the prompt.
- **Primary test:** first place minus the mean of the others, by review, threshold 0.025, with both readers. Prediction: positive. Last place: secondary.

## Part 4: earlier comparisons on a free model

Same code, prompts and tests as `../run.py` (`snapshots` and `log`) and `../articles/run_articles.py` (`articles` and `log`), with a free writer and two free readers. A result of the first study
is said to hold there if it passes the original threshold with both readers.

## Models, fixed after an access check and before any brief

A check with a meaningless text (64,000 tokens accepted) showed which free models answer. Writer: `gemma4-26b-moe`. Readers: `qwen4-35b-moe` and `mistral-5-nano`, so that no model reads its
own family. If time allows, everything is repeated with the writer `deepseek-4-1-flash` and the same readers; that repeat has its own tests and does not replace the first.

After a trial of 2 windows and 2 reviews, one change: the readers think before answering and some ran out of room, so the maximum answer length goes from 6,000 to 20,000 tokens.
Prompts, measures and tests are unchanged.

## Part 5: topics coded by a small model, counted by a program

Why: after part 2, a breakdown of its 134 changes showed that half of them match no proper name in the articles at all ("Software", "Ohio" filed by an editor and not written), and
that when a change is in the automatic list the brief states it much more often. The weak link is the coding of the articles, not the counting. This part was designed after that result.

- `gemma4-26b-moe` reads each article alone in groups of 20 taken at random over the whole period, headline and 25 words, and gives 3 to 6 topics, as an editor would file them. It never sees the dates, the
  categories or the windows. The topics then replace the names in `choose.py`; merging, counting and the `mixed` ranking stay the same.
- The prompt and small choices (topics alone, or topics and names together) are settled on the windows before 2008. Then the windows from 2008 are used, knowing that they already served in part 1.
- **Primary test:** recall of `mixed` with coded topics minus `mixed` with names, 14-day windows from 2008, threshold 0.05, two-sided. The 7-day windows are a repeat.
- If it holds, the brief of part 2 is written again with this list, with the same readers. Test there: coded list minus no list, and coded list minus the list of names, threshold 0.025 each, both readers.
- Limit known beforehand: the model may have seen Wikinews and its categories in its training.

### Settled on the windows before 2008, before coding the later ones

- Coded topics alone do not beat the names (recall .29 against .30 two-weekly, .45 against .46 weekly). Topics and names **together** do a little better (.35 and .55). A list of 20 finds more
  than a list of 10 at almost the same precision (together: .46 and .64). Kept: together, 20 lines.
- Primary test on the windows from 2008, two-weekly, threshold 0.05: together minus names, both with 20 lines. Also reported: the same with 10 lines, and the weekly repeat.
- For the brief: together with 20 lines, names with 20 lines, and no list. This runs whatever the result of the test above, because the longer list alone may matter.

### Result on the windows from 2008

The primary test does not hold: together minus names, 20 lines, two-weekly, is -5.5 points (p = 0.69); weekly +23.9 (p = 0.13). The brief is written as planned.

### Part 5, result of the brief

Coded list of 20 minus no list holds with both readers; coded list minus list of names does not. The same briefs of part 2 were read a second time in this run with the topics in another order (the order
of the categories depended on the Python process; now fixed). Both readings give the same verdict on part 2: not established.

### Part 4b: the disputed gap, read by two more models

Written after the rerun of part 4 found the endings gap with both free readers, and before this reading. In `../articles/`, the brief by `gpt-6-luna` showed this gap with one reader and not with the
other. The same 154 stored briefs (`articles` condition) are now read by `qwen4-35b-moe` and `mistral-5-nano`. If both find leaves minus enters below zero at 0.025, the gap will be described as found by
three readers of four, with the fourth named; if one or none does, it stays "not established" for that writer.

Result of part 4b: `qwen4-35b-moe` finds the gap (-25 points, p < 0.001), `mistral-5-nano` does not at the threshold (-12, p = 0.08). By the rule above it stays "not established" for `gpt-6-luna`. The
four readers agree on endings (32 to 42 % stated) and disagree on beginnings (35 to 72 %).

### Repeat with the second writer

`deepseek-4-1-flash` writes the briefs of parts 2, 3 and 5, same readers, stored in `out/deepseek/`. Tests to repeat, threshold 0.025, both readers: coded list of 20 minus no list; first subject minus
the others. The endings gap of part 4 is not repeated with it, to spare the shared service.

## Part 6: the model names the topics, a program dates them, judged by the editors

Written before its calls. `../memory/` finds that this division of work helps, but its events were found by counting names, which favours the method. Here the reference is the editors' categories, as in part 2.

- `named`: the writer first reads the whole review and names 30 topics whose presence changes; a program looks each name up in the same articles, counts it per period, and keeps at most 20 lines, clear entries and
  exits first. The brief is then written as in part 2 with this list. Nothing is tuned.
- **Primary test:** `named` minus `articles`, threshold 0.05, both readers, writer `gemma4-26b-moe`. Also reported: `named` minus `coded20` and minus `auto`, and the second writer `deepseek-4-1-flash`.
- The other conditions are read again because the order of the topics is now fixed; results are stored in `out/part6/`.

## Part 7: does the gain of part 6 hold with more data, and why is it small?

Written before its calls. Part 6 stated 19 to 22 % of the editors' changes against 9 % and just missed its rule.

- **More data:** the same test on all the weekly windows (8 x 7 days, before and after 2008) with at least one reference change. They cover partly the same months as the two-weekly windows, so they are other changes, not an
  independent sample. Conditions `articles`, `named` and `editors`, writer `gemma4-26b-moe`, same two readers, same prompts with the length of a period changed. **Primary test:** `named` minus `articles`, threshold 0.05, both readers.
- **Why** (no call, on part 6, descriptive): each change is sorted by whether its category is matched by a topic of the list (article overlap of 0.3 or more), with the right direction, with another one, or not at all, and by
  whether the articles contain the name of the category.

Result of part 7: **holds** for `gemma4-26b-moe` on 26 weekly windows and 101 changes (+8 points, p = 0.006, and +14, p = 0.002). The second writer of part 6, `deepseek-4-1-flash`, is now run on the same weekly windows with
the same test (`articles`, `named`; same threshold), written before its calls.

Result with `deepseek-4-1-flash`: **not established** (+9 points, p = 0.07, and +4, p = 0.22). A first run was discarded because of a fault of ours: the limit on naming answers cut this model, which thinks first, and left its lists empty.
