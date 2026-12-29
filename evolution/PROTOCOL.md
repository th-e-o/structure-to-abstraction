# Protocol: which changes disappear when an LLM summarises an evolving graph?

Written and committed before any model call. The graphs are invented: the changes are planted, so the truth is known.

## Graphs

- 48 graphs. Same 64 relations between macro-financial variables (`pool.py`), 8 months. Each month gives, for every relation
  still in the news, a direction ("pushes up" or "pushes down") and a number of articles.
- In each graph, 40 relations change and 24 are stable. The assignment is drawn at random and independently for each graph, as
  are the starting direction, the month of the change and the order of the list. A relation is therefore not tied to a type of
  change, a direction or a place in the prompt.
- Four types, 10 relations each, half **strong** (10 to 18 articles a month) and half **weak** (1 to 3):
  **appears** (absent, then present to the end), **vanishes** (present, then absent to the end), **reverses** (direction flips to the
  end), **episode** (direction flips for two months, then returns). Change in month 4, 5 or 6 for every type.
- The article count of a relation only fluctuates within its range. Nothing marks a change in the data.

## Conditions

| | What the writer receives | Task |
|---|---|---|
| `snapshots` | the graph, month by month | tell how the narratives evolved, 300 words |
| `log` | the list of changes, computed by program from the same graph | same task, same length |
| `all` (12 graphs) | the graph, month by month | state every change, no length limit |
| `template` (12 graphs) | no writer: one fixed sentence per relation | what the reader model alone loses |

Writers: `gpt-6-luna` (main) and `gpt-5.4-nano` (repeat), effort low, one summary per graph and condition.

## Measure

A reader model (`gpt-6-luna`) gets the summary and the 64 pairs, never the truth. For each pair it says whether the summary
does not mention it, mentions it without change, or says that it appeared, vanished, reversed or had an episode, and gives
the latest direction. A change is:

- **kept**: right type and right direction (direction is not asked for a relation that vanished; month never counts);
- **distorted**: mentioned, but as unchanged, or as another change, or with the wrong direction;
- **silent**: not mentioned.

Checks on the reader. (1) On `template`, it must find at least 90 % of each type; otherwise no
contrast is reported from it, and a larger reader (`gpt-6.1-terra`) is used only after its cost is agreed. (2) `gpt-6.1-terra` reads 24 `snapshots` and `log` summaries of the main writer again; agreement and
the four contrasts below are reported with both. (3) Chance level: the reading of a summary scored against another graph.

## Primary tests, main writer

Unit: the graph. Paired difference per graph, sign-flip permutation (20,000 draws), two-sided, threshold 0.05 / 4 = 0.0125, with
95 % bootstrap intervals. 1 to 3 on `snapshots`.

1. **Weak signals:** kept, weak minus strong. Prediction: negative.
2. **Smoothing:** kept, episode minus reverses. Prediction: negative.
3. **Endings:** kept, vanishes minus appears. Prediction: negative.
4. **Computed changes:** kept over all changes, `log` minus `snapshots`. Prediction: positive.

A test "holds" if it passes the threshold and has the same sign for the second writer. Otherwise: not shown. A summary of 300 words
cannot hold 40 changes, so the total share kept is not a finding by itself; the differences between types are.

## Secondary, descriptive

- Tests 1 to 3 on `log`: does the profile of losses remain when detection is done by program?
- `all`: is a change lost because it was not seen, or because of the length?
- Distorted and silent shares by type. For a relation that vanished: how often the summary says it goes on (invented continuity).
- Stable relations reported as changed (invented change).
- Random selection of the same length: changes drawn at random and written with the fixed sentences until the number of words
  of the summary is reached. It says how many changes would fit.
- Effect of the place in the list and of the month of the change. Whether the summary says that it leaves changes out.

## Known limits, before results

- `gpt-5.4-nano` is marked deprecated by OpenAI: the repeat may not be reproducible later.
- Invented graphs, explicit relations, no article text: extraction errors are outside the test.
- A relation that appears or vanishes is in fewer monthly lists than one that reverses. So
  appearing and vanishing are not compared with reversing. Test 3 compares similar exposures (3 to 5 months present each), test 2
  equal ones, test 1 the same mix of types.
- "Weak" is a low article count, not a truly important early signal. The test says whether it is dropped, not whether it should be.

## Budget

Spending stops before $3 for the whole study (limits per model in `run.py`: they add up to $2.90).

# Added after the first results, before any call of this part

What the first results showed: with `snapshots`, a relation that vanished was almost never reported as ended (2 % by the main writer), and
hardly more when asked for every change (`all`, 2 %). Reading these `all` texts shows why the figure is ambiguous: the writer
often took "changed" to mean "changed direction". The prompt never said that an absence from a monthly list is a change.

New conditions, same graphs, writers, reader and measures: `defined` (48 graphs, 280-320 words) and `defined_all` (12 graphs, every change, no
length limit). Same prompts as `snapshots` and `all`, plus these lines: "A relation that is not listed in a month was not in the news that month. Changes
include relations that enter the news, relations that leave the news, and directions that flip, for good or for a while."

Main writer, same test, threshold 0.05 / 3 = 0.0167:

- A1. Endings kept, `defined` minus `snapshots`. Prediction: positive.
- A2. Within `defined`, vanishes minus appears. Prediction: still negative.
- A3. All changes kept, `log` minus `defined`. Prediction: still positive.
