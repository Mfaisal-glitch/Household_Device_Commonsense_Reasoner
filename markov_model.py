"""
First-order Markov model over symbolic device states.

    P(S_{t+1} = j | S_t = i)                      (global chain)
    P(S_{t+1} = j | S_t = i, period(t) = p)       (period-conditioned chains)

Probabilities are Maximum-Likelihood estimates with Laplace (add-alpha) smoothing.
"""
from __future__ import annotations

from typing import Dict, Iterable, Optional

import numpy as np
import pandas as pd

from .data_prep import PERIODS, STATES

IDX = {s: i for i, s in enumerate(STATES)}


class MarkovModel:
    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        n = len(STATES)
        self.counts = np.zeros((n, n))
        self.period_counts = {p: np.zeros((n, n)) for p in PERIODS}
        self.P = np.full((n, n), 1.0 / n)
        self.P_period = {p: self.P.copy() for p in PERIODS}

    # ------------------------------------------------------------------ fit
    def fit(self, states: Iterable[str], periods: Iterable[str]) -> "MarkovModel":
        s = [IDX[x] for x in states]
        per = list(periods)
        for t in range(len(s) - 1):
            self.counts[s[t], s[t + 1]] += 1
            self.period_counts[per[t]][s[t], s[t + 1]] += 1
        self.P = self._normalise(self.counts)
        self.P_period = {p: self._normalise(c) for p, c in self.period_counts.items()}
        return self

    def _normalise(self, c: np.ndarray) -> np.ndarray:
        c = c + self.alpha
        return c / c.sum(axis=1, keepdims=True)

    # -------------------------------------------------------------- queries
    def matrix(self, period: Optional[str] = None) -> np.ndarray:
        return self.P if period is None else self.P_period[period]

    def next_dist(self, state: str, period: Optional[str] = None) -> Dict[str, float]:
        row = self.matrix(period)[IDX[state]]
        return {s: float(row[i]) for i, s in enumerate(STATES)}

    def n_step_dist(self, state: str, n: int, period: Optional[str] = None) -> Dict[str, float]:
        m = np.linalg.matrix_power(self.matrix(period), max(1, n))
        row = m[IDX[state]]
        return {s: float(row[i]) for i, s in enumerate(STATES)}

    def stationary(self, period: Optional[str] = None) -> Dict[str, float]:
        w, v = np.linalg.eig(self.matrix(period).T)
        k = np.argmin(np.abs(w - 1.0))
        pi = np.real(v[:, k])
        pi = pi / pi.sum()
        return {s: float(pi[i]) for i, s in enumerate(STATES)}

    def expected_duration_minutes(self, state: str, period: Optional[str] = None) -> float:
        """Mean sojourn time: 1 / (1 - P_ii) steps of 10 minutes."""
        pii = self.matrix(period)[IDX[state], IDX[state]]
        return 10.0 / (1.0 - pii)

    def table(self, period: Optional[str] = None) -> pd.DataFrame:
        return pd.DataFrame(self.matrix(period), index=STATES, columns=STATES)

    def count_table(self) -> pd.DataFrame:
        return pd.DataFrame(self.counts.astype(int), index=STATES, columns=STATES)

    # ----------------------------------------------------------- evaluation
    def evaluate(self, states, periods, use_period: bool = True) -> Dict[str, float]:
        s = [IDX[x] for x in states]
        per = list(periods)
        hit, nll, n = 0, 0.0, 0
        for t in range(len(s) - 1):
            row = self.matrix(per[t] if use_period else None)[s[t]]
            hit += int(np.argmax(row) == s[t + 1])
            nll += -np.log(row[s[t + 1]])
            n += 1
        return {"accuracy": hit / n, "nll": nll / n, "n": n}
