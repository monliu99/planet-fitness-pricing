"""Linear OLS / 2SLS with absorbed fixed effects and cluster-robust standard errors (numpy only).

Fixed effects are removed by alternating projections (Frisch-Waugh-Lovell), so any number of FE dimensions works.
Checked against known parameters on simulated data in d2_sim_check.py.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd


def demean(arrays: np.ndarray, fe_codes: list[np.ndarray], tol: float = 1e-10, max_iter: int = 10_000) -> np.ndarray:
    """Remove every fixed effect in `fe_codes` from each column of `arrays` (n x k)."""
    x = np.array(arrays, dtype=float, copy=True)
    if not fe_codes:
        return x - x.mean(axis=0)
    counts = [np.bincount(c) for c in fe_codes]
    for _ in range(max_iter):
        biggest = 0.0
        for c, n in zip(fe_codes, counts):
            means = np.vstack([np.bincount(c, weights=x[:, j]) for j in range(x.shape[1])]).T / n[:, None]
            x -= means[c]
            biggest = max(biggest, np.abs(means).max())
        if biggest < tol:
            return x
    raise RuntimeError("fixed-effect demeaning did not converge")


@dataclass
class Fit:
    names: list[str]
    coef: np.ndarray
    se: np.ndarray
    n: int
    n_clusters: int
    first_stage_f: float | None
    first_stage_coef: dict | None

    def table(self) -> pd.DataFrame:
        return pd.DataFrame({"coef": self.coef, "se": self.se}, index=self.names)


def _cluster_vcov(xhat: np.ndarray, u: np.ndarray, cluster: np.ndarray, bread: np.ndarray) -> np.ndarray:
    n, k = xhat.shape
    g = np.unique(cluster).size
    scores = xhat * u[:, None]
    sums = np.vstack([np.bincount(cluster, weights=scores[:, j], minlength=cluster.max() + 1)
                      for j in range(k)]).T
    meat = sums.T @ sums
    adj = g / (g - 1) * (n - 1) / (n - k)
    return adj * bread @ meat @ bread


def fit(df: pd.DataFrame, y: str, exog: list[str], endog: list[str] | None = None,
        instruments: list[str] | None = None, fe: list[str] | None = None, cluster: str | None = None) -> Fit:
    """OLS if `endog` is empty, else 2SLS with `instruments` excluded. Returns coefficients on exog + endog."""
    endog, instruments, fe = endog or [], instruments or [], fe or []
    cols = [y] + exog + endog + instruments
    d = df.dropna(subset=cols + fe + ([cluster] if cluster else []))
    fe_codes = [pd.factorize(d[f])[0] for f in fe]
    m = demean(d[cols].to_numpy(), fe_codes)
    yv = m[:, 0]
    X = m[:, 1:1 + len(exog) + len(endog)]
    Z = np.column_stack([m[:, 1:1 + len(exog)], m[:, 1 + len(exog) + len(endog):]]) if endog else X
    cl = pd.factorize(d[cluster])[0] if cluster else np.arange(len(d))

    if endog:
        pi = np.linalg.lstsq(Z, X, rcond=None)[0]
        xhat = Z @ pi
    else:
        xhat = X
    bread = np.linalg.inv(xhat.T @ X)
    b = bread @ xhat.T @ yv
    u = yv - X @ b
    V = _cluster_vcov(xhat, u, cl, np.linalg.inv(xhat.T @ xhat))

    f_stat, fs_coef = None, None
    if endog:
        # First stage for the (first) endogenous variable: cluster-robust Wald F on the excluded instruments
        x1 = X[:, len(exog)]
        fs_bread = np.linalg.inv(Z.T @ Z)
        g1 = fs_bread @ Z.T @ x1
        V1 = _cluster_vcov(Z, x1 - Z @ g1, cl, fs_bread)
        idx = np.arange(len(exog), Z.shape[1])
        gi = g1[idx]
        f_stat = float(gi @ np.linalg.inv(V1[np.ix_(idx, idx)]) @ gi / len(idx))
        fs_coef = {name: (float(g1[i]), float(np.sqrt(V1[i, i]))) for name, i in zip(instruments, idx)}

    return Fit(exog + endog, b, np.sqrt(np.diag(V)), len(d), np.unique(cl).size, f_stat, fs_coef)
