"""Two models, one cache and one hard limit each (first round $3.00 small, $1.50 large; lowered to $1.75 and $1.45 for the second)."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reproduction"))
PRICES = {"gpt-6-luna": (0.10, 0.50, 1.75), "gpt-6.1-terra": (1.00, 5.00, 1.45)}
SHORT = {"luna": "gpt-6-luna", "terra": "gpt-6.1-terra"}


def client(short):
    spec = importlib.util.spec_from_file_location("rerun_" + short, HERE.parent / "reproduction/rerun_tnl.py")
    M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
    M.MODEL = SHORT[short]
    M.MAX_OUT = 16000
    if short == "terra":
        M.MAX_OUT = 8000                    # the amount held for a call in progress must stay small next to the limit
    M.PRICE_IN, M.PRICE_OUT, lim = PRICES[M.MODEL]
    cache = HERE / "cache" / short; cache.mkdir(parents=True, exist_ok=True)
    return M, M.Api(cache, lim)
