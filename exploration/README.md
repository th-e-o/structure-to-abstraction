# Études exploratoires

Lancées le 29/12/2026, sans appel d'API, sur les données déjà publiées : graphes TNL de
`dashboard/graph_linkage_explorer.html` (20 tailles, 3 répétitions) et tableaux de `experiments/`.
Analyses choisies après lecture des données, donc à confirmer sur de nouvelles notes.

```bash
pip install -r requirements.txt scipy networkx
python exploration/explore.py && python exploration/explore2.py && python exploration/explore3.py
python exploration/make_figure.py
```

N = nœuds du graphe source G1. G0 = graphe du corpus. G2 = graphe relu dans la note.

## Mesuré

**1. Le maximum apparaît sans hypothèse d'abstraction.** Témoin : garder au hasard, dans G1, autant de
relations que la note en restitue. Il atteint son maximum aux mêmes tailles que le score observé, pour
1, 2, 3 et 4 thèmes (32, 16, 24, 32 nœuds) ; corrélation 0,90 sur 20 tailles. Le témoin prend le nombre
de relations restituées comme donné : il n'explique pas pourquoi ce nombre baisse. `out/null_bump.csv`

![Score observé et témoin au hasard](out/null_bump.png)

**2. Mais les grandes notes font mieux que le hasard.** À 4 thèmes et 256 nœuds : 4,9 % du corpus
retrouvé contre 1,3 % pour le témoin (128 nœuds : 8,3 % contre 4,5 %). Les relations gardées couvrent plus de corpus (2,5 %), et le reste
vient de relations nouvelles ou de libellés reformulés.

**3. La taille du maximum dépend du seuil de similarité.** `out/threshold_peaks.csv`

| Seuil | 1 thème | 2 thèmes | 3 thèmes | 4 thèmes |
|---|---|---|---|---|
| 0,35 | 8 | 16 | 12 | 16 |
| 0,45 (publié) | 32 | 16 | 24 | 32 |
| 0,55 | 32 | 64 | 48 | 32 |
| 0,70 | 32 | 64 | 48 | 64 |

La baisse aux plus grandes tailles subsiste à tous les seuils testés. Au seuil publié, elle résiste au
rééchantillonnage (4 thèmes : 4 à 11 points entre le maximum et 256 nœuds), mais la position du maximum
est moins sûre : 62 % des tirages donnent 32 nœuds pour 1 thème, 87 % pour 4 thèmes. `out/bootstrap_peak.csv`

**4. Score proche du hasard pour les graphes de concepts.** Scores publiés de bout en bout, moyenne sur
20 tailles : TNL 7,1 % contre 2,2 % au hasard ; ACG 4,7 % contre 3,2 % ; DCG 1,9 % contre 1,3 %.
`out/chance_all_arms.csv`

**5. Une partie de la perte vient de l'extracteur.** À 256 nœuds, une note cite dans une même phrase les
deux bouts de 96 relations sources ; l'extraction en une passe en retrouve 25, celle en trois passes 40.
Être cité ensemble ne suffit pas : sur 20 paires manquées relues, 5 sont clairement affirmées (à 64 nœuds,
environ 8 sur 20). Estimation grossière : environ 45 relations écrites à 256 nœuds contre environ 90 à
64 nœuds. La baisse est donc réelle, mais surestimée. Relecture faite par un modèle, un seul lecteur,
non aveugle. `out/extractor_free.csv`

**6. Répéter la même consigne aide peu.** À 256 nœuds, trois notes réunies retrouvent 14 % des relations,
contre 6 % pour une seule. Leur recouvrement est 6 fois celui de tirages indépendants : le modèle
garde les mêmes relations. `out/repetition_union.csv`

**7. L'ordre dans la consigne pourrait compter.** À 256 nœuds, 17 % des relations internes du premier
thème sont gardées, contre 1 à 4 % pour les trois autres. L'ordre est confondu avec le sujet du thème : non tranché.
`out/position_theme.csv`

**8. Les relations nouvelles relient souvent des nœuds voisins.** À 4 thèmes et 64 à 256 nœuds, 28 à
63 % d'entre elles relient deux nœuds à distance 2 dans G1, soit environ deux fois plus que des paires témoins.
Compatible avec une composition de relations, mais aussi avec des erreurs de rattachement des libellés.
`out/new_relations_distance.csv`

**9. La part jugée abstraite baisse avec la taille.** 49 %, 43 %, 36 % ; p = 0,048 en permutant les notes
entières. La baisse vient des graphes de concepts ; elle n'est pas nette pour TNL (55 %, 50 %, 50 %).

## Résultats nuls

- **Doublons de libellés dans G1** (« strait of hormuz » deux fois) : au plus 4 % des relations perdues, effet négligeable.
- **Découper par thème**, à nombre de mots par thème comparable : pas de gain régulier. Avec 64 nœuds par thème,
  33 % des relations gardées avec une note dédiée de 600 mots, 31 % dans une note de 2 000 mots sur 4 thèmes.
  Mesuré sur un seul thème, le premier de la consigne. `out/split_by_theme.csv`
- **Degré des nœuds** : il ne prédit pas quelles relations survivent. `out/edge_selection.csv`

## Interprétation

Les données TNL s'expliquent d'abord par deux effets : un grand graphe couvre plus de corpus, et une note de
longueur fixe en restitue moins de relations. Elles ne demandent pas un changement de régime vers l'abstraction.
Le signal le plus intéressant pour l'abstraction est le point 2 : ce que gardent les grandes notes n'est pas quelconque.

## À explorer

1. Permuter l'ordre des thèmes et des relations dans la consigne, à contenu identique.
2. Comparer au témoin au hasard chaque nouveau modèle et chaque nouvelle consigne.
3. Demander pour chaque relation source si la note l'affirme, au lieu d'extraire puis d'apparier des libellés.
4. Faire annoter l'abstraction par deux humains, en aveugle, avec des paires témoins à distance 2.
5. Donner à chaque note les relations que les précédentes ont omises, au lieu de répéter la même consigne.
6. Refaire l'analyse sur un second corpus, avec un protocole fixé à l'avance.
