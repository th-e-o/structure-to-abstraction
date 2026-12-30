# Protocol of the eleventh round: hide the names while the model writes

Written after tests L to P, before any call. The writer sees a meaningless word ("lapozaz") in place of each name; a program puts the names back in its text; the reader sees names as usual.

## Test Q1: graphs with hidden rules (`codes.py planted MODEL`)

New graphs (seeds 40 to 49), 0, 10, 20, 40 % moved, 200 words after names are put back, writer and reader `qwen4-35b-moe`, names of test L, aligned and shuffled.
Texts: guided prompt with names, guided prompt with codes, condensed first with names, condensed first with codes.

- **Main, threshold 0.01, levels pooled:** names dealt at random, guided prompt, codes minus names. **Second:** names at random, condensed first, codes minus names.
- Also: categories listed in a row per brief (`false_groups.py` rule); meaningful groups, guided, codes minus names (what is lost).
- **Prediction:** codes remove false groups but do not help the guided prompt, which then misses the groups, as in test E. With the program's list, codes help a little when names mislead.

## Test Q2: news (`codes.py news MODEL`)

256-node graph with its true names, paper's prompt, 1,000 words, 10 briefs per writer (`qwen4-35b`, `gemma4-26b`, `mistral`, `deepseek`), codes against the briefs with names of test F. Reader `qwen4-35b`.

- **Main per writer:** share of given links stated, codes minus names. **Second:** reader's score, same difference.
- **Prediction:** fewer links stated with codes, as with shuffled names in test P: names help fidelity when they agree with the graph. If so, codes are a check for a doubtful graph, not a default.

## Added after test Q: test O with other writers

Codes did not help, so the program is the remedy left. Test O used one writer. `deepseek-4-1-flash`, `mistral-5-nano` and `gemma4-26b-moe` now write from the program's list on the same graphs (test L, names at random and meaningful), read by `qwen4-35b`
(`gemma4-26b` reads itself, as in test L). **Main per writer, threshold 0.01:** names at random, condensed first minus guided prompt. **Prediction:** positive for the three.
