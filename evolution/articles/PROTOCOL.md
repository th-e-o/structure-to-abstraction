# Protocol: do summaries of real, dated articles also miss the endings?

Written and committed before any model call. Follows the test on invented graphs (`../PROTOCOL.md`), where a small model reported 35 % of the
narratives that appear and 2 % of those that leave the news.

## Corpus and rights

- [CommonsWire](https://huggingface.co/datasets/obadakr/commonswire), revision `5577645b`, English articles of Wikinews (CC BY 2.5) and Global Voices (CC BY 3.0),
  2006 to 2026. Both licences allow reuse and republication with credit. `out/credits.csv` holds the headline, link and credit line of each article used. The
  text of the articles is not copied here: `find_topics.py` reads it from the corpus. Neither publisher endorses this work.

## How do we know that a topic left the news?

By counting, without any model (`find_topics.py`, `build.py`).

- Time is cut into periods of 7 or 14 days, and into windows of 8 periods. A topic is a name found in headlines or in the first 25 words.
- **Leaves:** present in every one of the first 3 to 5 periods, at least 1.5 articles per period on average, then at most one article in all the rest of the
  window **and the 4 periods after it**.
- **Enters:** the exact mirror, quiet in the 4 periods before the window.
- All names of a subject are counted together ("Olympics", "Beijing Olympics"). A case is dropped if the subject remains inside the full text of the articles, at more than
  a quarter of its earlier rate.
- News subjects were then sorted by hand from an alphabetical list of names that did not say which ones entered or left (`topics_kept.py`). Countries, nationalities and
  bloggers were left out.
- Result: 77 windows, 53 topics that leave and 64 that enter, from 95 distinct events.
- "Leaves the news" means that these two publishers stop writing about it. It does not mean that the matter is settled.

## What the writer sees

Press reviews: every article that mentions one of these topics, plus up to 8 lasting topics with at most 2 articles each per period. Headline and first 25 words, in
random order inside a period. Periods are numbered, without dates.

**Each review is shown twice: in order (`fwd`) and with the periods reversed (`rev`).** A topic that leaves in one enters in the other, with the same articles and the same
counts. Each topic is thus its own control: a gap cannot come from the topics themselves.

| Condition | Input | Task |
|---|---|---|
| `articles` | the press review | how the news evolved, 280-320 words |
| `log` | the same, plus a list of the presence of each followed topic, counted by program | same |
| `list` (main writer) | the press review | every topic that enters or leaves, no length limit |

All prompts say that changes include topics that enter the news and topics that leave it. Writers: `gpt-6-luna` (main), `gpt-5.4-nano` (repeat).

## Measure and tests

`gpt-6-luna` reads each brief without the truth, with the followed topics and 3 absent ones, and says for each: not mentioned, mentioned, starts, ends, both, other.
A change is reported if the brief says that the topic ends (or starts). An event that the brief says is concluded counts as ended.

Unit: the event. Paired difference, sign-flip permutation, two-sided, threshold 0.05 / 3 = 0.0167, main writer:

- B1. `articles`, leaves minus enters. Prediction: negative.
- B2. Endings, `log` minus `articles`. Prediction: positive.
- B3. Endings, `list` minus `articles`. Prediction: positive.

A test **holds** if it passes the threshold; it is **confirmed** if the second writer has the same sign with p < 0.05 (B3 has no second writer). This is
stricter than in the first study, where the same sign was enough. With 95 events, a fall from 20 % to 5 % is seen 78 % of the time.

Checks: the reader must find at least 90 % of each kind on fixed sentences, otherwise no test is reported; `gpt-6.1-terra` reads again the `articles`
briefs of 16 windows; share of lasting and absent topics said to start or end; results in the true order alone; by number of articles.

## Known limits, before results

- Reversed reviews can contradict their own content (a final before the start). Hence the separate report of the true order.
- The writer may know the real events. Dates are hidden, names are not.
- These are topics, not directions: real articles do not give a checkable "reversal", so reversals and episodes stay with the invented graphs.
- The followed topics make up a larger share of the review than in the full news flow. This makes the task easier.
- `log` names the followed topics: it tests whether a computed list helps, not whether a program finds the right topics.
- Two publishers, English only, few economic subjects.

## Budget

Estimated $1.45 to $2.85. Hard limits in `run_articles.py`; spending stops before $3.90.

# Added after the first results, before the calls of this part

With the planned reader, B1, B2 and B3 pass. But on the 16 windows read twice, the larger reader does not show the B1 gap (+5 points with `gpt-6.1-terra`, -20
with `gpt-6-luna`, 20 events; they agree on 84 % of topics). The disagreements read by hand have one cause: "in period 6, X becomes the central story".
The small reader calls it an entry, the larger one "other". A brief told period by period implies an entry more easily than an exit, and the readers differ on what is implied.

So `gpt-6.1-terra` now reads **all** `articles` and `log` briefs of the main writer. Rule, fixed before these calls: B1 and B2 are reported as established only
if they pass 0.0167 with **both** readers. Within the same spending limits.
