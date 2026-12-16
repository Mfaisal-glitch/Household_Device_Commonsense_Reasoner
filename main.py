"""
Command-line front end.

    python -m krr_household.main demo         scripted belief-revision demonstration
    python -m krr_household.main interactive  tell / untell facts and ask for predictions
    python -m krr_household.main test         run the 14 test cases
    python -m krr_household.main tables       print the Markov transition tables
    python -m krr_household.main rules        print the knowledge base
"""
from __future__ import annotations

import sys

from . import test_cases
from .data_prep import PERIODS, STATES
from .knowledge_base import ReasoningSession, catalogue, knowledge_element_count
from .pipeline import build_system


def show_prediction(reasoner, ss, last_reliable=None, since=0):
    p = reasoner.predict(ss.facts, last_reliable=last_reliable, steps_since=since, belief=ss.belief)
    print("   Markov only : " + "  ".join(f"{s}={p.markov[s]:.2f}" for s in STATES))
    print("   Hybrid      : " + "  ".join(f"{s}={p.dist[s]:.2f}" for s in STATES) + f"   -> {p.best}")
    for n in p.notes:
        print("   note        : " + n)


def demo(sys_):
    r = sys_["reasoner"]
    print("=" * 78 + "\nDEMO: Household Device Commonsense Reasoner (KRR-A39)\n" + "=" * 78)
    ss = ReasoningSession()
    print("\nScenario: a quiet weekday night, the house meter reads STANDBY.")
    print(ss.tell(period="NIGHT", weekend=False, current_state="STANDBY").render())
    show_prediction(r, ss)
    print("\nSomeone switches the lights on at 02:00  (lights_on=True)")
    print(ss.tell(lights_on=True).render())
    print("\nA stuck-on device is detected (device_fault) - default 'night is quiet' must be revised.")
    print(ss.tell(device_fault=True).render())
    show_prediction(r, ss)
    print("\nThe device is repaired - retract the fault; defaults return (non-monotonic both ways).")
    print(ss.untell("device_fault").render())
    show_prediction(r, ss)
    print("\nUtility reports a power outage.")
    print(ss.tell(power_outage=True).render())
    show_prediction(r, ss)
    print("\nPower restored.")
    print(ss.untell("power_outage").render())
    print("\nThe smart-meter now sends an implausible reading (sensor_fault); last good state was NORMAL, 3 steps ago.")
    print(ss.tell(sensor_fault=True).render())
    show_prediction(r, ss, last_reliable="NORMAL", since=2)
    print("\nFull derivation trace of the final belief state:")
    for line in ss.belief.trace:
        print("   " + line)


def interactive(sys_):
    r = sys_["reasoner"]
    ss = ReasoningSession()
    print("Commands: tell key=value ...  |  untell key ...  |  ask  |  trace  |  facts  |  quit")
    print("Keys: period(NIGHT/MORNING/DAY/EVENING) weekend lights_on current_state kitchen_humidity_rising "
          "power_outage sensor_fault device_fault away_mode guests power_saving appliance_cycle")
    while True:
        try:
            line = input("krr> ").strip()
        except EOFError:
            break
        if not line:
            continue
        cmd, *args = line.split()
        if cmd == "quit":
            break
        if cmd == "tell":
            kv = {}
            for a in args:
                k, v = a.split("=")
                kv[k] = {"true": True, "false": False}.get(v.lower(), v.upper() if k in ("period", "current_state") else v)
            print(ss.tell(**kv).render())
        elif cmd == "untell":
            print(ss.untell(*args).render())
        elif cmd == "ask":
            show_prediction(r, ss)
        elif cmd == "trace":
            print("\n".join("   " + t for t in ss.belief.trace))
        elif cmd == "facts":
            print(ss.facts)
        else:
            print("unknown command")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "demo"
    if mode == "rules":
        print(f"{knowledge_element_count()} knowledge elements")
        for row in catalogue():
            print(f"{row['id']:4s} {row['type']:9s} {row['name']:26s} spec={row['specificity']}  {row['text']}")
        return
    sys_ = build_system()
    if mode == "demo":
        demo(sys_)
    elif mode == "interactive":
        interactive(sys_)
    elif mode == "test":
        test_cases.run_all(sys_)
    elif mode == "tables":
        print("GLOBAL transition probabilities\n", sys_["markov"].table().round(3))
        for p in PERIODS:
            print(f"\n{p}\n", sys_["markov"].table(p).round(3))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
