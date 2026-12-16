"""
Hybrid reasoner = symbolic default/exception knowledge base  +  probabilistic Markov chain.

Prediction of the next device state:
  1.  The KB derives the expected-state set X and the literals (reading_reliable, ...).
  2.  Markov gives  P(next | current, period).
        - if the reading is unreliable the chain is started from the last reliable state and
          advanced n steps (n = steps elapsed + 1); if that is unknown the period-stationary
          distribution is used (incomplete knowledge).
  3.  Defaults are SOFT preferences, exceptions with specificity >= 5 are HARD constraints:
          w(s) = P_markov(s) * (1 if s in X else eps),  eps = 0.40 (soft) | 0.02 (hard)
        and the weights are renormalised.
  4.  Regime change: if a HARD exception leaves < 5 % of the Markov mass inside X (e.g. a
      power outage while the last state was SURGE) the chain's evidence is discarded and the
      period-stationary distribution restricted to X (plus a 2 % leak) is used instead.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .data_prep import STATES
from .knowledge_base import Belief, KnowledgeBase
from .markov_model import MarkovModel

EPS_SOFT = 0.40
EPS_HARD = 0.02
REGIME_MIN_MASS = 0.05


@dataclass
class Prediction:
    dist: Dict[str, float]
    markov: Dict[str, float]
    belief: Belief
    start_state: Optional[str]
    steps: int
    notes: List[str]

    @property
    def best(self) -> str:
        return max(self.dist, key=self.dist.get)


class HouseholdReasoner:
    def __init__(self, markov: MarkovModel, kb: Optional[KnowledgeBase] = None):
        self.markov, self.kb = markov, kb or KnowledgeBase()

    def predict(self, facts: Dict, last_reliable: Optional[str] = None,
                steps_since: int = 0, belief: Optional[Belief] = None) -> Prediction:
        belief = belief or self.kb.infer(facts)
        period = facts.get("period")
        notes: List[str] = []
        reliable = belief.lit("reading_reliable") is not False
        cur = facts.get("current_state")
        if not reliable:
            cur, n = last_reliable, steps_since + 1
            notes.append("reading unreliable -> ignoring current_state; "
                         + (f"using last reliable state {cur} advanced {n} steps"
                            if cur else "no reliable history, using stationary distribution"))
        else:
            n = 1
        if cur is None:
            markov = self.markov.stationary(period)
            if reliable:
                notes.append("current state unknown -> stationary distribution (incomplete knowledge)")
        elif n == 1:
            markov = self.markov.next_dist(cur, period)
        else:
            markov = self.markov.n_step_dist(cur, n, period)

        markov_raw = dict(markov)
        dist = dict(markov)
        regime = False
        if belief.expected and belief.hard:
            inside = sum(markov[s] for s in belief.expected)
            if inside < REGIME_MIN_MASS:
                # The exception changes the dynamics (e.g. power outage, stuck-on device): the
                # transition row of the previous state is no longer informative.  Restart from the
                # period-stationary law restricted to the expectation set, keeping a small leak.
                pi = self.markov.stationary(period)
                z = sum(pi[s] for s in belief.expected)
                dist = {s: (1 - EPS_HARD) * (pi[s] / z if s in belief.expected else 0.0) + EPS_HARD * pi[s]
                        for s in STATES}
                regime = True
                notes.append(f"regime change: Markov mass inside expectation was {inside:.3f} < "
                             f"{REGIME_MIN_MASS} -> stationary law restricted to "
                             f"{sorted(belief.expected)} (leak {EPS_HARD})")
        if belief.expected and not regime:
            eps = EPS_HARD if belief.hard else EPS_SOFT
            dist = {s: p * (1.0 if s in belief.expected else eps) for s, p in markov.items()}
            tot = sum(dist.values())
            dist = {s: p / tot for s, p in dist.items()}
            notes.append(f"expectation {sorted(belief.expected)} applied as "
                         f"{'HARD' if belief.hard else 'soft'} constraint (eps={eps})")
        return Prediction(dist, markov_raw, belief, cur, n, notes)
