# Protocol of the fourteenth round: the paper's news graph with invented names

Written before any call. Test S showed that on another news graph most of the reader's score came from the names. Is it so on the paper's own graph (256 nodes)?

## Test T (`paper_invented.py`)

- Same graph, 10 orders, question sets (40 true and 40 absent pairs of matched degree), paper's prompt, 1,000 words and reader (`qwen4-35b`) as test F. Every node gets an invented label **with as many words as its real one**, drawn again for each repetition, so that a list holds as many links as with real names. Theme names are replaced by "four invented fields".
- Writers: `qwen4-35b`, `deepseek-4-1-flash`, `mistral-5-nano`, `gemma4-26b`. Compared texts, cut to the length of each synthesis: random list, grouped list. Also no text.
- **Main tests, per writer, threshold 0.01, sign-flip over 10 repetitions:** (1) synthesis minus no text; (2) synthesis minus grouped list of the same length.
- Secondary: synthesis minus random list; loss of the synthesis and of the lists when names are invented (against test F, same repetitions); share of links whose two labels are in one sentence.
- **Prediction:** (1) positive for `qwen4-35b` and `deepseek-4-1-flash`, not shown for `gemma4-26b`; (2) negative for the four. The synthesis loses more than the lists when names are invented.
- Synonyms among real labels become unrelated words. This removes a clue that real names give, and is part of what is measured.
