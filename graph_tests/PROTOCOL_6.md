# Protocol of the sixth round: does meaning trigger abstraction?

Written after tests D to H, J, K (results of `qwen4-35b-moe` still missing for F, H, I, J), before anything below. In test E the names are invented, so a model can only find the groups by comparing hundreds of links. In real graphs, groups
often have a meaning ("European countries buy metals"). A model might abstract by itself when the groups are familiar categories.

## Test L: meaningful groups (`meaning.py`)

- Same planted graphs (seeds 20 to 29; 0, 10, 20, 40 % moved): 64 nodes, 8 groups of 8, 8 linked pairs of groups drawn at random. The nodes now have real names from 8 categories: European countries, metals, fruits, musical instruments, sports,
  mammals, professions, household furniture.
- **Aligned:** each hidden group is one category. **Shuffled (control):** same graph, same names, dealt at random, so categories say nothing about links.
- Texts of 200 words: paper's prompt, guided prompt, hub list, no text. Same reader questions; the reader is told what the names are only by seeing them.
- **Main test, threshold 0.01, levels pooled:** aligned minus shuffled, for the paper's prompt. **Second:** same for the guided prompt. **Third:** in the aligned graphs, paper's prompt minus hub list.
- The hub list also gains when the reader can generalise from categories: the difference of differences (paper's prompt against hub list) is reported, so that the writer's part is not confused with the reader's.
- **Prediction:** aligned beats shuffled for both prompts, clearly for the guided one.
- No text must stay near 0.5 in both versions; otherwise the names give links away.
