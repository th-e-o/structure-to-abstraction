# Does a note updated period after period keep the changes?

Written before any call of this study. Following a story over time means keeping a memory: nobody reads the whole archive again each week. The earlier studies gave the writer all the
articles at once. Here it sees them one period at a time.

- **Material:** the 77 press reviews and 95 events of `../articles/`, each shown forwards and backwards, so that each topic is seen entering and leaving with the same articles.
- **Conditions**, same writer, same final brief of 280-320 words on how the news evolved:
  - `articles`: all the articles at once (from the rerun in `../free/`).
  - `notes`: one note of 80-100 words per period, written from that period alone; the brief is written from the 8 notes.
  - `running`: one note of at most 250 words, rewritten at each period from the previous note and the new articles; the brief is written from the last note alone.
  - `running_log`: the last note plus the list of topics counted by a program, as in `../articles/`.
- **Models:** writer `gemma4-26b-moe`; readers `qwen4-35b-moe` and `mistral-5-nano`.
- **Primary tests**, share of entries and exits stated in the brief, one value per event, threshold 0.025 each, **both readers required**: `running` minus `articles` (prediction: negative) and
  `running_log` minus `running` (prediction: positive).
- **Secondary:** `notes` minus `articles`, `notes` minus `running`; entries and exits apart; share of lasting topics wrongly said to enter or leave.
- The counted list is about topics whose names are given in advance. It is an aid that supposes one knows what to follow.

## Added after the first results: a table instead of a text, and a second writer

First results: both primary tests hold with both readers (`running` minus `articles` -13 and -18 points; `running_log` minus `running` +55 and +61). The two additions below were written before their calls.

- `ledger`: the same memory of at most 250 words, but as a table that the model keeps by itself: topic, first period seen, last period seen, what happened. No topic name is given and no program counts.
  Question: is it the form of the memory that loses the changes? **Primary test:** `ledger` minus `running`, threshold 0.05, both readers. Prediction: positive, mostly for exits.
- **Second writer:** `qwen4-35b-moe`, read by `gemma4-26b-moe` and `mistral-5-nano`: `articles` and `log` first, then all the conditions here. The three primary tests are repeated with their thresholds.

## Added after the table: the model names the topics, the program dates them

Result for the table: **not established.** `ledger` minus `running` is +14 points (p = 0.002) with one reader and +3 (p = 0.47) with the other. Looking inside the tables, by name: they contain 61 to 67 % of the topics
that enter or leave, but the first period they give for an entering topic is right to within one period in only 44 % of cases, and the last period for a leaving topic in 62 %.

Hence one more condition, written before its calls: `ledger_counted`. The topics that the model wrote in its own table are looked up by a program in the articles and counted per period. **No name is given by
us.** The final brief receives the table and these counts. **Primary test:** `ledger_counted` minus `ledger`, threshold 0.05, both readers; prediction: positive. Also reported: against `articles`. Same test with the
second writer. Limit: the program needs the archive to count, and our 95 events were themselves found by counting names, which favours any count of names.

Settled on the tables alone, before any brief: a label such as "Philippines Haiyan disaster" is rarely written as such, so when a label is found in fewer than 3 articles the program looks up the proper names inside it.
Topics found in fewer than 3 articles are left out.

Decided without looking at any result, because the shared service was slow: the second writer runs on the first 40 windows (53 events), not on all 77.
