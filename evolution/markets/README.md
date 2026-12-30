# Narratives and prices

Do narratives in financial headlines move with, after or before prices? See `PROTOCOL.md`, fixed before any price was downloaded.

**Daily result.** None of the 36 tests passes. Largest link: r = 0.16, for a threshold of about 0.21 (|t| = 3.33, family-wise 5 %). Six tests have p < 0.05 when read alone. The days from 1 September 2026 were not read. Planted links of 0.25 are found about three times in four, of 0.15 less than one time in five.

- `themes.py`, `count.py`: word lists and daily counts (`out/counts.csv`). The titles themselves are not published.
- `prices.py`: daily changes (`out/changes.csv`). `test.py`: the 36 tests (`out/daily.txt`).
- `power.py`: size of link the tests can see (`out/power.txt`) and check that days line up (`out/alignment.txt`). `check_fake.py`: false alarms on invented prices.
- `weekly.py`: the same themes as filed by a small model, by week.

This is not investment advice.
