# Links between topics in the news

When does the press start, or stop, to link two topics? Counting, counting corrected for chance, and graphs are compared on about 218,000 headlines. `PROTOCOL.md` was fixed before the counts, and says what was added later. Results are on the page [Links between topics](https://th-e-o.github.io/structure-to-abstraction/links.html).

- `topics.py`: 66 topics and their words.
- `links.py`: counts, detection, forecast, false alarms. `scarce.py`: few headlines, and what becomes of a link. `meaning.py`: does a headline state a relation (free models). `filed.py`: the detection on topics filed by a model.
- `out/counts.npz`: every pair of topics, by window of 4 weeks and half (0 agencies, 1 newspapers), with the number expected by chance. The tests can be run again from it, except the shuffles.

The headlines come from the public repository `dr-macro/catalyst` and are not copied here. Input: a pickle with columns `title`, `source`, `day`, one row per distinct title.
