# How can a program find the right topics before the brief is written?

`../topics/` showed that most changes are lost there: 63 % of the changes noted by the editors of Wikinews matched no topic on the list. Written before Global Voices categories were scored in any way (only their number per
window was counted, to know whether a test was possible).

## Tried on Wikinews, all windows, already used before

A method gives candidate topics (sets of articles). The rest is unchanged: count per period, `mixed` ranking, 20 topics kept, a change is found if a kept topic shares 0.3 of its articles (Jaccard) and has the same direction.

| Candidates | weekly recall / precision | two-weekly |
|---|---|---|
| proper names | .45 / .46 | .44 / .54 |
| names + topics coded by a small model | .62 / .46 | .45 / .54 |
| categories copied from the 20 nearest articles of the past | .43 / .41 | .27 / .46 |
| groups of similar articles | .57 / .49 | .48 / .54 |
| **groups + names** | **.68 / .49** | **.51 / .55** |

- **Groups of similar articles:** vectors of headline and 25 words by `qwen3-embedding-8b` (first 1,024 values), centred on the window, average-linkage hierarchical clustering on cosine distance. Every group of 5 articles or more, at every
  level, up to 60 % of the window, is a candidate. No archive, no name, no period is used to build them.
- Copying the past filing of the editors, which looked promising, does worse than names alone.
- Other linkages (complete, Ward), no centring and a cap of 25 % were compared on the same windows. They change the figures by up to .15 either way; the setting with the best mean was kept, so these figures are optimistic.

## Test on Global Voices, run once

- Reference: the categories given by the editors of Global Voices (countries and themes), never used so far. Categories that name a format or a language are left out (list in `find.py`). Windows of 8 periods with at least 20 articles
  per period and at least one category that enters or leaves by the same rule.
- **Primary test:** recall of groups + names minus names alone, 20 topics, weekly windows, paired by window, threshold 0.05, two-sided. The two-weekly windows are a repeat.
- **Control:** the same groups with the articles shuffled within the window, plus names. If it does as well, the gain comes from having more candidates, not from similarity. The method is retained only if it also beats this control
  at 0.05.
- Also reported: groups alone, precision, lists of 10.
- Known limits: these categories are mostly countries, which are often written in the articles; this favours names. Two media, in English.

## Part 2: does the brief gain from it?

Written before any brief, after reading the lists made for three Wikinews windows.

- A small model (`gemma4-26b-moe`) reads up to 12 headlines of each group kept and gives it a short name, or "none" if nothing precise is shared; those groups are dropped. It sees no date. The program writes the direction and the dates.
- Conditions, same brief of 280-320 words as in `../topics/`: `articles` alone; `names`: + 20 names chosen by counting; `groups`: + the list of groups and names (at most 20 lines); `editors`: + the editors' changes.
- Weekly windows with at least one change of an editors' category and at most 1,300 articles (size of the prompt), 40 drawn at random if there are more. **Global Voices is the test.** Wikinews weekly windows are run too; their windows served to
  build the method, so they only show the size of the gain on the earlier question.
- Writer `gemma4-26b-moe`, readers `qwen4-35b-moe` and `mistral-5-nano`; then writer `deepseek-4-1-flash` on the same windows.
- **Primary test, Global Voices:** `groups` minus `articles`, share of editors' changes stated, threshold 0.025, both readers. **Second primary:** `groups` minus `names`, threshold 0.025, both readers. Also reported: false changes on stable
  categories.
- Runs whatever the result of the list test.
