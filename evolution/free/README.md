# The earlier studies on free models

Part 4 of `../topics/PROTOCOL.md`. Same prompts and tests as `../run.py` and `../articles/run_articles.py`; `../free_api.py` calls an OpenAI-compatible service.

- **Invented graphs** (`out/graphs_*.csv`), writer `gemma4-26b-moe`, readers `qwen4-35b-moe` and `mistral-5-nano`: the four primary results hold with both. Weak minus strong -10 and -14 points, episode minus lasting
  reversal -12 and -12, vanishes minus appears -19 and -21, computed list minus monthly graphs +10 and +10. `mistral-5-nano` gave 26 incomplete readings of 96.
- **Real articles** (`out/articles_*.csv`): leaves minus enters -35 and -22 points, holds with both; counted list on endings +60 and +51, holds with both.
  Writer `qwen4-35b-moe`, readers `gemma4-26b-moe` and `mistral-5-nano`: leaves minus enters -37 and -2 (p = 0.85), **not established**; counted list on endings +55 and +38, holds with both.
- **Second reading of the stored `gpt-6-luna` briefs** (`reread.py`, `out/reread_tests.csv`): leaves minus enters -25 (p < 0.001) and -12 (p = 0.08). By the rule fixed beforehand, still not established for that writer.
