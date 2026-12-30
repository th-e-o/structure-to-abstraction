# Protocol of the eighteenth round: another reader

Written before any call. In test V2, `qwen4-35b` as a writer, given the program's groups, told the reader more than a grouped list on FB15k-237. But the reader was also `qwen4-35b`.

## Test W (`other_reader.py`)

- Same texts, names, questions and 20 repetitions of FB15k-237. New reader: `deepseek-4-1-flash`, low effort. It reads: condensed first written by `qwen4-35b`; the grouped list of the same length; condensed first written by `deepseek-4-1-flash` itself, and its grouped list; the program's text.
- **Main test, threshold 0.01:** condensed first by `qwen4-35b` minus its grouped list, mean of *alike* and *between*. Secondary: the same for the texts of `deepseek-4-1-flash`; the program minus condensed first by `qwen4-35b`.
- **Prediction:** the advantage remains but shrinks. If the texts of `deepseek-4-1-flash` gain when it reads them itself, a reader favours its own texts.
