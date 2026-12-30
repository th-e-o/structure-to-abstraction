"""Word lists for the six themes, fixed before any price was seen."""
import re
W = {
 "oil": r"\b(iran|iranian|hormuz|houthis?|red sea|middle east|gulf states|opec\+?|israel|israeli|tehran)\b",
 "inflation": r"\b(inflation|cpi|ppi|consumer prices|price pressures|cost of living|disinflation|stagflation)\b",
 "fed": r"\b(fed|federal reserve|fomc|powell|rate cuts?|rate hikes?|warsh|hassett)\b",
 "war": r"\b(war|wars|missiles?|airstrikes?|air strikes?|drones?|invasion|troops|military|ceasefire|geopolitical|sanctions?)\b",
 "tariffs": r"\b(tariffs?|trade war|trade deal|trade talks|import duties|export controls?|section 232|section 301)\b",
 "ai": r"\b(ai|artificial intelligence|openai|nvidia|data cent(?:er|re)s?|hyperscalers?)\b",
}
ASSET = {
 "oil": r"\b(oil|crude|brent|wti)\b", "inflation": r"\b(yields?|treasur(?:y|ies)|bonds?)\b", "fed": r"\b(yields?|treasur(?:y|ies)|bonds?)\b",
 "war": r"\b(gold|bullion)\b", "tariffs": r"\b(dollar|greenback|forex|currenc(?:y|ies))\b", "ai": r"\b(stocks?|s&p|dow|nasdaq|wall street|shares|futures)\b",
}
MOVE = r"\b(jump|surge|soar|climb|rise|rally|gain|spike|fall|drop|slide|slump|plunge|tumble|sink|dip|ease|edge|steady|retreat|rebound|slip|advance|decline|higher|lower|up|down|record|high|low)(?:s|es|ed|d|ing|ped|ping)?\b"
RX = {k: (re.compile(W[k], re.I), re.compile(ASSET[k], re.I)) for k in W}
MV = re.compile(MOVE, re.I)
