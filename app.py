"""Streamlit demo for KRR-A39 - Household Device Commonsense Reasoner.   Run: streamlit run app.py"""
import pandas as pd
import streamlit as st

from krr_household import test_cases
from krr_household.data_prep import PERIODS, STATES
from krr_household.knowledge_base import ReasoningSession, catalogue
from krr_household.pipeline import build_system

st.set_page_config(page_title="KRR-A39 Household Reasoner", layout="wide")


@st.cache_resource
def system():
    return build_system()


S = system()
reasoner, markov = S["reasoner"], S["markov"]
st.title("Household Device Commonsense Reasoner (KRR-A39)")
st.caption("Muhammad Faisal - 17016 | Defaults, exceptions and belief revision over a Markov model "
           "(UCI Appliances Energy Prediction)")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Reasoner", "Belief revision demo", "Markov tables", "Knowledge base", "Test cases"])

# ------------------------------------------------------------------ tab 1
with tab1:
    c1, c2 = st.columns([1, 2])
    with c1:
        st.subheader("Facts")
        period = st.selectbox("Period", ["(unknown)"] + PERIODS, index=1)
        wk = st.selectbox("Weekend", ["(unknown)", "No", "Yes"])
        lights = st.selectbox("Lights on", ["(unknown)", "No", "Yes"])
        cur = st.selectbox("Current state (meter)", ["(unknown)"] + STATES)
        cook = st.checkbox("Kitchen humidity rising")
        st.markdown("**Exceptions reported**")
        flags = {k: st.checkbox(k) for k in ["power_outage", "sensor_fault", "device_fault", "away_mode",
                                              "guests", "power_saving", "appliance_cycle"]}
        last = "(none)"
        since = 0
        if flags["sensor_fault"]:
            last = st.selectbox("Last reliable state", ["(none)"] + STATES, index=2)
            since = st.number_input("Steps since then", 0, 20, 1)
    facts = {}
    if period != "(unknown)": facts["period"] = period
    if wk != "(unknown)": facts["weekend"] = wk == "Yes"
    if lights != "(unknown)": facts["lights_on"] = lights == "Yes"
    if cur != "(unknown)": facts["current_state"] = cur
    if cook: facts["kitchen_humidity_rising"] = True
    facts.update({k: True for k, v in flags.items() if v})
    pred = reasoner.predict(facts, last_reliable=None if last == "(none)" else last, steps_since=int(since))
    with c2:
        st.subheader(f"Predicted next state: {pred.best}")
        df = pd.DataFrame({"Markov only": pred.markov, "Hybrid": pred.dist}).loc[STATES]
        st.bar_chart(df)
        st.dataframe(df.style.format("{:.3f}"), width="stretch")
        b = pred.belief
        st.markdown(f"**Expected states:** {sorted(b.expected) or 'none'}  (via {b.expected_by or '-'}, "
                    f"{'HARD' if b.hard else 'soft'})")
        st.markdown("**Derived literals:** " + (", ".join(f"{k}={v[0]} ({v[1]})" for k, v in b.literals.items()) or "-"))
        with st.expander("Derivation trace", expanded=True):
            st.code("\n".join(b.trace) or "(nothing fired)")
        for n in pred.notes:
            st.info(n)

# ------------------------------------------------------------------ tab 2
with tab2:
    st.write("Tell / retract facts step by step and see what is retracted, revised, defeated and restored.")
    if "ss" not in st.session_state:
        st.session_state.ss = ReasoningSession()
        st.session_state.out = []
    ss = st.session_state.ss
    a, b_, c = st.columns(3)
    key = a.selectbox("Fact", ["period", "weekend", "lights_on", "current_state", "power_outage", "sensor_fault",
                               "device_fault", "away_mode", "guests", "power_saving", "appliance_cycle"])
    if key == "period": val = b_.selectbox("Value", PERIODS)
    elif key == "current_state": val = b_.selectbox("Value", STATES)
    else: val = b_.selectbox("Value", [True, False])
    if c.button("TELL"):
        st.session_state.out.append(ss.tell(**{key: val}).render())
    if c.button("RETRACT"):
        st.session_state.out.append(ss.untell(key).render())
    if c.button("Reset"):
        st.session_state.ss = ReasoningSession(); st.session_state.out = []; st.rerun()
    st.write("Facts:", ss.facts)
    st.code("\n\n".join(st.session_state.out) or "(no operations yet)")

# ------------------------------------------------------------------ tab 3
with tab3:
    which = st.selectbox("Transition table", ["Global"] + PERIODS)
    m = markov.table(None if which == "Global" else which)
    st.dataframe(m.style.format("{:.3f}").background_gradient(cmap="Blues", vmin=0, vmax=1), width="stretch")
    st.write("Stationary distribution:", {k: round(v, 3) for k, v in markov.stationary(None if which == "Global" else which).items()})
    st.write("Thresholds (Wh / 10 min):", {k: round(v, 2) for k, v in S["thresholds"].items()})

# ------------------------------------------------------------------ tab 4
with tab4:
    st.dataframe(pd.DataFrame(catalogue()).astype(str), width="stretch", hide_index=True)

# ------------------------------------------------------------------ tab 5
with tab5:
    if st.button("Run all test cases"):
        res = test_cases.run_all(S, verbose=False)
        st.success(f"{sum(r['passed'] for r in res)}/{len(res)} passed")
        st.dataframe(pd.DataFrame(res), width="stretch", hide_index=True)
