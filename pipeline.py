"""Builds the complete system (data -> Markov model -> reasoner)."""
from __future__ import annotations

from .data_prep import prepare
from .markov_model import MarkovModel
from .reasoner import HouseholdReasoner


def build_system(csv_path=None):
    full, train, test, th, rep = prepare(csv_path)
    markov = MarkovModel(alpha=1.0).fit(train["state"], train["period"])
    reasoner = HouseholdReasoner(markov)
    return {"full": full, "train": train, "test": test, "thresholds": th,
            "quality": rep, "markov": markov, "reasoner": reasoner}


def facts_from_row(row, th) -> dict:
    """Translate one dataset row into KB facts (flags are not asserted = unknown)."""
    return {"period": row["period"], "weekend": bool(row["weekend"]),
            "lights_on": bool(row["lights_on"]),
            "kitchen_humidity_rising": bool(row["rh_rising"]),
            "current_state": row["state"]}
