# When does the press start to link two topics? Protocol

Fixed on 2026-12-30, before any pair of topics was counted. Only the number of titles per month and source, and the frequency of single words, had been looked at.

**Material.** About 246,000 distinct financial headlines, August 2025 to December 2026, from a public repository that belongs to someone else (read only; no title is republished, only counts). Stock-exchange filings and call transcripts are left out. Topics: 66 macro topics, each found by a fixed list of words (`topics.py`). A **mention together** is one title that holds two topics.

**Time.** Windows of 4 weeks. Each window is compared with the 8 weeks just before it. Topics with fewer than 20 titles in a window or its past are left out of that comparison, and so is a pair expected fewer than 1 time in either.

**Chance.** Two frequent topics meet often without meaning anything. The number expected by chance is computed inside each week and source: (titles with A) x (titles with B) / (titles), summed. All titles count in the base, including those with one topic or none. The **strength** of a link is log((together + 0.5) / (expected + 0.5)).

**Two halves that do not share a newsroom.** Agencies: Reuters and Investing.com (which reprints Reuters). Newspapers: WSJ, FT, CNBC, MarketWatch. A method reads one half and names the 20 pairs that rose most and the 20 that fell most in a window. The other half says whether it is true. Both directions are run and averaged.

**Truth (other half).** A named rise is confirmed when, in the other half, the change of strength has the same sign and passes a one-sided 5% test (binomial test on the split of the mentions together between the window and its past, given the split expected by chance). Base rate: the share of all eligible pairs that pass. A second truth, where the change of the raw rate of mentions together replaces strength, is reported too, because the first favours methods that correct for chance.

**Methods.**
1. `count`: change in the rate of mentions together.
2. `chance`: change of strength, as a signed test statistic. Counting, corrected for chance.
3. `graph`: the network of strengths of each window and its past, reduced to its main structure (truncated SVD, rank 8), and the change in that network.
4. `chance + graph`: standardised `chance` + w x standardised `graph`, w in {0.25, 0.5, 1, 2} chosen on the first 5 comparisons, scored on the others.
5. `chance + neighbours`: same with, instead of the SVD, the mean change of the pairs that link A to the 5 nearest topics of B, and B to the 5 nearest topics of A. Same choice of w.

**Main question.** Does 4 or 5 confirm more of the 20 rises + 20 falls than 2, on the comparisons not used to choose w? Paired sign-flip test over windows, two contrasts, so threshold 0.025. Secondary: 2 against 1.

**Forecast.** All sources. At window t, among pairs not linked (not above chance at 5%), which are linked at t+1? Score: average precision per window, logistic regression trained on earlier windows only. Counting features: strength and expected count at t and in the past. Graph features added: common neighbours weighted by strength (Adamic-Adar), SVD score. Same test, threshold 0.05.

**False alarms.** Topic labels are shuffled among titles of the same week, source and number of topics; the whole detection is run again 20 times. An alarm is a pair whose `chance` statistic passes the Benjamini-Hochberg 5% level among all pairs of the window. Reported: alarms on real data and on shuffled data, for `count` too (Poisson test of raw rates).

**Meaning.** On titles that hold both topics of a detected rise, a free model that does not know the dates says whether the title states a relation between the two topics, or only names both. Reported as a description.

**Limits known in advance.** Titles only, so a link made in the body is missed. Word lists miss synonyms. The two halves cover the same world, so agreement shows that a link is not noise, not that it matters.

## Addition 1, written after the first results and before these runs

First results: neither graph method beat counting corrected for chance. A graph borrows information from neighbours, so it should help most when titles are few. Test: the reading half is cut at random to 5, 10, 25 and 50% of its titles (10 draws each, averaged), the other half stays whole as truth, on the same eligible pairs. Same methods, w chosen again on the first 5 comparisons at each size. Eight contrasts against `chance`, threshold 0.05 / 8. "The graph helps when data are scarce" needs at least one size to pass, with the gain falling as titles grow.

Descriptions, not tests: how many links detected as rising (all sources, Benjamini-Hochberg 5%) are still above their past level 1, 2, 3 and 6 windows later; and the oil and inflation pair over time.

Reading titles, details fixed before the calls: up to 5 random titles for each detected rise, and as many titles, from the same windows, that hold two topics whose link did not change. Mixed in random order, 20 per call, read by two free models that are not told which is which.

## Addition 2, written before looking at the filed titles

Do the conclusions depend on word lists? Another study of this repository has a free model file about 20,700 of these headlines (300 a week, Reuters, WSJ, FT, CNBC) under 90 topics that the model wrote itself; a title may get several topics. Once that filing is complete, the detection is run again on it: Reuters against WSJ + FT + CNBC, both directions. Nothing is tuned: w is the one chosen above (0.25 for the graph, 0.5 for neighbours), and all windows count. As titles are ten times fewer, a topic needs 10 titles instead of 20 and a pair 0.5 expected instead of 1. Two contrasts against `chance`, threshold 0.025.
