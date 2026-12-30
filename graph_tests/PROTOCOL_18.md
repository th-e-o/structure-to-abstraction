# Protocol of the eighteenth round: another reader

Written before any call. In test V2, `qwen4-35b` as a writer, given the program's groups, told the reader more than a grouped list on FB15k-237. But the reader was also `qwen4-35b`.

## Test W (`other_reader.py`)

- Same texts, names, questions and 20 repetitions of FB15k-237. New reader: `deepseek-4-1-flash`, low effort. It reads: condensed first written by `qwen4-35b`; the grouped list of the same length; condensed first written by `deepseek-4-1-flash` itself, and its grouped list; the program's text.
- **Main test, threshold 0.01:** condensed first by `qwen4-35b` minus its grouped list, mean of *alike* and *between*. Secondary: the same for the texts of `deepseek-4-1-flash`; the program minus condensed first by `qwen4-35b`.
- **Prediction:** the advantage remains but shrinks. If the texts of `deepseek-4-1-flash` gain when it reads them itself, a reader favours its own texts.

## Change before the main run

With low effort, `deepseek-4-1-flash` used its 12,000 tokens to reason and gave no answer in any call; `mistral-5-nano` failed on one text of two. Without reasoning (`reasoning_effort: none`), `deepseek-4-1-flash` answers in 2 seconds. Six short trials on repetition 0 were seen: both readers told texts apart, with condensed first above the grouped list.

- **Readers:** `deepseek-4-1-flash` without reasoning, mean of 3 readings; `gemma4-26b`, 1 reading (it repeats itself).
- **Texts, now cheap enough:** both graphs, the four writers: paper's prompt, condensed first, and for each a grouped list of the same length. Also the program and no text.
- **Main tests, per reader, graph and writer, threshold 0.01:** condensed first minus grouped list, mean of *alike* and *between*. Prediction for `qwen4-35b` on FB15k-237 unchanged. For the paper's prompt we expect to be below the list everywhere.

## Check added after the results (`other_reader_hub.py`)

Test W used the grouped list only. In test V, on Kinship, the list by hub was the stronger opponent. The same two readers read the list by hub, cut to the length of each condensed-first text. Threshold 0.01, *alike* and *between*, as above.
