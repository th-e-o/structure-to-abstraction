# How to choose the topics before the brief is written

Run on 2026-12-30 with free models. `PROTOCOL.md` holds each part, committed before the calls or the scoring it describes. Reference: the categories given to each article by the editors.

**1. Finding the changes, 20 topics** (`find.py`, `grid.py`; recall of the editors' changes, weekly windows)

| Candidates | Wikinews (method built here) | Global Voices (test, 65 windows) |
|---|---|---|
| proper names | .43 | .36 |
| names + groups of similar articles | .69 | .32, **not repeated** (p = 0.22) |
| grid given beforehand, searched by word | | .40 |
| grid given beforehand, filed by `gemma4-26b-moe` | | **.55**, holds against names (+19) and against words (+15), p < 0.001 |

Copying the past filing from the nearest articles did worse than names on Wikinews. The model finds 35 % of the topics the editors gave to an article, and 84 % of those it gives are theirs: it sees 25 words, they saw the whole article.

**1b. Is the editors' grid needed?** (`grid.py own`, 23 windows) `gemma4-26b-moe` wrote its own grid from 400 old headlines, without the editors' list: 209 topics, mostly countries, 177 with the exact name of an editors' topic. Recall **.63**, against .41 for names (+22 points, p = 0.003, **holds**) and .67 for the editors' grid (−3, interval −16 to +8, p = 0.63).
On all 62 later windows: .54, against .37 (+16, p < 0.001) and .56 (−3, interval −9 to +3, p = 0.40).
On Wikinews, 25 windows, own grid filed by `qwen4-35b-moe`: .49 against .45 for names, p = 0.65, **not shown**. Both together .62, +17 points, p = 0.013, secondary, with a lower precision (.38 against .45).
Filing from 150 words instead of 25 (`grid.py code_long`, 24 windows): .65 against .64, p = 0.88, **not shown**.

**2. Stating them in the brief** (`brief_groups.py`; share of the editors' changes stated, `qwen4-35b-moe` and `mistral-5-nano` reading `gemma4-26b-moe`)

| Input | Global Voices, 40 windows, 103 changes | Wikinews, 26 windows, 101 changes |
|---|---|---|
| articles only | 3, 3 % | 1, 2 % |
| 20 names | 23, 23 % | 26, 19 % |
| 20 from the grid / the groups | 19, 18 % | 28, 22 % |
| 10 from the grid | 25, 25 % | |
| 10 names, told to state each | 39, 39 % | 30, 24 % |
| 10 from the grid / the groups, told to state each | **49, 49 %** | 40, 36 % |
| the editors' changes, not told | 54, 52 % | 72, 61 % |

- Told to state 10 grid lines, minus 20 lines: +27 and +28 points, p < 0.001, **holds**.
- Grid minus names once told: +9, p = 0.18, **not shown**. Groups minus names on Wikinews: +14 and +12, p = 0.04 and 0.055, not established.
- Second writer, `deepseek-4-1-flash`, Global Voices: articles 6, 4 %; 10 names told 38, 38 %; 10 grid lines told **54, 53 %**. Grid minus names: +18 and +13, p ≤ 0.001, **holds** for this writer, so the gain of the grid depends on the writer. The 20 lines were not run with it. 7 of its 240 readings are incomplete and left out.
- **Whole chain without the editors** (`own10_told`, 39 windows, 100 changes, 10 lines from the model's own grid): 45, 47 % (`gemma4-26b-moe`) and 50, 51 % (`deepseek-4-1-flash`), against 3 to 5 % for the articles alone, p < 0.001, **holds** for both. Against 10 names told (38 to 40 %): +5 to +11, **not established**.
- On Wikinews, 10 names told minus 20 names: +5 and +7, **not shown**.
- Errors travel too: stable categories said to enter or leave, 13 and 9 % for the told grid, 6 and 8 % for the articles alone (Global Voices).
- Much of this is the model copying a counted list. The result is that a count plus an instruction carries the changes into a short text, not that the model finds them.

**Limits.** The 40 windows of the brief served in several parts. Global Voices has few entries (11 of 103), so the result is mostly about exits. The model may know Global Voices from its training, and both grids are mostly lists of countries, which suits this site.

```bash
python evolution/archive/find.py /folder wikinews_en        # needs vectors in /folder/emb: ids.npy and one array per block of 2,048 articles
python evolution/archive/grid.py score /folder              # from the stored filing, no call
python evolution/archive/brief_groups.py analyse globalvoices
```
