# Do narratives in headlines move with, after or before prices?

Fixed on 30 December 2026, before any price was downloaded. Changes made later are listed at the end.

**Headlines.** Public repository `dr-macro/catalyst`: about 246,600 distinct titles collected from 28 July 2025 to 30 December 2026. Only counts are published here, never titles. A title counts at the time it was first collected, not at the date the publisher gives.

**Day.** A trading day runs from one New York close (16:00) to the next, so weekends join Monday. Attention to a theme is the share of that day's titles that match it, as a logit, minus its mean over the 20 previous trading days.

**Six pairs, chosen in advance.** Themes are possible causes, not names of the asset, because a title such as "oil jumps" only reports the price.

| Theme in the titles | Price |
|---|---|
| Middle East conflict and OPEC supply | WTI crude oil |
| Inflation | US 10-year yield |
| Federal Reserve policy | US 2-year yield |
| War and geopolitical tension, all regions | Gold |
| Tariffs and trade war | US dollar index |
| AI boom or bubble | S&P 500 |

The word lists are in `themes.py`. Titles that also name the asset of the pair with a word of price movement are removed in the main measure; a second measure keeps them.

**Three questions per pair**, each for the size of the price change (absolute value) and for its direction: 36 tests.
- *With*: attention on day t against the price change on day t.
- *After*: attention on day t+1 against the price change on day t.
- *Before*: price change on day t+1 against attention on day t.

Each is a linear regression with five lags of both series as controls (attention lags and price lags up to the day before the explained one, so that slow swings and volatility clusters do not count as links). In *After* and *Before* the controls include the explained series' value on day t. Changes are log returns, or basis points for yields.

**Chance.** The attention series are shifted together in time, circularly, by every offset of at least 20 trading days; this keeps the slow rhythm of each series and the links between themes. A test passes when its |t| exceeds the 95th percentile of the largest |t| over the 36 tests (family-wise error of 5 %).

**Period kept aside.** Everything is decided on days up to 31 August 2026. The days from 1 September 2026 are read once, only for the tests that pass, with the same sign required and p < 0.05 after Holm.

**Power.** On the first period, a planted link of known size is added to the shifted series, to say what size of link this test would have missed.

**Second measure.** The same six themes from the 90-topic grid, titles classified by a small model (a sample of about 20,700 titles), by week. It is a check, reported beside the main result, not a second chance: a link that shows only there is not claimed.

**What will be said.** "Before" is claimed only if it passes in both periods. No result here is investment advice: costs, delays and trading are not studied.

## Added before any price was joined to the counts

- **Prices.** Daily closes from Yahoo Finance (CL=F, GC=F, DX-Y.NYB, ^GSPC) and Treasury yields from FRED (DGS10, DGS2). 30 December 2026 is dropped, the day is not over.
- **Closing times differ.** Oil and gold futures settle at about 14:30 and 13:30, before the 16:00 used for titles. A title that reports the end of the session could then look as if it came before the next change. Any *Before* that passes is run again with titles cut at 13:00, and is not claimed if it disappears.
- **Second measure.** Grid topics per theme, a title counts once: *oil* Iran nuclear, Gulf states, Gaza conflict, Israel politics; *inflation* US inflation; *fed* Federal Reserve policy, Fed independence; *war* Ukraine war, Gaza conflict, Iran nuclear, Israel politics, Syria, Venezuela, Asia security, Defense spending; *tariffs* Trump tariffs, US-China trade war, US-EU trade, Canada trade, India trade; *ai* AI capex boom, Semiconductors, Nvidia, OpenAI, Data centers.
- **Second measure, details** (written before the filed titles were opened). Weeks run Monday to Sunday, the price change is the sum over the week. Attention is the logit of the share among the week's filed titles, minus the mean of the 4 previous weeks. Two lags of each series as controls, circular shifts of at least 5 weeks, first period only. With about 50 weeks it can only see strong links.

## Added after the main result

- `power.py` also runs the 18 "size" tests on titles that do report the asset's own move ("oil jumps"), to check that days line up. These are not among the 36 tests.
