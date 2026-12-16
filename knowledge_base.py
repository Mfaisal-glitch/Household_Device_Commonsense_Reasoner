"""
Default-rule knowledge base with exceptions and belief revision (non-monotonic reasoning).

Formalism
---------
* A DEFAULT  d = ( prerequisite : not ab_d / conclusion )   (Reiter-style, with an
  abnormality predicate ab_d as in circumscription).  It fires when its
  prerequisite holds and nothing has declared it abnormal.
* An EXCEPTION is a strict rule  ( condition / ab_d1, ab_d2, ... ; literals ; expectation ).
  When it fires it DEFEATS the listed defaults and may assert strict literals.
* Specificity: if several fired rules propose an expected state set, the set(s) with the
  highest specificity win (union on ties).  Exceptions always carry higher specificity
  than defaults.                                                    [meta-rule M1]
* Strict conclusions override default conclusions for the same atom. [meta-rule M2]
* Belief revision: every new fact triggers a full re-derivation; conclusions that are
  no longer supported are RETRACTED and reported (truth-maintenance).   [meta-rule M3]
* Incomplete knowledge: an unknown fact never fires a rule that needs it; unknown
  exception flags are assumed absent (negation as failure / closed-world default for
  faults) - so reasoning always proceeds with whatever is known.

Facts understood by the engine (any may be missing = unknown)
    period            NIGHT | MORNING | DAY | EVENING
    weekend           bool
    lights_on         bool
    current_state     STANDBY | NORMAL | HIGH | SURGE
    kitchen_humidity_rising  bool
    power_outage, sensor_fault, device_fault, away_mode, guests,
    power_saving, appliance_cycle                          (exception flags, bool)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, FrozenSet, List, Optional, Tuple

HARD_SPECIFICITY = 5   # expectations with specificity >= this are treated as hard constraints


@dataclass
class Rule:
    rid: str
    kind: str                       # "default" | "exception"
    name: str
    text: str                       # natural-language reading
    when: Callable[["View"], bool]
    specificity: int = 1
    expect: Optional[FrozenSet[str]] = None
    sets: Dict[str, bool] = field(default_factory=dict)
    defeats: Tuple[str, ...] = ()


class View:
    """Read-only view over asserted facts plus literals derived so far."""

    def __init__(self, facts: Dict, derived: Dict):
        self.facts, self.derived = facts, derived

    def fact(self, key):
        return self.facts.get(key)

    def flag(self, key) -> bool:
        return self.facts.get(key) is True

    def lit(self, key):
        return self.derived.get(key)


def S(*names):
    return frozenset(names)


# ----------------------------------------------------------------------------- rules
DEFAULTS: List[Rule] = [
    Rule("D01", "default", "night_low_load",
         "At night, a household's appliances are normally at STANDBY or NORMAL load.",
         lambda v: v.fact("period") == "NIGHT", 1, expect=S("STANDBY", "NORMAL")),
    Rule("D02", "default", "morning_routine",
         "In the morning, usage is normally NORMAL or HIGH (breakfast, getting ready).",
         lambda v: v.fact("period") == "MORNING", 1, expect=S("NORMAL", "HIGH")),
    Rule("D03", "default", "daytime_baseline",
         "During the day, load is normally NORMAL.",
         lambda v: v.fact("period") == "DAY", 1, expect=S("NORMAL")),
    Rule("D04", "default", "evening_peak",
         "In the evening, if the house is occupied, load is normally NORMAL or HIGH (cooking, TV).",
         lambda v: v.fact("period") == "EVENING" and v.lit("occupied") is True, 2,
         expect=S("NORMAL", "HIGH")),
    Rule("D05", "default", "weekend_late_start",
         "On weekend mornings people start later, so load is normally STANDBY or NORMAL.",
         lambda v: v.fact("period") == "MORNING" and v.fact("weekend") is True, 2,
         expect=S("STANDBY", "NORMAL")),
    Rule("D06", "default", "lights_imply_occupied",
         "If the lights are on, the house is normally occupied.",
         lambda v: v.fact("lights_on") is True, 1, sets={"occupied": True}),
    Rule("D07", "default", "dark_workday_unoccupied",
         "On a weekday daytime with the lights off, the house is normally unoccupied.",
         lambda v: v.fact("lights_on") is False and v.fact("period") == "DAY"
         and v.fact("weekend") is False, 1, sets={"occupied": False}),
    Rule("D08", "default", "unoccupied_low_load",
         "An unoccupied house normally shows STANDBY or NORMAL load.",
         lambda v: v.lit("occupied") is False, 3, expect=S("STANDBY", "NORMAL")),
    Rule("D09", "default", "mains_available",
         "Mains power is normally available, so devices are operational.",
         lambda v: True, 1, sets={"operational": True}),
    Rule("D10", "default", "sensor_reliable",
         "A meter reading is normally reliable.",
         lambda v: True, 1, sets={"reading_reliable": True}),
    Rule("D11", "default", "surge_is_transient",
         "A SURGE normally does not last: the next state is HIGH or NORMAL.",
         lambda v: v.fact("current_state") == "SURGE" and v.lit("operational") is True
         and v.lit("reading_reliable") is True, 3, expect=S("HIGH", "NORMAL")),
    Rule("D12", "default", "cooking_activity",
         "A rising kitchen humidity normally means cooking, so load is at least NORMAL.",
         lambda v: v.flag("kitchen_humidity_rising") and v.lit("operational") is not False, 3,
         expect=S("NORMAL", "HIGH", "SURGE")),
    Rule("D13", "default", "night_standby_persists",
         "A device in STANDBY at night normally stays in STANDBY.",
         lambda v: v.fact("period") == "NIGHT" and v.fact("current_state") == "STANDBY"
         and v.lit("operational") is True and v.lit("reading_reliable") is True, 3,
         expect=S("STANDBY")),
]

EXCEPTIONS: List[Rule] = [
    Rule("E01", "exception", "power_outage",
         "During a power outage nothing draws power: all consumption defaults are void.",
         lambda v: v.flag("power_outage"), 10, expect=S("STANDBY"),
         sets={"operational": False},
         defeats=("D01", "D02", "D03", "D04", "D05", "D08", "D09", "D11", "D12", "D13")),
    Rule("E02", "exception", "sensor_fault",
         "A faulty meter makes its reading unreliable; state-dependent defaults are void.",
         lambda v: v.flag("sensor_fault"), 4, sets={"reading_reliable": False},
         defeats=("D10", "D11", "D13")),
    Rule("E03", "exception", "device_stuck_on",
         "A device fault (stuck-on) causes abnormally high draw even at night or when away.",
         lambda v: v.flag("device_fault"), 9, expect=S("HIGH", "SURGE"),
         sets={"device_ok": False}, defeats=("D01", "D05", "D08", "D13")),
    Rule("E04", "exception", "away_mode",
         "In away/holiday mode the house is unoccupied whatever the lights show.",
         lambda v: v.flag("away_mode"), 8, expect=S("STANDBY"),
         sets={"occupied": False}, defeats=("D04", "D06", "D12")),
    Rule("E05", "exception", "guests_present",
         "With guests the house is occupied and night/weekday defaults relax.",
         lambda v: v.flag("guests"), 6, expect=S("NORMAL", "HIGH"),
         sets={"occupied": True}, defeats=("D01", "D05", "D07", "D08")),
    Rule("E06", "exception", "power_saving_mode",
         "In power-saving mode peaks are capped: load stays STANDBY or NORMAL.",
         lambda v: v.flag("power_saving"), 7, expect=S("STANDBY", "NORMAL"),
         defeats=("D04", "D12")),
    Rule("E07", "exception", "appliance_cycle_running",
         "A running appliance cycle (e.g. washing) keeps load HIGH/SURGE for a while.",
         lambda v: v.flag("appliance_cycle"), 5, expect=S("HIGH", "SURGE"),
         sets={"cycle_active": True}, defeats=("D11",)),
]

META_RULES = [
    ("M1", "Specificity", "The expected-state set from the most specific fired rule wins (union on ties)."),
    ("M2", "Strict over default", "A strict (exception) literal overrides any default literal for the same atom."),
    ("M3", "Belief revision", "On every new or retracted fact all beliefs are re-derived; unsupported ones are retracted."),
]


# ----------------------------------------------------------------------------- results
@dataclass
class Belief:
    facts: Dict
    literals: Dict[str, Tuple[bool, str]]
    fired: List[str]
    defeated: List[Tuple[str, str]]
    expected: FrozenSet[str]
    expected_by: List[str]
    expected_spec: int
    trace: List[str]

    @property
    def hard(self) -> bool:
        return self.expected_spec >= HARD_SPECIFICITY

    def lit(self, key):
        return self.literals.get(key, (None, ""))[0]


@dataclass
class RevisionReport:
    action: str
    before: Belief
    after: Belief
    added: Dict[str, bool]
    retracted: Dict[str, bool]
    changed: Dict[str, Tuple[bool, bool]]
    newly_defeated: List[Tuple[str, str]]
    restored: List[str]
    expectation_before: FrozenSet[str]
    expectation_after: FrozenSet[str]

    def render(self) -> str:
        out = [f">> {self.action}"]
        for k, v in self.added.items():
            out.append(f"   + derived   {k} = {v}")
        for k, v in self.retracted.items():
            out.append(f"   - RETRACTED {k} = {v}")
        for k, (a, b) in self.changed.items():
            out.append(f"   ~ revised   {k}: {a} -> {b}")
        for d, e in self.newly_defeated:
            out.append(f"   x default {d} ({_RULES[d].name}) defeated by {e} ({_RULES[e].name})")
        for d in self.restored:
            out.append(f"   * default {d} ({_RULES[d].name}) restored")
        b = ", ".join(sorted(self.expectation_before)) or "(none)"
        a = ", ".join(sorted(self.expectation_after)) or "(none)"
        out.append(f"   expectation: {{{b}}}  ->  {{{a}}}")
        return "\n".join(out)


_RULES: Dict[str, Rule] = {r.rid: r for r in DEFAULTS + EXCEPTIONS}


def all_rules() -> List[Rule]:
    return DEFAULTS + EXCEPTIONS


def knowledge_element_count() -> int:
    return len(DEFAULTS) + len(EXCEPTIONS) + len(META_RULES)


# ----------------------------------------------------------------------------- engine
class KnowledgeBase:
    def infer(self, facts: Dict) -> Belief:
        derived: Dict[str, bool] = {}
        prov: Dict[str, str] = {}
        fired_def: List[Rule] = []
        fired_exc: List[Rule] = []
        blocked: List[Tuple[Rule, str]] = []
        for _ in range(8):                               # forward chaining to a fixpoint
            view = View(facts, derived)
            fired_exc = [r for r in EXCEPTIONS if r.when(view)]
            defeated: Dict[str, str] = {}
            for e in fired_exc:
                for d in e.defeats:
                    defeated.setdefault(d, e.rid)
            applicable = [r for r in DEFAULTS if r.when(view)]
            fired_def = [r for r in applicable if r.rid not in defeated]
            blocked = [(r, defeated[r.rid]) for r in applicable if r.rid in defeated]
            new: Dict[str, bool] = {}
            new_prov: Dict[str, str] = {}
            for r in sorted(fired_def, key=lambda r: r.specificity):      # defaults first
                for k, val in r.sets.items():
                    new[k], new_prov[k] = val, r.rid
            for r in sorted(fired_exc, key=lambda r: r.specificity):      # strict override  (M2)
                for k, val in r.sets.items():
                    new[k], new_prov[k] = val, r.rid
            if new == derived:
                prov = new_prov
                break
            derived, prov = new, new_prov

        # expectation resolution by specificity (M1)
        cands = [r for r in fired_def + fired_exc if r.expect is not None]
        expected: FrozenSet[str] = frozenset()
        by: List[str] = []
        spec = 0
        if cands:
            spec = max(r.specificity for r in cands)
            top = [r for r in cands if r.specificity == spec]
            by = [r.rid for r in top]
            expected = frozenset().union(*[r.expect for r in top])

        trace: List[str] = []
        for r in fired_exc:
            trace.append(f"{r.rid} EXCEPTION {r.name}: {r.text}")
        for r in fired_def:
            eff = []
            if r.sets:
                eff.append(", ".join(f"{k}={v}" for k, v in r.sets.items()))
            if r.expect:
                eff.append("expect {" + ", ".join(sorted(r.expect)) + "}")
            trace.append(f"{r.rid} default {r.name} fired -> " + "; ".join(eff))
        for r, e in blocked:
            trace.append(f"{r.rid} default {r.name} BLOCKED by {e} ({_RULES[e].name})")
        if by:
            trace.append(f"expectation = {{{', '.join(sorted(expected))}}} via {by} (specificity {spec})")
        lits = {k: (v, prov[k]) for k, v in derived.items()}
        return Belief(dict(facts), lits, [r.rid for r in fired_exc + fired_def],
                      [(r.rid, e) for r, e in blocked], expected, by, spec, trace)


class ReasoningSession:
    """Stateful wrapper: tell / untell facts and obtain revision reports."""

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        self.kb = kb or KnowledgeBase()
        self.facts: Dict = {}
        self.belief: Belief = self.kb.infer(self.facts)
        self.log: List[RevisionReport] = []

    def _revise(self, action: str) -> RevisionReport:
        old, new = self.belief, self.kb.infer(self.facts)
        ol = {k: v[0] for k, v in old.literals.items()}
        nl = {k: v[0] for k, v in new.literals.items()}
        added = {k: v for k, v in nl.items() if k not in ol}
        retracted = {k: v for k, v in ol.items() if k not in nl}
        changed = {k: (ol[k], nl[k]) for k in nl if k in ol and ol[k] != nl[k]}
        newly_def = [d for d in new.defeated if d not in old.defeated]
        restored = [d for d, _ in old.defeated if d not in {x for x, _ in new.defeated}]
        rep = RevisionReport(action, old, new, added, retracted, changed, newly_def,
                             restored, old.expected, new.expected)
        self.belief = new
        self.log.append(rep)
        return rep

    def tell(self, **facts) -> RevisionReport:
        self.facts.update(facts)
        return self._revise("TELL " + ", ".join(f"{k}={v}" for k, v in facts.items()))

    def untell(self, *keys) -> RevisionReport:
        for k in keys:
            self.facts.pop(k, None)
        return self._revise("RETRACT " + ", ".join(keys))


def catalogue() -> List[Dict]:
    rows = []
    for r in DEFAULTS + EXCEPTIONS:
        rows.append({"id": r.rid, "type": r.kind, "name": r.name, "text": r.text,
                     "specificity": r.specificity,
                     "expect": ", ".join(sorted(r.expect)) if r.expect else "-",
                     "sets": ", ".join(f"{k}={v}" for k, v in r.sets.items()) or "-",
                     "defeats": ", ".join(r.defeats) or "-"})
    for mid, name, text in META_RULES:
        rows.append({"id": mid, "type": "meta", "name": name, "text": text,
                     "specificity": "-", "expect": "-", "sets": "-", "defeats": "-"})
    return rows
