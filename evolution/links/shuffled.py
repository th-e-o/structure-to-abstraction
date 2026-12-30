"""One shuffled copy of the data, for the false alarms (own module so that it can run in parallel)."""
import numpy as np

import links


def one(a):
    M, wk, half, src, s = a; return links.alarms(*links.counts(links.shuffle(M, wk, src, np.random.default_rng(s)), wk, half, src))
