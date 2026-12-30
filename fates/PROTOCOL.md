# Protocol: what becomes of each link, and can forgotten weak signals be told from noise?

Written on 2026-12-30 before any call and before any result. Seen beforehand: the size of the graphs, the wording of the node names and one brief, and, for part 2, how many rare links of 2014 come back later (counts only, no score). Free models only.

## Part 1. The fate of each link

**Texts.** Existing briefs, nothing new is written. Paper's corpus, four themes, 16, 32 and 64 nodes per theme (the four-theme graphs always hold the same themes), six writers, three briefs each: 54 briefs. Second corpus (political events of 2014), four themes, 16 and 64, four writers, two briefs each: 16 briefs.

**Links.** Names of the same thing are merged (`omissions/aliases.py`) and artificial connectors left out. Per graph, 90 links drawn at random (all if fewer), the same for all writers, and 15 false links: pairs of nodes of the same graph that no link joins.

**Fates**, given by a model that reads the brief and one list of 35 pairs at a time:

- A **kept**: the text links the two, in the direction given to the writer;
- B **kept, direction lost**: the text links the two without saying which acts on which;
- C **distorted**: the text links the two in the opposite direction, or denies the link;
- D **merged**: the text states the link only through a broader term or a group that stands for one or both;
- E **forgotten**: none of these, even if both are named.

Directions in the published graphs follow the order of the nodes, not the news: C says that the text departs from what the writer was given, not that it is wrong about the world. On the second corpus, links have no direction: A and B are one, C is denial only.

**Is the judge fit?** Before any brief, texts made by a program with a known fate for each link (10 texts, 35 links). The judge is used if it finds at least 80 % of each of: kept (A or B), distorted, merged, forgotten. First candidate `qwen3-8-27b`, then `deepseek-4-1-flash`, then `qwen4-35b-moe`. The next one that passes reads one brief in three as a check. False links give the rate of invented "kept".

**Tests**, 64 against 16 nodes per theme, per writer, bootstrap over links (interval at 99 %):

1. the share forgotten rises more than the share merged;
2. the share merged rises.

Said to hold if true for at least five writers of six, then compared with the second corpus.
**Prediction.** 1 holds. 2 does not: the loss is mostly omission, not condensation.
**Described only:** distorted share; forgotten links whose two ends are both named, one, or none (word search); agreement between judges.

## Part 2. Weak signals or noise among the forgotten

Idea from arXiv 2603.01092: look for what is coherent but not readily available. Here a time stamp gives the answer.

**Data.** ICEWS 2014 (all splits). Period 1 = January to June, period 2 = July to December. A link is **rare** if it has 1 or 2 events in period 1. A rare link is a **signal** if it has at least 3 events in period 2, **noise** if it has none. The others are left out.

**Scores, from period 1 only, the link itself removed:** *coherence* = Adamic-Adar index (shared neighbours, weighted); *availability* = log of the product of the two degrees (what one would guess from prominence alone).

3. **Program.** Coherence ranks signals above noise at equal availability: mean AUC within ten equal groups of availability, above 0.5, permutation within groups, p < 0.01. Also: share of signals in the top 10 % by coherence, by availability and at random.
4. **Do summaries choose?** 10 graphs of 240 links: 160 frequent (at least 5 events in period 1), 40 signals, 40 noise, among the 256 best connected nodes. Paper's prompt, 1,000 words, writers `qwen4-35b-moe`, `deepseek-4-1-flash`, `mistral-5-nano`. Share of signals kept minus share of noise kept, by extraction and strict name matching, sign flips over the 10 graphs, p < 0.01. Same at equal availability (regression with availability). Prediction: no difference at equal availability.
5. **Can a model choose?** Given the same graph with the number of events of each link, it picks the 20 rare links of 80 most likely to grow. Real names, then invented names, which leave only the structure. Compared with the program's 20 most coherent links and with chance (50 %). Real names may be remembered from 2014, so only invented names test judgement. Models `qwen4-35b-moe`, `deepseek-4-1-flash`, `qwen3-8-27b`.

**Limits known in advance.** Coming back in the event data is a stand-in for "worth watching". Links are nested in a few themes and share nodes. One judge family reads texts of its own family.
