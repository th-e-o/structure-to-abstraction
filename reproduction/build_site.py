"""Build the GitHub Pages site: one HTML file per page at the root, from reproduction/site/{en,fr}/*.html.
English pages go to the root, French pages to fr/.

Each source file holds the body of one page. {{NAME}} is replaced by a drawing made here.
Usage: python reproduction/build_site.py
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from recompute_from_explorer import assign, coverage, edge_set, load

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# file, menu label, title, one-sentence introduction; None starts a group
PAPER = '<a href="https://neurips.cc/virtual/2026/164818"><em>From Structure Explicitation to Abstraction in LLM Processing of Knowledge Graphs</em></a>'
CODE = "https://github.com/dr-macro/structure-to-abstraction"
PAGES = {
    "en": [
        ("index", "Overview", "How much of a graph survives an LLM summary?", None),
        ("guide", "Explained simply", "The whole project, explained simply",
         "No background needed. This page explains with drawings what the paper asks, how it measures the answer, and what we found."),
        (None, "Results", None, None),
        ("new-model", "Summarize or list?", "The prompt drives most of the loss",
         "The same experiment on a current model, with the paper's prompt and with one that asks for every relation."),
        ("order", "Order in the prompt", "What comes first survives better",
         "Does a theme keep more of its relations because it is listed first in the prompt?"),
        ("omissions", "What gets left out", "Summaries leave out the same things",
         "Which relations disappear, whether it is by chance, and whether the brief says so."),
        ("abstraction", "Abstraction or loss?", "Do summaries abstract, or just lose relations?",
         "Can a reader work out the relations a summary leaves out? And does the paper's evidence for abstraction hold up?"),
        ("logic", "Checked by logic", "Can a model abstract when it is possible?",
         "In a graph of implications, a few statements are enough to recover all the others. Does a summary keep those?"),
        ("regular", "Anything to condense?", "News graphs leave little to condense",
         "Abstraction needs regularities. We measured how many a graph contains, then let a program find them before the model writes."),
        ("layout", "Giving a graph to a model", "How to give a graph to a model",
         "With the same links, the layout changes what a fast model understands, and sometimes the quality of its summary."),
        ("best-size", "Is there a best size?", "The best graph size is not a fixed limit",
         "Recovery rises, then falls, as graphs grow. Does this hold with other names, other models and other corpora, and can it be predicted?"),
        ("evolving", "When the graph evolves", "Endings vanish from summaries of an evolving graph",
         "When press narratives change over the months, which changes does an LLM brief report, and which does it lose?"),
        ("following", "Following the news", "Keeping track of the news over time",
         "Can a program choose the topics to follow, and what does a model forget when it keeps its own running note?"),
        ("links", "Links between topics", "When does the press start to link two topics?",
         "Oil and inflation, AI and listings: can a program see a link appear in the headlines, and does a graph help?"),
        ("reproduction", "Reproducing the paper", "What we could reproduce",
         "The paper's own numbers, checked from its published tables and graphs."),
        ("studies", "Exploratory studies", "Simpler explanations we tested",
         "Checks that need no new model call: random draws, thresholds, chance levels and repeated prompts."),
        (None, "Reference", None, None),
        ("method", "Limits and method", "Limits and method", "What these results do not cover, and how to run everything again."),
    ],
    "fr": [
        ("index", "Vue d'ensemble", "Que reste-t-il d'un graphe après un résumé par LLM ?", None),
        ("guide", "Expliqué simplement", "Tout le projet, expliqué simplement",
         "Aucune connaissance préalable n'est nécessaire. Cette page explique avec des schémas la question de l'article, la façon de mesurer la réponse et ce que nous avons trouvé."),
        (None, "Résultats", None, None),
        ("new-model", "Résumer ou lister ?", "La consigne explique l'essentiel de la perte",
         "La même expérience sur un modèle actuel, avec la consigne de l'article et avec une autre qui demande chaque relation."),
        ("order", "Ordre dans la consigne", "Ce qui vient en premier survit mieux",
         "Un thème garde-t-il plus de relations parce qu'il est cité en premier dans la consigne ?"),
        ("omissions", "Ce qui est omis", "Les résumés laissent de côté les mêmes choses",
         "Quelles relations disparaissent, si c'est par hasard, et si la note le dit."),
        ("abstraction", "Abstraction ou perte ?", "Les résumés font-ils abstraction, ou perdent-ils des relations ?",
         "Un lecteur peut-il deviner les relations qu'un résumé laisse de côté ? Et les indices d'abstraction de l'article tiennent-ils ?"),
        ("logic", "Vérifié par la logique", "Un modèle sait-il faire abstraction quand c'est possible ?",
         "Dans un graphe d'implications, quelques énoncés suffisent à retrouver tous les autres. Un résumé garde-t-il ceux-là ?"),
        ("regular", "Que peut-on condenser ?", "Un graphe d'actualité laisse peu à condenser",
         "Pour faire abstraction, il faut des régularités. Nous avons mesuré combien un graphe en contient, puis laissé un programme les trouver avant que le modèle écrive."),
        ("layout", "Donner un graphe à un modèle", "Comment donner un graphe à un modèle",
         "À liens égaux, la présentation change ce qu'un modèle rapide comprend, et parfois la qualité de son résumé."),
        ("best-size", "Une taille idéale ?", "La meilleure taille de graphe n'est pas une limite fixe",
         "La part retrouvée monte, puis baisse, quand le graphe grandit. Est-ce encore vrai avec d'autres noms, d'autres modèles et d'autres corpus, et peut-on le prédire ?"),
        ("evolving", "Quand le graphe évolue", "Les résumés d'un graphe qui évolue oublient les fins",
         "Quand des narratifs de presse changent au fil des mois, quels changements une note de LLM rapporte-t-elle, et lesquels perd-elle ?"),
        ("following", "Suivre l'actualité", "Suivre l'actualité dans la durée",
         "Un programme peut-il choisir les sujets à suivre, et qu'oublie un modèle qui tient sa propre note au fil du temps ?"),
        ("links", "Liens entre sujets", "Quand la presse se met-elle à relier deux sujets ?",
         "Pétrole et inflation, IA et introductions en bourse : un programme peut-il voir un lien apparaître dans les titres, et un graphe aide-t-il ?"),
        ("reproduction", "Reproduire l'article", "Ce que nous avons pu reproduire",
         "Les chiffres de l'article, vérifiés à partir de ses tableaux et de ses graphes publiés."),
        ("studies", "Études exploratoires", "Les explications plus simples que nous avons testées",
         "Des vérifications sans nouvel appel à un modèle : tirages au hasard, seuils, niveau du hasard et consignes répétées."),
        (None, "Référence", None, None),
        ("method", "Limites et méthode", "Limites et méthode", "Ce que ces résultats ne couvrent pas, et comment tout relancer."),
    ]}
UI = {
    "en": dict(brand="Graphs and LLM summaries", menu="Menu", pages="Pages", skip="Skip to content", explorer="Graph explorer",
               next="Next: ", back="Back to the overview", lang="Language",
               desc="Independent reproduction of a paper on what LLM summaries keep of a knowledge graph, with new tests on a current model.",
               source=f'An independent check of {PAPER} by Max Marian and Subati Abulikemu (<a href="{CODE}">original code</a>). This site is not by the authors.'),
    "fr": dict(brand="Graphes et résumés par LLM", menu="Menu", pages="Pages", skip="Aller au contenu", explorer="Explorateur de graphes (en anglais)",
               next="Suite : ", back="Retour à la vue d'ensemble", lang="Langue",
               desc="Reproduction indépendante d'un article sur ce que les résumés par LLM gardent d'un graphe de connaissances, avec de nouveaux tests sur un modèle actuel.",
               source=f'Une vérification indépendante de {PAPER}, de Max Marian et Subati Abulikemu (<a href="{CODE}">code d\'origine</a>). Ce site n\'est pas réalisé par les auteurs.')}
# every word drawn inside a figure, English -> French
FR = {"WordNet": "WordNet", "Freebase": "Freebase", "News, this paper": "Actualité, cet article", "Political events": "Événements politiques", "Family relations": "Liens de parenté", "Medicine": "Médecine", "Implications": "Implications", "List by hub": "Liste par carrefour",
      "Program, then model": "Programme puis modèle", "Program alone": "Programme seul",
      "Drought": "Sécheresse", "Harvest": "Récolte", "Fuel prices": "Prix du carburant", "Transport costs": "Coût du transport",
      "Food prices": "Prix des aliments", "Family budgets": "Budget des familles",
      "Source graph: six boxes joined by six arrows": "Graphe source : six cases reliées par six flèches",
      "Graph redrawn from the summary: four of the six arrows, plus one new arrow":
          "Graphe redessiné d'après le résumé : quatre des six flèches, plus une nouvelle",
      "Comparison: four arrows kept, two lost through transport costs, one added from fuel prices to family budgets":
          "Comparaison : quatre flèches gardées, deux perdues avec le coût du transport, une ajoutée du carburant aux familles",
      "relations kept": "relations gardées", "Reference map": "Carte de référence", "relations recovered": "relations retrouvées", "of": "sur",
      "1. Bigger graphs cover more of the map": "1. Un grand graphe couvre mieux la carte",
      "2. But less of them survives": "2. Mais il survit moins bien",
      "3. So the best result is in between": "3. Le mieux est donc entre les deux",
      "Coverage rises from 10% to 23%": "La couverture monte de 10 % à 23 %",
      "Share surviving falls from 92% to 6%": "La part qui survit tombe de 92 % à 6 %",
      "Share of the map recovered peaks at 32 nodes": "La part de la carte retrouvée culmine à 32 nœuds",
      "Nodes in the source graph": "Nœuds du graphe source",
      "Listed first": "Cité en premier", "Second": "Deuxième", "Third": "Troisième", "Last": "Dernier",
      "Essential ones": "Les essentielles", "Small, with rule": "Petit, avec règle", "Large, with rule": "Grand, avec règle", "Large, summary": "Grand, résumé",
      "No text": "Sans texte", "Paper's summary": "Résumé de l'article", "Guided summary": "Résumé guidé", "Random list": "Liste au hasard", "Grouped list": "Liste groupée",
      "Appears": "Apparaît", "Reverses": "S'inverse", "Two-month reversal": "S'inverse deux mois", "Leaves the news": "Quitte l'actualité",
      "From the monthly graphs": "À partir des graphes mensuels", "From the computed list of changes": "À partir de la liste calculée des changements",
      "theme": "thème", "themes": "thèmes", "Published briefs": "Notes publiées", "Random draw of the same size": "Tirage au hasard de même taille",
      "Observed": "Observé", "Computed before any text": "Calculé avant tout texte", "Observed and computed recovery by graph size": "Part retrouvée, observée et calculée, selon la taille du graphe",
      "Nodes per theme": "Nœuds par thème",
      "Against all 1,960 links: recovery is highest at the largest size.": "Par rapport aux 1 960 liens : la part retrouvée est maximale à la plus grande taille.",
      "Against the 235 strongest links, same texts: recovery peaks at 16 or 32 nodes per theme.": "Par rapport aux 235 liens les plus forts, mêmes textes : le maximum est à 16 ou 32 nœuds par thème.",
      "Observed recovery and random draw by graph size": "Part retrouvée et tirage au hasard selon la taille du graphe",
      "Share of the reference graph recovered, published briefs. The two curves peak at the same graph sizes.":
          "Part de la carte de référence retrouvée, notes publiées. Les deux courbes culminent aux mêmes tailles."}
LANG = "en"


def tr(x):
    return x if LANG == "en" else FR[x]


def pc(v, d=0):
    x = f"{v:.{d}f}"
    return x + "%" if LANG == "en" else x.replace(".", ",") + "\u00a0%"


def spaces(t):
    """French non-breaking spaces, on page text only (drawings are inserted later)."""
    t = re.sub(r" ([:;?!%»$])", "\u00a0\\1", t).replace("« ", "«\u00a0")
    return re.sub(r"(\d) (\d{3})(?!\d)", "\\1\u00a0\\2", t)


# ------------------------------------------------ the small invented example
W, H = 400, 300
POS = {"Drought": (80, 28), "Harvest": (80, 108), "Fuel prices": (250, 28), "Transport costs": (290, 108),
       "Food prices": (171, 190), "Family budgets": (171, 270)}
SRC = [("Drought", "Harvest"), ("Harvest", "Food prices"), ("Fuel prices", "Transport costs"),
       ("Transport costs", "Food prices"), ("Fuel prices", "Food prices"), ("Food prices", "Family budgets")]
LOST = {("Fuel prices", "Transport costs"), ("Transport costs", "Food prices")}
NEW = ("Fuel prices", "Family budgets")


def half(n):
    return len(tr(n)) * 3.8 + 11, 16


def tip(a, b):
    """Point where the line a -> b meets the box of b, a little outside it."""
    (x0, y0), (x1, y1), (w, h) = POS[a], POS[b], half(b)
    dx, dy = x0 - x1, y0 - y1
    t = min((w + 4) / abs(dx) if dx else 9, (h + 4) / abs(dy) if dy else 9)
    return x1 + dx * t, y1 + dy * t


def small_graph(edges, label, hide=()):
    """edges: {(a, b): 'kept' | 'lost' | 'new'}"""
    s = ""
    for (a, b), k in edges.items():
        if (a, b) == NEW:
            d = f"M 303 28 C 410 40, 410 255, {POS[b][0] + half(b)[0] + 4:.0f} 270"
        else:
            x, y = tip(a, b)
            d = f"M {POS[a][0]} {POS[a][1]} L {x:.1f} {y:.1f}"
        s += f'<path class="e {k}" d="{d}" marker-end="url(#a-{k})"/>'
    for n, (x, y) in POS.items():
        w, h = half(n)
        c = " gone" if n in hide else ""
        s += (f'<g class="n{c}"><rect x="{x-w:.1f}" y="{y-h}" width="{2*w:.1f}" height="{2*h}" rx="8"/>'
              f'<text x="{x}" y="{y+5}" text-anchor="middle">{tr(n)}</text></g>')
    return f'<svg class="mini" viewBox="0 0 {W} {H}" role="img" aria-label="{tr(label)}">{s}</svg>'


MARKERS = '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + "".join(
    f'<marker id="a-{k}" class="m {k}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
    f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z"/></marker>' for k in ("kept", "lost", "new")) + "</defs></svg>"


# ------------------------------------------------ drawings of the real graphs
def cloud(pos, back, front, label, w=400, h=400, r=2.2):
    P = np.array(pos) * [w - 20, h - 20] + 10
    seg = lambda E: "".join(f"M{P[a][0]:.0f} {P[a][1]:.0f}L{P[b][0]:.0f} {P[b][1]:.0f}" for a, b in E)
    dots = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}"/>' for x, y in P)
    return (f'<svg class="cloud" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f'<path class="back" d="{seg(back)}"/><path class="front" d="{seg(front)}"/>{dots}</svg>')


def column(xs, ys, title, top, label):
    """One small line chart for the 'why a peak' trio."""
    w, h, l, r, t, b = 300, 220, 14, 14, 26, 44
    X = lambda i: l + 14 + i * (w - l - r - 28) / (len(xs) - 1)
    Y = lambda v: h - b - v / top * (h - t - b)
    s = f'<line x1="{l}" x2="{w-r}" y1="{h-b}" y2="{h-b}" stroke="var(--line)"/>'
    s += f'<polyline fill="none" stroke="var(--published)" stroke-width="2" points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(ys))}"/>'
    k = int(np.argmax(ys))
    for i, v in enumerate(ys):
        s += f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4.5" fill="var(--published)" stroke="var(--bg)" stroke-width="2"/>'
        s += f'<text x="{X(i):.1f}" y="{h-b+18}" text-anchor="middle">{xs[i]}</text>'
        if i in (0, k, len(ys) - 1):
            s += f'<text class="t" x="{X(i):.1f}" y="{Y(v)-10:.1f}" text-anchor="middle">{pc(100*v)}</text>'
    s += f'<text x="{w/2}" y="{h-6}" text-anchor="middle">{tr("Nodes in the source graph")}</text>'
    return f'<figure class="chart"><h3>{tr(title)}</h3><svg viewBox="0 0 {w} {h}" role="img" aria-label="{tr(label)}">{s}</svg></figure>'


def bars(rows, top):
    return '<div class="bars">' + "".join(
        f'<div><span>{tr(n)}</span><i style="width:calc((100% - 14.5rem)*{v/top:.3f})"></i><b>{pc(v)}</b></div>' for n, v in rows) + "</div>"


def drawings(scores):
    P = load()
    D = {"MARKERS": MARKERS}
    allk = {e: "kept" for e in SRC}
    after = {e: "kept" for e in SRC if e not in LOST} | {NEW: "new"}
    cmp_ = {e: "lost" if e in LOST else "kept" for e in SRC} | {NEW: "new"}
    D["EX_SOURCE"] = small_graph(allk, "Source graph: six boxes joined by six arrows")
    D["EX_AFTER"] = small_graph(after, "Graph redrawn from the summary: four of the six arrows, plus one new arrow",
                                hide={"Transport costs"})
    D["EX_COMPARE"] = small_graph(cmp_, "Comparison: four arrows kept, two lost through transport costs, one added from "
                                        "fuel prices to family budgets")
    # 128-node source graph, relations kept under each prompt
    g1 = P["data/s4g32.json"]["g1"]
    E = edge_set(g1["edges"])
    kept = json.loads((HERE / "out_rerun/kept_edges.json").read_text())
    for name, c in (("REAL_SUMMARY", "paper"), ("REAL_LIST", "exhaustive_1000")):
        K = {tuple(e) for e in kept[c]}
        D[name] = cloud(g1["pos"], E - K, K, f"{len(K)} {tr('of')} {len(E)} {tr('relations kept')}")
        D[name + "_N"] = f"{len(K)} {tr('of')} {len(E)}"
    # the big map, with what one 32-node graph recovers of it after the round trip
    g0, c = P["data/g0.json"], P["data/s4g8.json"]
    e0 = np.array(sorted(edge_set(g0["edges"])))
    rep = c["reps"][0]
    b = assign(rep["m_g0_g2s"]["ab"], 45)
    adj = edge_set(rep["g2s"]["edges"])
    hit = [tuple(e) for e in e0 if b[e[0]] >= 0 and b[e[1]] >= 0 and b[e[0]] != b[e[1]]
           and (min(b[e[0]], b[e[1]]), max(b[e[0]], b[e[1]])) in adj]
    assert abs(len(hit) / len(e0) - coverage(e0, b, adj, len(rep["g2s"]["labels"]))) < 1e-9
    D["BIG_MAP"] = cloud(g0["pos"], {tuple(e) for e in e0} - set(hit), hit,
                         f"{tr('Reference map')}: {len(hit)} {tr('of')} {len(e0)} {tr('relations recovered')}", w=820, h=460, r=1.6)
    D["BIG_MAP_N"] = f"{len(hit)} of its {len(e0):,}" if LANG == "en" else f"{len(hit)} de ses {len(e0):,}".replace(",", "\u00a0")
    # why there is a best size: published run, four themes
    cov = pd.read_csv(HERE / "out/g1_coverage.csv").query("Nscope == 4").sort_values("nodes")
    pub = scores[(scores.cond == "published") & (scores.s == 4)].groupby("N")[["rec", "cov"]].mean()
    xs = [int(n) for n in pub.index]
    D["WHY_PEAK"] = ('<div class="trio">'
                     + column(xs, list(cov["cov"]), "1. Bigger graphs cover more of the map", .3, "Coverage rises from 10% to 23%")
                     + column(xs, list(pub.rec), "2. But less of them survives", 1.15, "Share surviving falls from 92% to 6%")
                     + column(xs, list(pub["cov"]), "3. So the best result is in between", .16,
                              "Share of the map recovered peaks at 32 nodes") + "</div>")
    D["ORDER_BARS"] = bars([("Listed first", 47), ("Second", 39), ("Third", 34), ("Last", 25)], 55)
    D["NULL_BUMP"] = null_bump()
    m = pd.read_csv(ROOT / "graph_tests/out/reader_means.csv").query("N == 256 and words == 1000 and writer == 'luna'").set_index(["prompt", "text"])
    a = lambda p, t, c="auc": 100 * m.loc[(p, t), c]
    D["READER_BARS"] = bars([("No text", a("paper", "synthesis", "auc_prior")), ("Paper's summary", a("paper", "synthesis")), ("Guided summary", a("abstract", "synthesis")),
                             ("Random list", a("paper", "random list")), ("Grouped list", a("paper", "grouped list"))], 100)
    m = pd.read_csv(ROOT / "graph_tests/out/maths_means.csv").query("world == 'invented'").set_index(["prompt", "text"]).derivable * 100
    D["LOGIC_BARS"] = bars([("Paper's summary", m["paper", "paper"]), ("Guided summary", m["abstract", "abstract"]), ("Random list", m["paper", "random list"]), ("Essential ones", m["paper", "program"])], 105)
    m = pd.read_csv(ROOT / "graph_tests/out/maths_added.csv").groupby(["writer", "prompt"]).derivable.mean() * 100
    D["LOGIC_RULE_BARS"] = bars([("Small, with rule", m["luna", "chain"]), ("Large, summary", m["terra", "paper"]), ("Large, with rule", m["terra", "chain"])], 105)
    D["EVOLVING_BARS"] = evolving_bars()
    D["LINK_PAIRS"] = link_pairs()
    D["PEAK_BROAD"], D["PEAK_STRONG"] = (predicted_peak(k) for k in ("broad", "strong"))
    c = pd.read_csv(ROOT / "graph_tests/out/condense_summary.csv").set_index("graph"); e = pd.read_csv(ROOT / "graph_tests/out/events.csv").groupby("graph").excess_names.mean() * 100; x = (c.saving - c.saving_control) * 100
    D["REGULAR_BARS"] = bars([("News, this paper", x["news, 256 nodes"]), ("WordNet", x["WN18RR"]), ("Political events", e["events, year"]), ("Freebase", x["FB15k-237"]), ("Family relations", x["Kinship, one relation"]),
                              ("Medicine", x["UMLS"]), ("Implications", x["implications"])], 70)
    r = pd.read_csv(ROOT / "graph_tests/out/rules_qwen35.csv").query("moved == 0.1").groupby("text").auc.mean() * 100
    D["RULE_BARS"] = bars([("Paper's summary", r["paper"]), ("Guided summary", r["guided"]), ("List by hub", r["hub list"]), ("Program, then model", r["condensed first"]), ("Program alone", r["program"])], 105)
    return D


def evolving_bars():
    """Share of planted changes reported correctly, main writer, by type of change."""
    d = pd.read_csv(ROOT / "evolution/out/rates.csv")
    d = d[d.writer == "luna"].groupby(["cond", "type"]).kept.mean() * 100
    names = (("Appears", "appears"), ("Reverses", "reverses"), ("Two-month reversal", "episode"), ("Leaves the news", "vanishes"))
    return "".join(f"<h3>{tr(t)}</h3>" + bars([(n, round(d[c, k])) for n, k in names], 70)
                   for t, c in (("From the monthly graphs", "snapshots"), ("From the computed list of changes", "log")))


def predicted_peak(ref):
    """Recovery on the 2018 events, one panel per writer: observed, and computed before the texts were written."""
    o, p = (pd.read_csv(ROOT / f"peak_test/out/{f}.csv").groupby(["ref", "writer", "g"]).recovery.mean()[ref] for f in ("scores", "predictions"))
    w, h, l, r, t, b = 400, 230, 44, 14, 30, 44; ticks = (0, .1, .2) if ref == "broad" else (0, .1, .2, .3); top = .21 if ref == "broad" else .38; xs = [4, 8, 16, 32, 64]; out = ""
    X = lambda i: l + 6 + i * (w - l - r - 12) / 4
    Y = lambda v: h - b - v / top * (h - t - b)
    for k, name in (("deepseek", "deepseek-4-1-flash"), ("qwen35", "qwen4-35b-moe"), ("mistral", "mistral-5-nano"), ("gemma", "gemma4-26b-moe")):
        g = f'<text class="t" x="{l}" y="16">{name}</text>'
        for v in ticks:
            g += f'<line x1="{l}" x2="{w-r}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="var(--line)"/><text x="{l-8}" y="{Y(v)+4:.1f}" text-anchor="end">{pc(100*v)}</text>'
        for i, n in enumerate(xs):
            g += f'<text x="{X(i):.1f}" y="{h-b+20}" text-anchor="middle">{n}</text>'
        g += f'<text x="{(l+w-r)/2}" y="{h-4}" text-anchor="middle">{tr("Nodes per theme")}</text>'
        for d, c, dash in ((p, "paper", ' stroke-dasharray="6 4"'), (o, "published", "")):
            g += f'<polyline fill="none" stroke="var(--{c})" stroke-width="2"{dash} points="{" ".join(f"{X(i):.1f},{Y(d[k, n]):.1f}" for i, n in enumerate(xs))}"/>'
            for i, n in enumerate(xs):
                g += f'<circle cx="{X(i):.1f}" cy="{Y(d[k, n]):.1f}" r="4.5" fill="var(--{c})" stroke="var(--bg)" stroke-width="2"><title>{n}: {pc(100*d[k, n], 1)}</title></circle>'
        out += f'<div class="chart"><svg viewBox="0 0 {w} {h}" role="img" aria-label="{tr("Observed and computed recovery by graph size")}, {name}">{g}</svg></div>'
    cap = "Against all 1,960 links: recovery is highest at the largest size." if ref == "broad" else "Against the 235 strongest links, same texts: recovery peaks at 16 or 32 nodes per theme."
    return (f'<div class="legend k2"><span class="o">{tr("Observed")}</span><span class="r">{tr("Computed before any text")}</span></div>'
            f'<figure><div class="grid">{out}</div><figcaption>{tr(cap)}</figcaption></figure>')


def link_pairs():
    """Titles that hold two topics, per window of 4 weeks, against the number expected by chance."""
    z = np.load(ROOT / "evolution/links/out/counts.npz"); names = list(z["names"]); T = {"en": ("Together in a title", "Expected by chance", "Titles in 4 weeks, from August 2025 to December 2026", ("Oil and inflation", "AI and stock listings")), "fr": ("Ensemble dans un titre", "Attendu par hasard", "Titres en 4 semaines, d'août 2025 à décembre 2026", ("Pétrole et inflation", "IA et introductions en bourse"))}[LANG]
    w, h, l, r, t, b = 400, 230, 44, 14, 30, 30; out = ""; X = lambda i: l + 6 + i * (w - l - r - 12) / 17
    for (a, c), name, top, ticks in ((("oil", "inflation"), T[3][0], 30, (0, 10, 20, 30)), (("AI", "listings"), T[3][1], 165, (0, 50, 100, 150))):
        i, j = names.index(a), names.index(c); Y = lambda v: h - b - v / top * (h - t - b); g = f'<text class="t" x="{l}" y="16">{name}</text>'
        for v in ticks:
            g += f'<line x1="{l}" x2="{w-r}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="var(--line)"/><text x="{l-8}" y="{Y(v)+4:.1f}" text-anchor="end">{v}</text>'
        for n in range(0, 18, 4):
            d = pd.Timestamp("2025-08-04") + pd.Timedelta(weeks=4 * n); g += f'<text x="{X(n):.1f}" y="{h-b+20}" text-anchor="middle">{d.month:02d}/{d.year % 100}</text>'
        for key, col, dash, q in (("expected", "paper", ' stroke-dasharray="6 4"', T[1]), ("together", "published", "", T[0])):
            y = z[key].sum(1)[:, i, j]; g += f'<polyline fill="none" stroke="var(--{col})" stroke-width="2"{dash} points="{" ".join(f"{X(n):.1f},{Y(v):.1f}" for n, v in enumerate(y))}"/>'
            for n, v in enumerate(y):
                d = pd.Timestamp("2025-08-04") + pd.Timedelta(weeks=4 * n); g += f'<circle cx="{X(n):.1f}" cy="{Y(v):.1f}" r="4" fill="var(--{col})" stroke="var(--bg)" stroke-width="2"><title>{d:%d/%m/%Y}, {q}: {v:.0f}</title></circle>'
        out += f'<div class="chart"><svg viewBox="0 0 {w} {h}" role="img" aria-label="{name}: {T[0]}, {T[1]}">{g}</svg></div>'
    return f'<div class="legend k2"><span class="o">{T[0]}</span><span class="r">{T[1]}</span></div><figure><div class="grid">{out}</div><figcaption>{T[2]}.</figcaption></figure>'


def null_bump():
    """Published recovery and the random draw, one panel per number of themes."""
    d = pd.read_csv(ROOT / "exploration/out/null_bump.csv")
    w, h, l, r, t, b, top = 400, 250, 44, 14, 30, 44, .15
    out = ""
    for s, x in d.groupby("themes"):
        X = lambda i: l + i * (w - l - r) / (len(x) - 1)
        Y = lambda v: h - b - v / top * (h - t - b)
        g = f'<text class="t" x="{l}" y="16">{s} {tr("themes" if s > 1 else "theme")}</text>'
        for v in (0, .05, .1, .15):
            g += (f'<line x1="{l}" x2="{w-r}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="var(--line)"/>'
                  f'<text x="{l-8}" y="{Y(v)+4:.1f}" text-anchor="end">{pc(100*v)}</text>')
        for i, n in enumerate(x.N):
            g += f'<text x="{X(i):.1f}" y="{h-b+20}" text-anchor="middle">{n}</text>'
        g += f'<text x="{(l+w-r)/2}" y="{h-4}" text-anchor="middle">{tr("Nodes in the source graph")}</text>'
        for col, c in (("kept_random", "paper"), ("observed", "published")):
            g += f'<polyline fill="none" stroke="var(--{c})" stroke-width="2" points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(x[col]))}"/>'
            for i, (n, v) in enumerate(zip(x.N, x[col])):
                g += (f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4.5" fill="var(--{c})" stroke="var(--bg)" stroke-width="2">'
                      f'<title>{n}: {pc(100*v, 1)}</title></circle>')
        out += f'<div class="chart"><svg viewBox="0 0 {w} {h}" role="img" aria-label="{tr("Observed recovery and random draw by graph size")}, {s}">{g}</svg></div>'
    return (f'<div class="legend k2"><span class="o">{tr("Published briefs")}</span><span class="r">{tr("Random draw of the same size")}</span></div>'
            f'<figure><div class="grid">{out}</div><figcaption>'
            + tr("Share of the reference graph recovered, published briefs. The two curves peak at the same graph sizes.") + "</figcaption></figure>")


# ------------------------------------------------ pages
def menu(cur, up):
    out, op = "", False
    for f, label, *_ in PAGES[LANG]:
        if f is None:
            out += ("</ul>" if op else "") + f"<p>{label}</p><ul>"
            op = True
        else:
            if not op:
                out += "<ul>"; op = True
            here = ' aria-current="page"' if f == cur else ""
            out += f'<li><a href="{f}.html"{here}>{label}</a></li>'
    return out + f'<li><a href="{up}dashboard/graph_linkage_explorer.html">{UI[LANG]["explorer"]}</a></li><li><a href="admin.html">Admin</a></li></ul>'


def build(scores):
    ui, up = UI[LANG], "" if LANG == "en" else "../"
    out = ROOT if LANG == "en" else ROOT / LANG
    out.mkdir(exist_ok=True)
    fix = spaces if LANG == "fr" else (lambda t: t)
    D = drawings(scores)
    real = [p for p in PAGES[LANG] if p[0]]
    for i, (f, label, title, intro) in enumerate(real):
        body = fix((HERE / "site" / LANG / f"{f}.html").read_text(encoding="utf-8"))
        body = re.sub(r'(href|src)="(dashboard|reproduction|exploration)/', rf'\1="{up}\2/', body)
        body = re.sub(r"\{\{(\w+)\}\}", lambda m: D[m[1]], body)
        nxt = (f'<a href="{real[i+1][0]}.html">{ui["next"]}{real[i+1][1]}</a>' if i + 1 < len(real) else
               f'<a href="index.html">{ui["back"]}</a>')
        js = f'<script src="{up}assets/data.js"></script><script src="{up}assets/site.js"></script>' if 'id="c1"' in body else ""
        head = title if f == "index" else f"{title} | {ui['brand']}"
        lead = f'<p class="lead">{intro}</p>' if intro else ""
        href = {"en": f"{f}.html" if LANG == "en" else f"../{f}.html", "fr": f"fr/{f}.html" if LANG == "en" else f"{f}.html"}
        switch = "".join(f'<a href="{href[c]}" lang="{c}" hreflang="{c}" title="{n}"{" aria-current=" + chr(34) + "true" + chr(34) if c == LANG else ""}>{c.upper()}</a>'
                         for c, n in (("fr", "Français"), ("en", "English")))
        (out / f"{f}.html").write_text(f"""<!doctype html>
<html lang="{LANG}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{fix(head)}</title>
<meta name="description" content="{fix(intro or ui['desc'])}">
<link rel="alternate" hreflang="en" href="{href['en']}"><link rel="alternate" hreflang="fr" href="{href['fr']}">
<link rel="stylesheet" href="{up}assets/site.css"></head><body>
<a class="skip" href="#main">{ui['skip']}</a>
<div class="shell">
<nav class="side" aria-label="{ui['pages']}"><a class="brand" href="index.html">{ui['brand']}</a>{fix(menu(f, up))}</nav>
<div class="bar"><details class="top"><summary>{ui['menu']}{fix(' : ') if LANG == 'fr' else ': '}{fix(label)}</summary><nav aria-label="{ui['pages']}">{fix(menu(f, up))}</nav></details>
<div class="lang" role="group" aria-label="{ui['lang']}">{switch}</div></div>
<main id="main"><h1>{fix(title)}</h1>
{fix(lead)}
{body}
<p class="pager">{fix(nxt)}</p>
<footer>{fix(ui['source'])}</footer></main></div>{js}</body></html>
""", encoding="utf-8")


def main():
    global LANG
    d = pd.read_csv(HERE / "out_rerun/scores.csv")
    g = (d.groupby(["cond", "s", "N"])
         .agg(cov=("cov", "mean"), lo=("cov", "min"), hi=("cov", "max"), rec=("rec", "mean"))
         .reset_index().round(4))
    data = {c: x.drop(columns="cond").to_dict("records") for c, x in g.groupby("cond")}
    (ROOT / "assets").mkdir(exist_ok=True)
    (ROOT / "assets/data.js").write_text("const D=" + json.dumps(data) + ";\n")
    for LANG in ("en", "fr"):
        build(d)
        print(LANG, "built")


if __name__ == "__main__":
    main()
