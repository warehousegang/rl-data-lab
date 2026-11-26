"""Inter-rater agreement. Stdlib only, small enough to read in one sitting.

Which one to use:
  percent agreement   easy to explain, but inflated when one label dominates
  Cohen's kappa       two raters, corrects for chance; weighted versions for ordinal scales
  Fleiss' kappa       many raters, every item rated by the same number of raters
  Krippendorff alpha  any number of raters, missing ratings allowed, nominal/ordinal/interval.
                      The usual default for real labeling pipelines with uneven overlap.

Rough reading guide often quoted (it is a convention, not a law): alpha >= 0.8 reliable,
0.667-0.8 usable for tentative conclusions, below that the rubric or training needs work.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import permutations


def percent_agreement(a: list, b: list) -> float:
    assert len(a) == len(b) and a
    return sum(x == y for x, y in zip(a, b)) / len(a)


def cohen_kappa(a: list, b: list, weights: str | None = None) -> float:
    """Cohen's kappa for two raters. weights: None (nominal), 'linear' or 'quadratic' (ordinal)."""
    assert len(a) == len(b) and a
    cats = sorted(set(a) | set(b))
    idx = {c: i for i, c in enumerate(cats)}
    n, k = len(a), len(cats)
    obs = [[0.0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[idx[x]][idx[y]] += 1
    row = [sum(r) for r in obs]
    col = [sum(obs[i][j] for i in range(k)) for j in range(k)]

    def w(i, j):
        if weights is None:
            return 0.0 if i == j else 1.0
        d = abs(i - j) / max(1, k - 1)
        return d if weights == "linear" else d * d

    num = sum(w(i, j) * obs[i][j] for i in range(k) for j in range(k)) / n
    den = sum(w(i, j) * row[i] * col[j] for i in range(k) for j in range(k)) / (n * n)
    return 1.0 if den == 0 else 1.0 - num / den


def fleiss_kappa(table: list[list[int]]) -> float:
    """table[item][category] = number of raters who chose that category. Equal raters per item."""
    n_items = len(table)
    n_raters = sum(table[0])
    assert all(sum(r) == n_raters for r in table), "Fleiss needs the same number of raters per item"
    p_j = [sum(r[j] for r in table) / (n_items * n_raters) for j in range(len(table[0]))]
    p_i = [(sum(c * c for c in r) - n_raters) / (n_raters * (n_raters - 1)) for r in table]
    p_bar = sum(p_i) / n_items
    p_e = sum(p * p for p in p_j)
    return 1.0 if p_e == 1 else (p_bar - p_e) / (1 - p_e)


def krippendorff_alpha(units: dict, level: str = "nominal") -> float:
    """units: {unit_id: [value, value, ...]} (one value per rater who rated it; others omitted).

    level: 'nominal', 'ordinal' or 'interval'. Units with fewer than 2 values are ignored.
    """
    # coincidence matrix
    o: dict = defaultdict(float)
    for vals in units.values():
        m = len(vals)
        if m < 2:
            continue
        for c, k in permutations(vals, 2):
            o[(c, k)] += 1.0 / (m - 1)
    if not o:
        return float("nan")      # no unit has 2+ ratings: agreement is undefined, not perfect
    values = sorted({c for c, _ in o} | {k for _, k in o})
    if len(values) < 2:
        return 1.0
    n_c = Counter()
    for (c, _k), v in o.items():
        n_c[c] += v
    n = sum(n_c.values())

    if level == "nominal":
        def d2(c, k):
            return 0.0 if c == k else 1.0
    elif level == "interval":
        def d2(c, k):
            return float(c - k) ** 2
    elif level == "ordinal":
        rank = {v: i for i, v in enumerate(values)}

        def d2(c, k):
            lo, hi = sorted((rank[c], rank[k]))
            s = sum(n_c[values[g]] for g in range(lo, hi + 1))
            return (s - (n_c[c] + n_c[k]) / 2.0) ** 2
    else:
        raise ValueError(level)

    d_o = sum(v * d2(c, k) for (c, k), v in o.items())
    d_e = sum(n_c[c] * n_c[k] * d2(c, k) for c in values for k in values)
    if d_e == 0:
        return 1.0
    return 1.0 - (n - 1) * d_o / d_e
