# Protocol of the twenty-seventh round: questions that chain several links

Written before any call. So far the questions were about single links or overall views. Many real questions need a chain: X is linked to Z, and Z to Y. A summary may lose the middle link; a fast model may fail to follow the chain even when every link is in front of it.

## Test AF (`chained.py`)

- The ten graphs of test AC at 800 links (139 to 651 nodes), invented names, one repetition. The summaries are those of test AC (at most 600 words, `qwen4-35b`, each node given with its neighbours).
- **Question:** can one go from X to Y by following at most k links, for k = 1, 2 or 3? For each k and graph, 8 pairs at distance exactly k, and 8 pairs further apart but still connected, chosen as close as possible in number of links. Checked before any call: number of links alone gives 44 to 65%, about chance on average.
- **Texts, all with one question per call:**
  1. *whole graph*: every node with all its neighbours;
  2. *summary*;
  3. *useful links*: the lines of X, of Y and of all their neighbours, which always hold the answer. The program does not say what the answer is.
- **Reader:** `deepseek-4-1-flash` without reasoning, one answer per question.
- **Score:** AUC per graph and k. Unit: the graph. Exact sign-flip test, ten graphs, threshold 0.01.
- **Main tests:** on the mean of two and three steps, (1) whole graph minus summary; (2) useful links minus whole graph; (3) for the whole graph, one step minus three steps: does the reader lose the thread when links must be chained?
- Secondary: each k; useful links minus summary; whether the fall from one to three steps is smaller with useful links; each case against chance.
- **Predictions:** whole graph above summary; useful links above whole graph; a clear fall from one to three steps, with the summary near chance from two steps on.
- **Second part, secondary:** `qwen4-35b` with low effort, a reader that reasons, answers all 48 questions of a graph in one call, from the whole graph or from the summary. Prediction: it follows the chains in the whole graph and not in the summary.
- A program answers these questions exactly. The test is about what a model gets from a text.
- At most two calls at once: the free service is shared.

## Change to the second part, made after the first part's results and before any score of the second

With 48 questions in one call, the reasoning reader used all its 12,000 tokens and returned nothing on the first whole graph. Each graph's questions are now asked in four calls of 12, with at most 16,000 tokens, for both texts. The few summary answers already received in the first form are discarded unread.

In the first part, the whole graph was not better than the summary on chained questions. So the question for this second part is: is the chain lost because the reader does not reason? Main comparison of this part, threshold 0.01: whole graph minus summary, mean of two and three steps.
