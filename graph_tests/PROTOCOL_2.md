# Protocol of the second round: when does a synthesis abstract?

Committed before any call. Small model `gpt-6-luna` writes everything; hard stops at $1.75 (`gpt-6-luna`) and $1.45 (`gpt-6.1-terra`) in total,
first round included (0.94 and 0.90 already spent).

**Known when writing.** `strict.py` re-read the first round with synonyms merged and "stated" widened to any sentence naming both nodes. At 256 nodes the gain on
unstated links stays for the guided prompt with the larger reader (+0.07, p = 0.004), not with the small one (+0.04, p = 0.23). The paper's prompt gives
nothing with either (0.00 and -0.02), so its +0.04 in the first round came from synonyms. This choice of definition is exploratory; it is fixed from here on.

## Test A: a graph where abstraction is checkable by logic (`maths.py`)

In a graph of implications, a few general statements imply all the others. About 50 concepts of algebra, topology, groups and functions, with the covering
implications written by hand; the source graph is their full transitive closure, in random order. Two versions: **real** names, and the
same graph with **invented** words, so that nothing is known by heart.

- 200 words. Paper's prompt and guided prompt, 10 briefs each per version. Controls with the same number of words: random list of implications, and
  *program*: the covering implications only, computed from the graph, cut at the same length.
- A model lists the implications each text asserts; logic does the rest. **Stated** = share of source implications asserted.
  **Derivable** = share that follows from the correct asserted ones by transitivity. **Wrong** = asserted ones absent from the source.
- Main: invented names, derivable, paper's prompt minus random list. Second: guided minus paper's prompt. Sign-flip over 10 briefs, threshold 0.01.
- If the model abstracts where it can, derivable is far above the random list. If not, abstraction is not what this prompt produces even when it is cheap.

## Test B: news graph, new briefs, details and overview (`structure.py`)

Same 256-node graph as before, 1,000 words, 20 new briefs per prompt, new pairs.

- **Writers:** paper's prompt; guided prompt; **structure first**: guided prompt plus a list computed by a program (Louvain groups with their hubs, members,
  and the main links between groups).
- **Controls:** random list of the same length; **program only**: the computed list as text, no writer.
- **Detail questions:** as in the first round, 40 true and 40 false links. Outcome: gain over no text on true links that are not stated (strict definition, one-sentence
  window, false pairs all kept). Reader `gpt-6.1-terra` for no text, guided, structure first, program only; `gpt-6-luna` for all texts.
- **Overview questions:** (i) 40 pairs not directly linked: do they share a neighbour? Half do, the others are matched on theme and degree; (ii) 40 pairs of nodes of one
  theme, one with at least twice the links of the other: which has more? Reader `gpt-6-luna`. Score: AUC, mean of the two.
- **Main tests, threshold 0.01:** (1) guided, larger reader, gain above 0: confirms the lead or not. (2) structure first minus guided, same measure, pairs of briefs.
  (3) overview: guided minus random list. A synthesis should win here if its value is in the overview.

## Test C: direction and sign (`signs.py`)

128-node news graph; every arrow gets a random direction and a random sign ("strengthens" or "weakens"), so half of them go against intuition.
1,000 words, 10 briefs per prompt: paper's prompt, and the same with one more sentence asking to give the direction and sign of each relation it mentions. Control: random list.

- Reader `gpt-6-luna`, 40 true relations per brief: probability that the arrow goes from the first to the second, and that it strengthens. Accuracy at 50.
- Main: accuracy on sign and on direction, extra sentence minus paper's prompt, threshold 0.01 each.
- **Pull of intuition:** the no-text answers say which sign the model finds natural. Accuracy on relations that agree with it minus those that do not, synthesis minus random list.
  Positive: the prose bends relations towards the expected.
