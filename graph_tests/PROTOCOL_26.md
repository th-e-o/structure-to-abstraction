# Protocol of the twenty-sixth round: in pieces, or corrected by a program

Written before any call on the graphs of the test. Known at this point: **one trial graph** (a Freebase walk with another seed, left out of the test), with one writer in full and part of a second. It fixed the length and the models, and it informs the predictions.

One summary of a large graph loses most of its links. Two remedies, at **equal final length**: summarize the graph in pieces, or let a program find what is missing and ask the model to correct its text. Asking for every link would rebuild the graph trivially, so a gain only counts as synthesis if the text does at least as well as a **list of links of the same length**.

## Material

- The ten growing graphs of test AC at about **800 links** (139 to 651 nodes): four from Freebase, four from political events, two from WordNet. Invented names, two repetitions (new names and orders). A list of all links takes 1,100 to 2,400 words.
- Every final text has **at most 600 words** (cut there), so not everything fits.
- Writers: `deepseek-4-1-flash` and `qwen4-35b-moe`, both without reasoning. With reasoning the second takes several minutes per text here.

## Texts

| Text | How |
|---|---|
| direct | the paper's prompt on the whole graph |
| side by side | a program cuts the links into 4 equal pieces that follow the groups of the graph; one summary of 150 words each, paper's prompt; put one after the other |
| assembled | the model merges these four into one brief of 600 words |
| random pieces | as side by side, links cut at random |
| blind revision | the model rewrites its direct text with the graph in front of it, asked to convey as many links as possible in the same length |
| repaired | same request, plus the links that a program finds missing |
| repaired twice | a second round of the same |

Side by side keeps the same words per link as direct (0.75): only the number of links handled at once changes. Blind revision separates the effect of the program from that of a second pass and of the request to convey links.

**Controls for each text, at its own length:** links drawn at random and grouped by node (*list*), and links sorted by hub, which fits more of them (*hub list*).

## Measures

- **Main: F1 of the links the text asserts.** `deepseek-4-1-flash` extracts pairs from passages of about 120 words; names are matched exactly (they are invented, so no synonyms). F1 combines the share of the links kept with the share of the asserted links that are true, so that "all these are linked to all those" is paid for when false. The program that finds missing links uses a cruder rule (two names in one sentence), so the repair is not graded with its own tool. For the lists, F1 is known exactly; the extraction is checked on ten lists per writer (first repetition).
- **Overall questions**, as in test AC (central nodes, same neighbours, linked sets; reader `deepseek-4-1-flash`, mean of three answers).

## Main tests

Per writer; unit: the graph, two repetitions averaged; exact sign-flip test, threshold 0.01.

1. side by side minus direct, F1;
2. assembled minus side by side, F1;
3. repaired minus blind revision, F1.

**Is it synthesis?** Fixed reading: a remedy is called a synthesis gain only if its F1 is above direct *and* not shown below the list of its length, and if its score on overall questions is not shown below direct. Against the hub list, reported as the harder test.

**Predictions:** 1 positive; 2 negative or null; 3 positive. Pieces stay below the list. Repaired reaches the list but not the hub list. Secondary: pieces by group better than random pieces.

A missing text is reported and its graph is left out of that comparison.
