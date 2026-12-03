"""EOF-PFT retrieval after Xi et al. (2020).

1. Each Rrs spectrum is standardized by its own spectral mean and standard deviation.
2. The standardized training matrix X (samples x bands) is decomposed X = U S V^T.
3. Scores of any spectrum are its standardized values projected on V, scaled by S^-1.
4. log10(PFT) is regressed on the scores with stepwise AIC selection (Gaussian GLM = OLS).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


def standardize_spectra(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return per-spectrum standardized spectra and the spectral means."""
    X = np.asarray(X, dtype=float)
    mu = X.mean(axis=1, keepdims=True)
    sd = X.std(axis=1, keepdims=True)
    sd[sd == 0] = np.nan
    return (X - mu) / sd, mu[:, 0]


@dataclass
class EOF:
    min_singular_ratio: float = 1e-4
    V: np.ndarray | None = None
    s: np.ndarray | None = None

    def fit(self, X: np.ndarray) -> "EOF":
        Z, _ = standardize_spectra(X)
        Z = Z[np.isfinite(Z).all(axis=1)]
        _, s, vt = np.linalg.svd(Z, full_matrices=False)
        keep = s >= self.min_singular_ratio * s[0]
        self.s, self.V = s[keep], vt[keep].T
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        Z, _ = standardize_spectra(X)
        return Z @ self.V / self.s

    def explained_variance(self) -> np.ndarray:
        return self.s**2 / np.sum(self.s**2)


def _ols(Xd: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, float]:
    beta, *_ = np.linalg.lstsq(Xd, y, rcond=None)
    rss = float(np.sum((y - Xd @ beta) ** 2))
    return beta, rss


def _aic(rss: float, n: int, k: int) -> float:
    return n * np.log(max(rss, 1e-300) / n) + 2 * k


@dataclass
class StepwiseGLM:
    """Bidirectional stepwise OLS minimizing AIC (intercept always kept)."""

    max_steps: int = 100
    selected: list[int] = field(default_factory=list)
    coef: np.ndarray | None = None
    aic: float | None = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> "StepwiseGLM":
        n, p = X.shape
        ones = np.ones((n, 1))

        def score(cols):
            Xd = np.hstack([ones, X[:, cols]]) if cols else ones
            beta, rss = _ols(Xd, y)
            return _aic(rss, n, Xd.shape[1]), beta

        current = []
        best_aic, best_beta = score(current)
        for _ in range(self.max_steps):
            moves = [current + [j] for j in range(p) if j not in current]
            moves += [[c for c in current if c != j] for j in current]
            results = [(score(sorted(m)), sorted(m)) for m in moves]
            if not results:
                break
            (aic, beta), cols = min(results, key=lambda r: r[0][0])
            if aic >= best_aic - 1e-9:
                break
            best_aic, best_beta, current = aic, beta, cols
        self.selected, self.coef, self.aic = current, best_beta, best_aic
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        Xd = np.hstack([np.ones((X.shape[0], 1)), X[:, self.selected]])
        return Xd @ self.coef


def loading_similarity(V_ref: np.ndarray, V: np.ndarray, k: int) -> np.ndarray:
    """|cosine| between the first k loading vectors of two EOF fits (sign-invariant)."""
    k = min(k, V_ref.shape[1], V.shape[1])
    a = V_ref[:, :k] / np.linalg.norm(V_ref[:, :k], axis=0)
    b = V[:, :k] / np.linalg.norm(V[:, :k], axis=0)
    return np.abs(np.sum(a * b, axis=0))
