"""
14 test cases (12 required + 2 extra) for the Household Device Commonsense Reasoner.
Each test returns (passed, scenario, expected, observed).
Run:  python -m krr_household.test_cases
"""
from __future__ import annotations

import numpy as np

from .knowledge_base import ReasoningSession
from .pipeline import build_system


def _fmt(s):
    return "{" + ", ".join(sorted(s)) + "}" if s else "{}"


def tc01(sys_):
    ss = ReasoningSession()
    ss.tell(period="NIGHT")
    exp, obs = {"STANDBY", "NORMAL"}, set(ss.belief.expected)
    return obs == exp, "period=NIGHT, nothing else known", _fmt(exp), _fmt(obs)


def tc02(sys_):
    ss = ReasoningSession()
    ss.tell(period="EVENING", lights_on=True)
    ok = ss.belief.lit("occupied") is True and set(ss.belief.expected) == {"NORMAL", "HIGH"} \
        and ss.belief.expected_by == ["D04"]
    return ok, "EVENING, lights on (D06 -> occupied, D04 fires)", "occupied=True; {HIGH, NORMAL} via D04", \
        f"occupied={ss.belief.lit('occupied')}; {_fmt(ss.belief.expected)} via {ss.belief.expected_by}"


def tc03(sys_):
    ss = ReasoningSession()
    ss.tell(period="MORNING", weekend=False)
    wd = set(ss.belief.expected)
    ss.tell(weekend=True)
    we = set(ss.belief.expected)
    ok = wd == {"NORMAL", "HIGH"} and we == {"STANDBY", "NORMAL"} and ss.belief.expected_by == ["D05"]
    return ok, "MORNING weekday then weekend (specificity D05 > D02)", \
        "weekday {HIGH, NORMAL}; weekend {NORMAL, STANDBY} via D05", \
        f"weekday {_fmt(wd)}; weekend {_fmt(we)} via {ss.belief.expected_by}"


def tc04(sys_):
    ss = ReasoningSession()
    ss.tell(period="NIGHT")
    before = (ss.belief.lit("operational"), set(ss.belief.expected))
    rep = ss.tell(power_outage=True)
    after = (ss.belief.lit("operational"), set(ss.belief.expected))
    ok = before == (True, {"STANDBY", "NORMAL"}) and after == (False, {"STANDBY"}) \
        and ("D09", "E01") in rep.newly_defeated
    return ok, "NIGHT, then power_outage reported (non-monotonic: conclusion retracted)", \
        "operational True -> False; D09 and D01 defeated by E01", \
        f"operational {before[0]} -> {after[0]}; defeated {rep.newly_defeated}"


def tc05(sys_):
    r = sys_["reasoner"]
    ss = ReasoningSession()
    ss.tell(period="DAY", current_state="SURGE", weekend=False)
    p1 = r.predict(ss.facts)
    ss.tell(sensor_fault=True)
    p2 = r.predict(ss.facts, last_reliable="NORMAL", steps_since=1)
    ok = ss.belief.lit("reading_reliable") is False and p1.start_state == "SURGE" \
        and p2.start_state == "NORMAL" and p2.steps == 2 and ("D10", "E02") in ss.belief.defeated \
        and "D11" not in ss.belief.fired
    return ok, "DAY, reading=SURGE, then sensor_fault; last reliable = NORMAL (1 step ago)", \
        "reading_reliable False (D10 defeated by E02); D11 no longer fires; start from NORMAL advanced 2 steps", \
        f"reliable={ss.belief.lit('reading_reliable')}; D11 fires={'D11' in ss.belief.fired}; " \
        f"start={p2.start_state} n={p2.steps}; defeated={ss.belief.defeated}"


def tc06(sys_):
    ss = ReasoningSession()
    ss.tell(period="NIGHT", current_state="STANDBY")
    base = set(ss.belief.expected)
    ss.tell(device_fault=True)
    obs = set(ss.belief.expected)
    ok = base == {"STANDBY"} and obs == {"HIGH", "SURGE"} and ss.belief.lit("device_ok") is False
    return ok, "NIGHT standby device, then stuck-on device fault (E03, specificity 9)", \
        "{STANDBY} -> {HIGH, SURGE}; device_ok=False", \
        f"{_fmt(base)} -> {_fmt(obs)}; device_ok={ss.belief.lit('device_ok')}"


def tc07(sys_):
    ss = ReasoningSession()
    ss.tell(period="EVENING", lights_on=True)
    occ_before = ss.belief.lit("occupied")
    ss.tell(away_mode=True)
    occ_after = ss.belief.lit("occupied")
    ok = occ_before is True and occ_after is False and ("D06", "E04") in ss.belief.defeated \
        and set(ss.belief.expected) == {"STANDBY"}
    return ok, "EVENING with lights on, then away_mode (lights on a timer)", \
        "occupied True -> False; D06 and D04 defeated by E04; {STANDBY}", \
        f"occupied {occ_before} -> {occ_after}; {_fmt(ss.belief.expected)}"


def tc08(sys_):
    ss = ReasoningSession()
    ss.tell(period="DAY", weekend=False, lights_on=False)
    a = ss.belief.lit("occupied")
    ss.tell(guests=True)
    b = ss.belief.lit("occupied")
    ok = a is False and b is True and ("D07", "E05") in ss.belief.defeated
    return ok, "weekday DAY, lights off (D07 -> unoccupied), then guests=True", \
        "occupied False -> True; D07 defeated by E05", f"occupied {a} -> {b}; defeated {ss.belief.defeated}"


def tc09(sys_):
    ss = ReasoningSession()
    ss.tell(period="NIGHT")
    ss.tell(power_outage=True)
    rep = ss.untell("power_outage")
    ok = ss.belief.lit("operational") is True and set(ss.belief.expected) == {"STANDBY", "NORMAL"} \
        and "D09" in rep.restored
    return ok, "outage reported and later retracted (belief revision restores defaults)", \
        "operational=True and {NORMAL, STANDBY} restored; D09 restored", \
        f"operational={ss.belief.lit('operational')}; {_fmt(ss.belief.expected)}; restored={rep.restored}"


def tc10(sys_):
    r = sys_["reasoner"]
    ss = ReasoningSession()
    ss.tell(period="EVENING")                     # lights, weekend, current_state unknown
    p = r.predict(ss.facts)
    ok = ss.belief.lit("occupied") is None and ss.belief.expected == frozenset() \
        and abs(sum(p.dist.values()) - 1) < 1e-9 and p.start_state is None
    return ok, "EVENING only - lights, weekend and current state unknown (incomplete knowledge)", \
        "occupied unknown, D04 not applicable, prediction still produced from stationary distribution", \
        f"occupied={ss.belief.lit('occupied')}; expected={_fmt(ss.belief.expected)}; best={p.best}"


def tc11(sys_):
    ss = ReasoningSession()
    ss.tell(period="DAY", current_state="SURGE", weekend=False)
    a = set(ss.belief.expected)
    ss.tell(appliance_cycle=True)
    b = set(ss.belief.expected)
    ok = a == {"HIGH", "NORMAL"} and b == {"HIGH", "SURGE"} and ("D11", "E07") in ss.belief.defeated
    return ok, "SURGE reading: transient default D11, then appliance cycle running (E07)", \
        "{HIGH, NORMAL} -> {HIGH, SURGE}; D11 defeated by E07", f"{_fmt(a)} -> {_fmt(b)}"


def tc12(sys_):
    m, r = sys_["markov"], sys_["reasoner"]
    rows_ok = np.allclose(m.matrix().sum(axis=1), 1.0) and all(
        np.allclose(m.matrix(p).sum(axis=1), 1.0) for p in ["NIGHT", "MORNING", "DAY", "EVENING"])
    ss = ReasoningSession()
    ss.tell(period="EVENING", current_state="SURGE", power_outage=True)
    p = r.predict(ss.facts)
    ok = rows_ok and abs(sum(p.dist.values()) - 1) < 1e-9 and p.dist["STANDBY"] > 0.7
    return ok, "Markov rows sum to 1; hybrid under power outage even from a SURGE state", \
        "all rows = 1; P(STANDBY) > 0.70 after hard constraint E01", \
        f"rows_ok={rows_ok}; P(STANDBY)={p.dist['STANDBY']:.3f} (Markov alone {p.markov['STANDBY']:.3f})"


def tc13(sys_):
    ss = ReasoningSession()
    ss.tell(period="EVENING", lights_on=True)
    a = set(ss.belief.expected)
    ss.tell(power_saving=True)
    b = set(ss.belief.expected)
    ok = a == {"NORMAL", "HIGH"} and b == {"STANDBY", "NORMAL"} and ("D04", "E06") in ss.belief.defeated
    return ok, "EVENING peak default, then power_saving mode caps load (E06)", \
        "{HIGH, NORMAL} -> {NORMAL, STANDBY}; D04 defeated by E06", f"{_fmt(a)} -> {_fmt(b)}"


def tc14(sys_):
    ss = ReasoningSession()
    ss.tell(period="NIGHT", power_outage=True, device_fault=True, away_mode=True)
    ok = ss.belief.expected_by == ["E01"] and set(ss.belief.expected) == {"STANDBY"} \
        and ss.belief.lit("operational") is False
    return ok, "conflicting exceptions: outage + device fault + away (highest specificity wins)", \
        "E01 (spec 10) decides: {STANDBY}, operational False", \
        f"{_fmt(ss.belief.expected)} via {ss.belief.expected_by}; operational={ss.belief.lit('operational')}"


TESTS = [("TC01", tc01), ("TC02", tc02), ("TC03", tc03), ("TC04", tc04), ("TC05", tc05),
         ("TC06", tc06), ("TC07", tc07), ("TC08", tc08), ("TC09", tc09), ("TC10", tc10),
         ("TC11", tc11), ("TC12", tc12), ("TC13", tc13), ("TC14", tc14)]


def run_all(sys_=None, verbose=True):
    sys_ = sys_ or build_system()
    results = []
    for tid, fn in TESTS:
        ok, scen, exp, obs = fn(sys_)
        results.append({"id": tid, "scenario": scen, "expected": exp, "observed": obs, "passed": bool(ok)})
        if verbose:
            print(f"[{'PASS' if ok else 'FAIL'}] {tid}: {scen}\n         expected: {exp}\n         observed: {obs}")
    n = sum(r["passed"] for r in results)
    if verbose:
        print(f"\n{n}/{len(results)} test cases passed")
    return results


if __name__ == "__main__":
    run_all()
