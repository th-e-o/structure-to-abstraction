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

## Result on Global Voices: the gain is not repeated

Groups + names minus names: -3 points weekly (.32 against .36, p = 0.22) and +7 two-weekly (p = 0.18). Not better than shuffled groups weekly (p = 0.98). **The primary test fails.** Articles about one country cover very different matters,
so similarity does not bring them together, and that is how these editors file.

## Part 3: a grid given beforehand

Written after that result and before any call. The right topics depend on who files: events and places at Wikinews, countries and themes at Global Voices. So nobody can guess them from the articles alone, but a reader can say once what they
follow. Here the grid is given: the 299 categories of Global Voices that are neither a format nor a language, without any hint of which ones move.

- `grid`: `gemma4-26b-moe` reads the articles in groups of 40 drawn at random over all windows, headline and 25 words, and files each one under the names of the grid that apply. No date is shown. The program counts and ranks as before, 20 topics.
- `grid by word`: no model; an article is filed under a name of the grid if that name is written in it.
- Weekly windows of Global Voices (65), already used once for the test above, but with nothing tuned on them here.
- **Primary tests**, recall of the editors' changes, 20 topics, paired by window, threshold 0.025 each: `grid` minus `names`, and `grid` minus `grid by word` (is the model needed?).
- If the first holds, the brief is written as planned in part 2 on Global Voices with this list in place of the groups: `grid` minus `articles` and `grid` minus `names`, threshold 0.025, both readers.
- This measures what a program does for a reader who already knows their grid. It says nothing about topics that no grid contains.

## Results of part 3

- **List:** `grid` finds .55 of the editors' changes, `names` .36, `grid by word` .40. Both primary tests hold (+19 and +15 points, p < 0.001). Precision .80 against .69. With 10 topics: .52.
- **Brief** (40 windows, 103 changes): `grid` minus `articles` +15 points with both readers (p < 0.001 and p = 0.009), holds. `names` minus `articles` +18 and +19, also. **`grid` minus `names` fails** (-3 and -4). The better list is not
  passed on.
- After the fact: the brief names about 13 of the 20 lines. A change that is in the grid list with the right direction is stated in 35 % of cases, against 53 % when the editors' two or three changes are given alone.

## Part 4: a shorter list that the brief must state

Written before its calls, for the same 40 windows. The planned second writer had just been started on part 3; it was stopped before any result, to be used here.

- `grid10`: the first 10 lines only. `grid10_told` and `names10_told`: 10 lines, plus one sentence: "The brief must state each change of this list, by name, with its direction, and say from the articles what it was about."
- **Primary tests**, threshold 0.025 each, both readers: `grid10_told` minus `grid`, and `grid10_told` minus `names10_told` (does a better choice of topics pay once the brief follows the list?).
- False changes on stable categories are reported beside: an order to state a list also passes on its errors.
- Second writer `deepseek-4-1-flash`: `articles`, `names10_told`, `grid10_told`.

## Results of part 4, first writer

`grid10_told` states **49 %** of the editors' changes, against 3 % with the articles alone, 18 to 19 % with the 20 lines and 52 to 54 % when the editors' own changes are given. `grid10_told` minus `grid`: +28 and +27 points, p < 0.001, **holds**.
`grid10_told` minus `names10_told` (39 %): +9 points, p = 0.18, **not shown**. The order to state each line does most of the work: `grid10` without it stays at 25 %. False changes: 9 to 13 %, against 6 to 8 % with the articles alone.

Second writer, `deepseek-4-1-flash`: `grid10_told` 54 and 53 %, `names10_told` 38 %, `articles` 6 and 4 %. `grid10_told` minus `names10_told` +18 and +13 points, p ≤ 0.001, **holds** for this writer.

## Part 5: the same on Wikinews

Written before its calls. The 26 weekly windows of Wikinews of part 2, where a list of 20 lines gave 19 to 28 %. New conditions `names10_told` and `groups10_told`, writer `gemma4-26b-moe`, same readers. **Primary test:** `names10_told` minus
`names`, threshold 0.05, both readers. Also reported: `groups10_told` minus `names10_told`.

Result: **the primary test of part 5 fails** (`names10_told` minus `names` +7 points, p = 0.14, and +5, p = 0.41). `groups10_told` states 36 and 40 % of the changes, against 1 to 2 % with the articles alone; minus `names10_told` +12 (p = 0.055)
and +14 (p = 0.04), not established.

## Part 6: filing from the text of the article

Written before its calls. In part 3 the model saw the headline and about 25 words, and found 35 % of the editors' topics. Here it sees the headline and the first **150 words**, 12 articles per call instead of 40, with the same 299 topics, model and instruction. Every article of the 65 windows of Global Voices is filed again
(`grid.py code_long`). **Primary test:** recall of the editors' changes among 20 topics, long minus short filing, paired by window, threshold 0.05. Also reported: 10 topics, precision, share of the editors' topics found, share of the topics given that are theirs. An unfinished filing is scored only on windows
whose articles are at least 98 % filed, and the number of windows is given. The change of batch size and of text come together, so a gain cannot be given to one of them.

Amended after about 200 calls and before any scoring, only because the whole filing would take over two hours of a shared service: 24 windows, evenly spaced among the 65, instead of all.

## Results of part 6

24 windows, all articles filed. Recall among 20 topics: .65 from the text against .64 from headline and 25 words, +1 point, interval −8 to +13, p = 0.88. **Not shown.** With 10 topics −3 points, p = 0.76. The filing itself finds more of the editors' topics (42 % against 35 %) and is a little less exact (77 % of the topics given are theirs, against 83 %).
Precision of the list among 20 topics +5 points, p = 0.013, secondary. The interval is wide: a gain or loss of some points is not excluded. Counting forgives a partial filing, so headline and 25 words are kept for what follows, at a third of the calls.

## Part 7: a grid that does not come from the editors

Written before its calls. The grid of part 3 is the editors' own, so its gain may only say that the answer key was given. Here `gemma4-26b-moe` writes the grid in one call, from one sentence on the outlet and 400 headlines drawn at random among the articles published before the second of the 24 windows
of part 6. It never sees the editors' categories. The first grid that parses with at least 100 topics is kept, whatever it is. The same model then files the articles of the 23 later windows under it, from headline and 25 words, with the instruction of part 3 (`grid.py own`).
**Primary test:** recall among 20 topics, own grid minus `names`, 23 windows, threshold 0.05. Also reported: own grid minus the editors' grid, whose interval says how much is lost, 10 topics, precision, and the share of the editors' 299 topics whose exact name is in the own grid.

## Results of part 7

The first grid was kept: 209 topics, 177 with the exact name of an editors' topic, mostly countries. 23 windows, all articles filed. Recall among 20 topics: own grid .63, `names` .41, editors' grid .67. Own grid minus `names`: +22 points, interval +9 to +37, p = 0.003, **holds**. Own grid minus the editors' grid: −3, interval −16 to +8, p = 0.63.
Precision: .90, .72 and .79.

## Part 8: the whole chain without the editors

Written before its calls. The grid that the model wrote in part 7 is used to file all the windows of Global Voices that come after the headlines it was written from (`grid.py own_all`), then to write the brief on those of the 40 windows of part 4 that are among them. New condition `own10_told`: the 10 first lines from the model's grid, with the order to state each.
Nothing then comes from the editors except the reference. Writers `gemma4-26b-moe` and `deepseek-4-1-flash`, same readers. **Primary test:** `own10_told` minus `articles`, threshold 0.025 for each writer, both readers. Also reported: minus `names10_told` and minus `grid10_told`, false changes, and the recall of part 7 on all the later windows.
As the reference has the editors' names, a reader may miss a change stated under another name; this counts against `own10_told`.

## Results of part 8

Recall on the 62 later windows: own grid .54, `names` .37, editors' grid .56. Own grid minus `names` +16 points, p < 0.001; minus the editors' grid −3, p = 0.40.
Brief, 39 windows, 100 changes: `own10_told` 45 and 47 % (`gemma4-26b-moe`), 50 and 51 % (`deepseek-4-1-flash`), `articles` 3 to 5 %. The primary test **holds** for both writers and readers (+38 to +45, p < 0.001).
Minus `names10_told`: +5, +6, +11, +9 points, p between 0.04 and 0.40, **not established**. Minus `grid10_told`: −3 to −6, one p of four under 0.05. False changes: 9 to 12 %, against 5 to 8 % with the articles alone.

## Part 9: the model's grid on Wikinews

Written before its calls. Same method as part 7 on the other source, whose editors file by event, place and person more than by country and theme. `gemma4-26b-moe` writes a grid from one sentence on the site and 400 headlines published before the second window, then files the articles of the 25 later weekly windows under it (`grid.py wikinews`).
**Primary test:** recall among 20 topics, own grid minus `names`, threshold 0.05. Also reported: both lists of candidates together minus `names`, 10 topics, precision. We expect a smaller gain than on Global Voices, because a grid written beforehand cannot name an event that has not happened yet.

Amended before any filing was scored: `gemma4-26b-moe` stopped answering on the free service after 25 calls. The grid it had written is kept. All the articles are filed by `qwen4-35b-moe` instead, and the 25 calls are not used.

## Part 10: recent financial news, checked against GDELT

Written before its calls. Source: headlines collected every day from July 2025 to December 2026 by the public repository `dr-macro/catalyst` (Reuters, FT, WSJ and CNBC; the other feeds change size and are left out). Headlines only, and no editor filed them. The headlines are not published here, only counts.
The outside measure is **GDELT**, the share of the world's online articles that contain given phrases, day by day. It is a word search too, on full texts and thousands of outlets. It is not a human judgement, and it favours a word search.

Weeks: full ISO weeks, 300 headlines drawn at random in each, no repeated headline, published at most 7 days before their collection. The model writes a grid of 60 to 100 topics from 400 headlines of the first four weeks, each with 1 to 3 English phrases that an article on the topic contains. It files the drawn headlines of the later weeks under the names, without seeing the phrases.
For each topic, three weekly series: share of headlines filed by the model, share of headlines that contain a phrase (`word`), and GDELT for the same phrases. Topics with fewer than 50 filed headlines, or that GDELT rejects, are left out and counted.
**Primary test:** Spearman correlation with GDELT over the weeks, filed minus `word`, paired by topic, threshold 0.05. A topic whose phrases match no headline has correlation 0 for `word`. **Second test**, same threshold, reported apart: the same on changes from one block of 4 weeks to the next, which slow trends cannot explain.
Also reported: a control where the GDELT series of another topic is used, and the median correlation of each method. Writer and filer: `gemma4-26b-moe` if it answers again, else `qwen4-35b-moe`; one model for all.

Amended after reading the grid and before any filing, GDELT request or score: the names of the topics are good, but many phrases are events of August 2025 ("rigged jobs data", "circular deals") and would not measure the topic over 17 months. The names are kept. The phrases are asked again in a second call, as the usual words for the topic at any date, and that answer is kept whatever it is.

## Results of part 9

25 windows, all articles filed. Recall among 20 topics: own grid .49, `names` .45, +4 points, interval −14 to +24, p = 0.65: **the primary test fails**. Own grid and names together: .62, +17 points, p = 0.013, secondary. Precision goes down: .32 for the own grid, .38 for both, .45 for names.
As expected, a grid of countries and themes suits Global Voices better than a site that files by event. It adds something to names there, but does not replace them. The model that filed was not the same as on Global Voices.

## Part 11: are the headlines ahead of the world press?

Written before any score of part 10, while the headlines were being filed. Same topics, weeks and series as part 10.
**A topic rises** in a series in week t when its share is above the mean plus 2 standard deviations of the 8 weeks before, and it did not already rise in the 4 weeks before. The rule is the same for the headlines (filed by the model) and for GDELT. Series with fewer than 50 filed headlines are left out, as in part 10.
For each rise in GDELT, we look for the nearest rise of the same topic in the headlines, at most 4 weeks away: **before**, same week, **after**, or none. **Primary test:** share of GDELT rises with the headlines before, minus share with the headlines after, by topic, paired sign-flip, threshold 0.05. If both sources only move together, the two shares are equal.
**False alarms:** share of rises in the headlines with no rise in GDELT in the same week or the 4 weeks after. The same number is computed with the headline series shifted in a circle by a random number of weeks, 5 or more (1,000 draws): this is what chance gives. Also reported: the same for `word`.
Limits known beforehand: weeks are coarse, 300 headlines a week make small topics noisy, and GDELT counts full texts while we count headlines.
