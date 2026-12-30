# Protocol of the eighth round: does the effect of meaning hold?

Written after test L: with `qwen4-35b-moe`, prompts produce useful abstractions when hidden groups are familiar categories (guided 0.93 / 0.78 / 0.66 / 0.55 against 0.56 / 0.51 / 0.53 / 0.56 when the same names are shuffled); with
`gemma4-26b-moe` nothing is shown. This is the first case where a model abstracts by itself, so it needs a check.

## Test N1: two more models (`meaning.py`)

Same script, same graphs, `mistral-5-nano` and `deepseek-4-1-flash` at low effort, each writing and reading. **Main, threshold 0.01 for each model:** aligned minus shuffled, paper's prompt, levels pooled. Second: guided prompt.
**Prediction:** positive for `deepseek` at least. If neither passes, the page must present test L as specific to one model.

**Changed before any N1 result was read:** both models answer too slowly to read as well (about 3 calls a minute). They only write; `qwen4-35b-moe` reads, as in test F. Outcomes and threshold unchanged.

## Test N2: a real graph (`medical.py`)

UMLS links types of medical concepts by named relations. The single relations of test I (5 largest, whole graph up to 256 nodes), their real names against the same names shuffled among the nodes. 200 words, 5 shuffles each,
texts: paper's prompt, guided prompt, hub list, no text. Writer and reader `qwen4-35b-moe`.

- Real names can give links away. So the outcome is the score minus the no-text score of the same version.
- **Main:** real minus shuffled, for this gain, paper's prompt, sign-flip over the 5 relations and 5 shuffles averaged by shuffle (n = 5, so p cannot go below 0.06: descriptive). Reported relation by relation.
- **Prediction:** smaller than on planted graphs, because meaning is then already used by the reader without any text.
