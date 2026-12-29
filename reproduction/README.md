# Reproduction check

Run on 2026-12-29 with Python 3.13, numpy 2.5, pandas 3.1, without an API key.

```bash
pip install -r requirements.txt
python reproduction/recompute_from_explorer.py     # about 3 seconds
```

**1. Published scripts.** `export_figdata.py` regenerates its 10 tables and `_index.csv` byte for
byte (`git diff` is empty). `make_fig3.py`, `peaks_fig.py`, `xm_extractors_paperstyle.py` and
`make_fig6.py` all run and draw Figures 3 to 6. This only checks the last step, from scores to figures.

**2. Scores recomputed from the graphs.** `graph_linkage_explorer.html` holds the TNL graphs G0, G1
and G2, the briefs and the label matches. `recompute_from_explorer.py` scores them again with
independent code and compares the result with the published tables (`out/comparison.csv`).

| Quantity (20 TNL cells) | Mean absolute difference | Published mean |
|---|---|---|
| Recovery G2 to G0 | 0.0004 | 0.071 |
| Coverage G1 to G0 | 0.0006 | 0.117 |
| Recall G2 to G1 | 0.0006 | 0.678 |
| Precision G2 to G1 | 0.0017 | 0.783 |
| Relations k | 0.17 | 54 |

The peak falls on the same graph size as published for 1, 2, 3 and 4 themes (32, 16, 24, 32 nodes).

Known sources of difference:
- The explorer rounds cosines to 1/100, so matches near the 0.45 threshold can flip.
- For the chunked extractor, published scores only match against labels kept by the admission
  rule; the explorer stores matches against all labels.
- Published 1000-word rows of `extractor_control_length.csv` use other briefs than the explorer,
  so they are left out of the comparison.

**3. The ~100-relation ceiling depends on the extractor.** Four themes, 256-node G1, 407 edges
(`k` = distinct G1 node pairs asserted by G2):

| Extractor | Brief | k | Recall of G1 edges | Precision |
|---|---|---|---|---|
| Single pass | 1000 words | 62 | 6 % | 36 % |
| Single pass | 2000 words | 113 | 12 % | 42 % |
| Chunked, 3 passes | 1000 words | 141 | 9 % | 26 % |
| Chunked, 3 passes | 2000 words | 258 | 18 % | 29 % |

**Not checked:** the ACG and DCG graphs, the cross-model runs and the Table 1 judge labels, whose
raw data is not in the repository. Nothing here re-runs a language model or the label embeddings.
