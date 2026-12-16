"""
Full evaluation: Markov / hybrid prediction quality, default-rule coverage,
exception stress tests, figures and logs.     Run:  python -m krr_household.evaluate
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .data_prep import PERIODS, STATES, PLAUSIBLE_MAX_WH, is_plausible, to_state
from .knowledge_base import DEFAULTS, KnowledgeBase, catalogue, knowledge_element_count
from .markov_model import IDX
from .pipeline import build_system, facts_from_row
from . import test_cases

OUT = Path(__file__).resolve().parent.parent / "outputs"
FIG = OUT / "figures"
COL = {"STANDBY": "#4C78A8", "NORMAL": "#54A24B", "HIGH": "#F58518", "SURGE": "#E45756"}


def macro_f1(y_true, y_pred):
    f = []
    for s in STATES:
        tp = sum(1 for a, b in zip(y_true, y_pred) if a == s and b == s)
        fp = sum(1 for a, b in zip(y_true, y_pred) if a != s and b == s)
        fn = sum(1 for a, b in zip(y_true, y_pred) if a == s and b != s)
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f.append(2 * p * r / (p + r) if p + r else 0.0)
    return float(np.mean(f))


def savefig(name):
    FIG.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(FIG / name, dpi=170)
    plt.close()


# ------------------------------------------------------------------------------------ figures
def fig_distribution(full, th):
    plt.figure(figsize=(7.2, 3.6))
    a = full["Appliances"]
    plt.hist(a, bins=np.arange(0, 1100, 20), color="#9ecae1", edgecolor="white")
    for k, c in zip(["p25", "p75", "p95"], ["#4C78A8", "#F58518", "#E45756"]):
        plt.axvline(th[k], color=c, ls="--", lw=1.6, label=f"{k.upper()} = {th[k]:.0f} Wh")
    plt.yscale("log")
    plt.xlabel("Appliances energy per 10 min (Wh)")
    plt.ylabel("Count (log scale)")
    plt.title("Distribution of appliance energy use and state thresholds")
    plt.legend()
    savefig("fig_distribution.png")


def fig_profile(full):
    plt.figure(figsize=(7.2, 3.6))
    for flag, lab, c in [(False, "Weekday", "#4C78A8"), (True, "Weekend", "#E45756")]:
        g = full[full["weekend"] == flag].groupby("hour")["Appliances"].mean()
        plt.plot(g.index, g.values, marker="o", ms=3, label=lab, color=c)
    for x in (6, 12, 18):
        plt.axvline(x - 0.5, color="grey", lw=0.6, ls=":")
    plt.xlabel("Hour of day")
    plt.ylabel("Mean energy (Wh / 10 min)")
    plt.title("Daily load profile (period boundaries dotted)")
    plt.legend()
    savefig("fig_profile.png")


def heat(ax, m, title):
    ax.imshow(m, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(4)); ax.set_yticks(range(4))
    ax.set_xticklabels(STATES, rotation=30, fontsize=7); ax.set_yticklabels(STATES, fontsize=7)
    for i in range(4):
        for j in range(4):
            ax.text(j, i, f"{m[i, j]:.2f}", ha="center", va="center",
                    color="white" if m[i, j] > 0.5 else "black", fontsize=8)
    ax.set_title(title, fontsize=9)


def fig_transitions(markov):
    fig, ax = plt.subplots(figsize=(4.6, 4.0))
    heat(ax, markov.P, "Global transition matrix P(next | current)")
    ax.set_xlabel("next state"); ax.set_ylabel("current state")
    savefig("fig_transition_global.png")
    fig, axs = plt.subplots(2, 2, figsize=(7.2, 6.4))
    for ax, p in zip(axs.ravel(), PERIODS):
        heat(ax, markov.P_period[p], f"{p}")
    savefig("fig_transition_periods.png")


def fig_architecture():
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 6)
    def box(x, y, w, h, t, c):
        ax.add_patch(plt.Rectangle((x, y), w, h, fc=c, ec="#333", lw=1.2))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8)
    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.4))
    box(0.1, 4.2, 2.2, 1.3, "UCI Appliances\nEnergy dataset\n(10-min readings)", "#dbe9f6")
    box(2.9, 4.2, 2.2, 1.3, "Data preparation\nclean - features -\nstate discretisation", "#dbe9f6")
    box(5.7, 4.2, 2.1, 1.3, "Markov model\nglobal + 4 period\nmatrices", "#d9f0d3")
    box(5.7, 2.2, 2.1, 1.3, "Knowledge base\n13 defaults, 7 exceptions\n3 meta-rules", "#fde0c5")
    box(8.3, 3.1, 1.6, 1.4, "Hybrid\nreasoner\n(soft / hard\nconstraints)", "#f2d7ee")
    box(2.9, 2.2, 2.2, 1.3, "Session / belief\nrevision (TMS)\ntell - untell", "#fde0c5")
    box(2.9, 0.2, 2.2, 1.2, "Facts: period, lights,\nflags (outage, fault...)", "#eeeeee")
    box(7.2, 0.2, 2.7, 1.2, "Output: next-state\ndistribution + explanation\n+ revision trace", "#eeeeee")
    arrow(2.3, 4.85, 2.9, 4.85); arrow(5.1, 4.85, 5.7, 4.85)
    arrow(7.8, 4.7, 8.5, 4.5); arrow(7.8, 2.9, 8.3, 3.4)
    arrow(4.0, 1.4, 4.0, 2.2); arrow(5.1, 2.85, 5.7, 2.85)
    arrow(9.1, 3.1, 8.9, 1.4)
    plt.title("System architecture", fontsize=10)
    savefig("fig_architecture.png")


def fig_bars(names, vals, title, ylabel, fname, ylim=None, colors=None):
    plt.figure(figsize=(7.2, 3.6))
    b = plt.bar(names, vals, color=colors or "#4C78A8")
    for r, v in zip(b, vals):
        plt.text(r.get_x() + r.get_width() / 2, v, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    plt.ylabel(ylabel); plt.title(title)
    if ylim: plt.ylim(*ylim)
    plt.xticks(rotation=15)
    savefig(fname)


# ------------------------------------------------------------------------------------ experiments
def next_state_experiment(sysd):
    test, train, markov, reasoner, th = (sysd[k] for k in ["test", "train", "markov", "reasoner", "thresholds"])
    states = test["state"].tolist()
    periods = test["period"].tolist()
    majority = train["state"].value_counts().idxmax()
    marg = train["state"].value_counts(normalize=True).to_dict()
    kb = reasoner.kb
    y, preds = [], {k: [] for k in ["Majority", "Persistence", "Markov (global)", "Markov (period)", "Hybrid KB+Markov"]}
    nll = {k: 0.0 for k in preds}
    cover_n = cover_hit = 0
    cover_chance = 0.0
    set_sizes = []
    rows = test.reset_index(drop=True)
    for t in range(len(rows) - 1):
        cur, nxt = states[t], states[t + 1]
        y.append(nxt)
        facts = facts_from_row(rows.iloc[t], th)
        bel = kb.infer(facts)
        pred_h = reasoner.predict(facts, belief=bel)
        dists = {
            "Majority": {s: (1.0 if s == majority else 1e-3) for s in STATES},
            "Persistence": {s: (0.97 if s == cur else 0.01) for s in STATES},
            "Markov (global)": markov.next_dist(cur),
            "Markov (period)": markov.next_dist(cur, periods[t]),
            "Hybrid KB+Markov": pred_h.dist,
        }
        for k, d in dists.items():
            preds[k].append(max(d, key=d.get))
            nll[k] += -np.log(d[nxt])
        if bel.expected:
            cover_n += 1
            cover_hit += nxt in bel.expected
            cover_chance += sum(marg[s] for s in bel.expected)
            set_sizes.append(len(bel.expected))
    n = len(y)
    res = {}
    for k in preds:
        acc = float(np.mean([a == b for a, b in zip(y, preds[k])]))
        res[k] = {"accuracy": acc, "macro_f1": macro_f1(y, preds[k]), "nll": nll[k] / n}
    res["_n"] = n
    res["_majority"] = majority
    res["_default_coverage"] = {"n": cover_n, "hit_rate": cover_hit / cover_n,
                                "chance_rate": cover_chance / cover_n,
                                "mean_set_size": float(np.mean(set_sizes))}
    return res


def rule_coverage(sysd):
    """Per default rule: how often is the NEXT state inside the rule's expectation set?"""
    test, th, train = sysd["test"].reset_index(drop=True), sysd["thresholds"], sysd["train"]
    marg = train["state"].value_counts(normalize=True).to_dict()
    kb = KnowledgeBase()
    stats = {r.rid: {"fires": 0, "hit": 0, "chance": 0.0} for r in DEFAULTS if r.expect}
    for t in range(len(test) - 1):
        facts = facts_from_row(test.iloc[t], th)
        bel = kb.infer(facts)
        nxt = test.loc[t + 1, "state"]
        for rid in bel.fired:
            if rid in stats:
                r = next(x for x in DEFAULTS if x.rid == rid)
                stats[rid]["fires"] += 1
                stats[rid]["hit"] += nxt in r.expect
                stats[rid]["chance"] += sum(marg[s] for s in r.expect)
    out = []
    for r in DEFAULTS:
        if r.rid in stats:
            s = stats[r.rid]
            f = s["fires"]
            out.append({"id": r.rid, "name": r.name, "expect": sorted(r.expect), "fires": f,
                        "hit_rate": s["hit"] / f if f else None,
                        "chance_rate": s["chance"] / f if f else None})
    return out


def period_coverage(sysd):
    test, th = sysd["test"].reset_index(drop=True), sysd["thresholds"]
    kb = KnowledgeBase()
    agg = {p: [0, 0] for p in PERIODS}
    for t in range(len(test) - 1):
        bel = kb.infer(facts_from_row(test.iloc[t], th))
        if bel.expected:
            p = test.loc[t, "period"]
            agg[p][0] += 1
            agg[p][1] += test.loc[t + 1, "state"] in bel.expected
    return {p: (h / n if n else None) for p, (n, h) in agg.items()}


def fault_injection(sysd, seed=7):
    """Corrupt a fraction of current readings (spike to 9999 Wh). Compare a naive chain with the
    hybrid reasoner that applies the sensor-fault exception (E02)."""
    rng = np.random.default_rng(seed)
    test, th, markov, reasoner = sysd["test"].reset_index(drop=True), sysd["thresholds"], sysd["markov"], sysd["reasoner"]
    rows = []
    for rate in [0.0, 0.05, 0.10, 0.20, 0.30]:
        bad = rng.random(len(test)) < rate
        naive = hyb = n = 0
        last_good, since = None, 0
        for t in range(len(test) - 1):
            true_next = test.loc[t + 1, "state"]
            val = 9999.0 if bad[t] else float(test.loc[t, "Appliances"])
            facts = facts_from_row(test.iloc[t], th)
            if not bad[t]:
                last_good, since = test.loc[t, "state"], 0
            else:
                since += 1
            # naive chain consumes the (possibly corrupted) reading as if it were a valid state
            naive_state = to_state(val, th)
            nd = markov.next_dist(naive_state, test.loc[t, "period"])
            naive += max(nd, key=nd.get) == true_next
            # hybrid: plausibility check raises the sensor_fault exception
            if not is_plausible(val):
                facts["sensor_fault"] = True
                facts["current_state"] = naive_state
                pr = reasoner.predict(facts, last_reliable=last_good, steps_since=since - 1)
            else:
                pr = reasoner.predict(facts)
            hyb += pr.best == true_next
            n += 1
        rows.append({"rate": rate, "naive": naive / n, "hybrid": hyb / n})
    return rows


def eps_sensitivity(sysd):
    """Sensitivity of the hybrid model to the soft-default penalty eps (1.0 = defaults ignored)."""
    from . import reasoner as R
    test, th, reasoner = sysd["test"].reset_index(drop=True), sysd["thresholds"], sysd["reasoner"]
    old = R.EPS_SOFT
    rows = []
    for eps in [0.1, 0.2, 0.4, 0.6, 0.8, 1.0]:
        R.EPS_SOFT = eps
        hit = nll = n = 0
        for t in range(len(test) - 1):
            pr = reasoner.predict(facts_from_row(test.iloc[t], th))
            nxt = test.loc[t + 1, "state"]
            hit += pr.best == nxt
            nll += -np.log(pr.dist[nxt])
            n += 1
        rows.append({"eps": eps, "accuracy": hit / n, "nll": nll / n})
    R.EPS_SOFT = old
    return rows


def outage_stress(sysd, n_cases=400, seed=11):
    """Scenario test on real context: a utility outage starts at t+1, so the true next state is
    STANDBY (no draw).  By construction; shows what the exception adds."""
    rng = np.random.default_rng(seed)
    test, th, markov, reasoner = sysd["test"].reset_index(drop=True), sysd["thresholds"], sysd["markov"], sysd["reasoner"]
    idx = rng.choice(len(test) - 1, size=n_cases, replace=False)
    m = h = 0
    for t in idx:
        facts = facts_from_row(test.iloc[t], th)
        nd = markov.next_dist(facts["current_state"], facts["period"])
        m += max(nd, key=nd.get) == "STANDBY"
        facts["power_outage"] = True
        h += reasoner.predict(facts).best == "STANDBY"
    return {"n": n_cases, "markov_only": m / n_cases, "hybrid": h / n_cases}


# ------------------------------------------------------------------------------------ console images
def text_png(text, path, title=None, fs=7.2, width=7.2, wrap=100):
    import textwrap
    text = text.strip("\n")
    text = "\n".join(w for ln in text.split("\n") for w in (textwrap.wrap(ln, wrap, subsequent_indent="      ", drop_whitespace=False) or [""]))
    lines = text.rstrip().split("\n")
    h = (fs * 1.28 / 72) * len(lines) + 0.75
    fig = plt.figure(figsize=(width, h), facecolor="#1e1e1e")
    fig.text(0.015, 1 - 0.28 / h, ("$ " + title) if title else "", color="#9cdcfe", family="monospace", fontsize=fs + 0.5)
    fig.text(0.015, 1 - 0.5 / h, text.rstrip(), color="#d4d4d4", family="monospace", fontsize=fs, va="top")
    fig.savefig(path, dpi=170, facecolor="#1e1e1e")
    plt.close(fig)


# ------------------------------------------------------------------------------------ main
def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "logs").mkdir(exist_ok=True)
    sysd = build_system()
    full, train, test, th, rep, markov = (sysd[k] for k in ["full", "train", "test", "thresholds", "quality", "markov"])

    print("== data preparation =="); print(json.dumps(rep, indent=2, default=str))
    fig_distribution(full, th); fig_profile(full); fig_transitions(markov); fig_architecture()

    ns = next_state_experiment(sysd)
    cov = rule_coverage(sysd)
    pcov = period_coverage(sysd)
    fi = fault_injection(sysd)
    sens = eps_sensitivity(sysd)
    os_ = outage_stress(sysd)
    tests = test_cases.run_all(sysd, verbose=False)

    names = ["Majority", "Persistence", "Markov (global)", "Markov (period)", "Hybrid KB+Markov"]
    fig_bars(names, [ns[k]["accuracy"] for k in names], "Next-state accuracy on the test set", "Top-1 accuracy",
             "fig_accuracy.png", (0, 1), ["#bbb", "#bbb", "#4C78A8", "#4C78A8", "#F58518"])
    plt.figure(figsize=(7.2, 3.6))
    plt.plot([r["rate"] * 100 for r in fi], [r["naive"] for r in fi], "o-", label="Naive Markov (trusts reading)", color="#E45756")
    plt.plot([r["rate"] * 100 for r in fi], [r["hybrid"] for r in fi], "s-", label="Hybrid with sensor-fault exception", color="#54A24B")
    plt.xlabel("Corrupted readings (%)"); plt.ylabel("Next-state accuracy"); plt.ylim(0, 1)
    plt.title("Effect of the sensor-fault exception (E02)"); plt.legend(); savefig("fig_fault_injection.png")
    pn = [p for p in PERIODS if pcov[p] is not None]
    fig_bars(pn, [pcov[p] for p in pn], "Default-expectation hit rate by day period", "Fraction of next states inside expectation",
             "fig_period_coverage.png", (0, 1))

    results = {
        "quality": rep, "thresholds": th,
        "state_counts_all": full["state"].value_counts().to_dict(),
        "state_counts_train": train["state"].value_counts().to_dict(),
        "transition_global": markov.table().round(4).to_dict(),
        "transition_counts": markov.count_table().to_dict(),
        "transition_period": {p: markov.table(p).round(4).to_dict() for p in PERIODS},
        "stationary": markov.stationary(),
        "stationary_period": {p: markov.stationary(p) for p in PERIODS},
        "durations_min": {s: markov.expected_duration_minutes(s) for s in STATES},
        "next_state": ns, "rule_coverage": cov, "period_coverage": pcov,
        "fault_injection": fi, "eps_sensitivity": sens, "outage_stress": os_, "tests": tests,
        "n_elements": knowledge_element_count(), "catalogue": catalogue(),
        "hourly": full.groupby("hour")["Appliances"].mean().round(2).to_dict(),
        "mean_by_period": full.groupby("period")["Appliances"].mean().round(2).to_dict(),
        "state_by_period": pd.crosstab(full["period"], full["state"], normalize="index").round(4).to_dict(),
    }
    json.dump(results, open(OUT / "results.json", "w"), indent=2, default=str)
    markov.table().round(4).to_csv(OUT / "transition_table_global.csv")
    for p in PERIODS:
        markov.table(p).round(4).to_csv(OUT / f"transition_table_{p.lower()}.csv")
    full[["date", "Appliances", "lights", "state", "period", "weekend"]].to_csv(OUT / "prepared_dataset_sample.csv", index=False)

    lines = ["Next-state prediction on the test set (n=%d)" % ns["_n"], f"{'model':22s} {'acc':>7s} {'macroF1':>8s} {'NLL':>7s}"]
    for k in names:
        lines.append(f"{k:22s} {ns[k]['accuracy']:7.4f} {ns[k]['macro_f1']:8.4f} {ns[k]['nll']:7.4f}")
    dc = ns["_default_coverage"]
    lines += ["", f"Default expectation hit-rate: {dc['hit_rate']:.4f} (chance for same set sizes {dc['chance_rate']:.4f}, "
              f"fires on {dc['n']} steps, mean |X|={dc['mean_set_size']:.2f})", "",
              "Fault injection: " + "; ".join(f"{r['rate']*100:.0f}%: naive {r['naive']:.3f} / hybrid {r['hybrid']:.3f}" for r in fi),
              "eps sensitivity: " + "; ".join(f"{r['eps']}: acc {r['accuracy']:.3f} nll {r['nll']:.3f}" for r in sens),
              f"Outage stress (n={os_['n']}): Markov-only {os_['markov_only']:.3f}  hybrid {os_['hybrid']:.3f}"]
    summary = "\n".join(lines)
    print(summary)
    (OUT / "logs" / "evaluation_log.txt").write_text(summary + "\n")
    text_png(summary, FIG / "console_evaluation.png", "python -m krr_household.evaluate")
    print("saved ->", OUT)


if __name__ == "__main__":
    main()
