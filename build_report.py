"""
Builds the project report (Word) from outputs/results.json + figures.
    python build_report.py
Edit the CONFIG block below before submission.
"""
import json, re
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

# ------------------------------------------------------------------ CONFIG
CONFIG = {
    "university": "[Enter University Name]",
    "department": "Department of Artificial Intelligence",
    "course": "Knowledge Representation and Reasoning (KRR)",
    "program": "BS Artificial Intelligence - 5th Semester",
    "title": "Household Device Commonsense Reasoner",
    "project_id": "KRR-A39",
    "student": "Muhammad Faisal",
    "reg_no": "17016",
    "instructor": "[Enter Instructor Name]",
    "date": "December 2026",
}
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
FIG = OUT / "figures"
R = json.load(open(OUT / "results.json"))
BODY_FONT = "Times New Roman"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)       # A4
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Inches(1))

# ------------------------------------------------------------------ styles
def set_font(style, name, size, bold=None, color=None, italic=None):
    style.font.name = name
    style.font.size = Pt(size)
    if bold is not None: style.font.bold = bold
    if italic is not None: style.font.italic = italic
    if color: style.font.color.rgb = RGBColor(*color)
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(a)) is not None:
            del rf.attrib[qn(a)]
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), name)

st = doc.styles
set_font(st["Normal"], BODY_FONT, 12)
st["Normal"].paragraph_format.line_spacing = 1.3
st["Normal"].paragraph_format.space_after = Pt(6)
for name, size, before, after in [("Heading 1", 16, 18, 8), ("Heading 2", 13.5, 12, 4), ("Heading 3", 12, 8, 3)]:
    set_font(st[name], BODY_FONT, size, bold=True, color=(0x1F, 0x2A, 0x44))
    pf = st[name].paragraph_format
    pf.space_before, pf.space_after, pf.keep_with_next, pf.line_spacing = Pt(before), Pt(after), True, 1.15
set_font(st["Caption"], BODY_FONT, 10.5, bold=False, italic=True, color=(0x33, 0x33, 0x33))
st["Caption"].paragraph_format.space_after = Pt(10)
st["Caption"].paragraph_format.line_spacing = 1.0

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)

def add_field(par, instr):
    r = par.add_run()
    for t, txt in (("begin", None), (None, instr), ("end", None)):
        if t:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
        r._r.append(e)
    return r

# ------------------------------------------------------------------ helpers
counters = {"fig": 0, "tab": 0}

def H1(t, newpage=None):
    if newpage is None:
        newpage = t.startswith(("1.", "6.", "7.", "9."))
    if newpage:
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        doc.paragraphs[-1].paragraph_format.space_after = Pt(0)
    doc.add_heading(t, 1)

def H2(t): doc.add_heading(t, 2)
def H3(t): doc.add_heading(t, 3)

def runs(p, text, italic=False):
    for chunk in re.split(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*)", text):
        if not chunk: continue
        if chunk.startswith("**"): r = p.add_run(chunk[2:-2]); r.bold = True
        elif chunk.startswith("*") and len(chunk) > 2: r = p.add_run(chunk[1:-1]); r.italic = True
        else: r = p.add_run(chunk)
        if italic: r.italic = True

def P(text, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=False):
    p = doc.add_paragraph()
    p.alignment = align
    for chunk in re.split(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*)", text):
        if not chunk: continue
        if chunk.startswith("**"): run = p.add_run(chunk[2:-2]); run.bold = True
        elif chunk.startswith("*") and len(chunk) > 2: run = p.add_run(chunk[1:-1]); run.italic = True
        else: run = p.add_run(chunk)
        if italic: run.italic = True
    return p

def BUL(items, style="List Bullet"):
    for it in items:
        p = doc.add_paragraph(style=style)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.3
        p.paragraph_format.space_after = Pt(3)
        runs(p, it)

def EQ(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(4), Pt(8)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text); r.italic = True; r.font.name = "Cambria Math"; r.font.size = Pt(12)

def CODE(text, size=8):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]
    shade(c, "F4F4F4")
    c.paragraphs[0].text = ""
    lines = text.strip("\n").split("\n")
    for i, ln in enumerate(lines):
        p = c.paragraphs[0] if i == 0 else c.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(ln if ln else " ")
        r.font.name = "Consolas"; r.font.size = Pt(size)
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def FIGURE(fname, caption, width=6.0):
    counters["fig"] += 1
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(str(FIG / fname), width=Inches(width))
    c = doc.add_paragraph(f"Figure {counters['fig']}: {caption}", style="Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER

def TABLE(header, rows, widths, caption, size=9.5, align_first_left=True):
    counters["tab"] += 1
    c = doc.add_paragraph(f"Table {counters['tab']}: {caption}", style="Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.keep_with_next = True
    c.paragraph_format.space_after = Pt(4)
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]; cell.text = ""
        r = cell.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = RGBColor(255, 255, 255)
        shade(cell, "1F2A44")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
            if ri % 2 == 1: shade(cells[i], "EEF2F8")
    tblPr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    for i, w in enumerate(widths):
        t.columns[i].width = Inches(w)
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_after = Pt(1)
    # repeat header row
    trPr = t.rows[0]._tr.get_or_add_trPr(); h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def snippet(path, start, end):
    txt = (ROOT / path).read_text().split("\n")
    s = next(i for i, l in enumerate(txt) if start in l)
    e = next(i for i in range(s + 1, len(txt)) if end in txt[i])
    return "\n".join(txt[s:e])

f3 = lambda x: f"{x:.3f}"
pct = lambda x: f"{100 * x:.1f}%"

# ------------------------------------------------------------------ data shortcuts
q, th, ns = R["quality"], R["thresholds"], R["next_state"]
STATES = ["STANDBY", "NORMAL", "HIGH", "SURGE"]
PERIODS = ["NIGHT", "MORNING", "DAY", "EVENING"]
cat = {c["id"]: c for c in R["catalogue"]}
tests = R["tests"]
n_pass = sum(t["passed"] for t in tests)
dc = ns["_default_coverage"]
fi, os_, sens = R["fault_injection"], R["outage_stress"], R["eps_sensitivity"]
TG = R["transition_global"]      # TG[col][row]

# ================================================================== TITLE PAGE
def centered(text, size, bold=False, after=6, color=None, italic=False):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(after); p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text); r.bold = bold; r.italic = italic; r.font.size = Pt(size)
    if color: r.font.color.rgb = RGBColor(*color)
    return p

for _ in range(2): doc.add_paragraph()
centered(CONFIG["university"].upper(), 20, True, 4, (0x1F, 0x2A, 0x44))
centered(CONFIG["department"], 14, False, 4)
centered(CONFIG["program"], 12, False, 30)
centered("FINAL PROJECT REPORT", 14, True, 6, (0x55, 0x55, 0x55))
centered(f"Course: {CONFIG['course']}", 13, False, 40)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(4)
p.paragraph_format.border = None
centered(CONFIG["title"], 26, True, 6, (0x1F, 0x2A, 0x44))
centered("Default Reasoning, Exceptions and Belief Revision over a Markov Model of Household Appliance Behaviour", 13, False, 4, italic=True)
centered(f"Project ID: {CONFIG['project_id']}", 12, True, 50)
tbl = doc.add_table(rows=4, cols=2); tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, (a, b) in enumerate([("Student Name", CONFIG["student"]), ("Registration No.", CONFIG["reg_no"]),
                            ("Instructor", CONFIG["instructor"]), ("Submission", CONFIG["date"])]):
    c0, c1 = tbl.rows[i].cells
    c0.width, c1.width = Inches(2.0), Inches(3.4)
    c0.text, c1.text = "", ""
    r = c0.paragraphs[0].add_run(a + ":"); r.bold = True; r.font.size = Pt(13)
    r = c1.paragraphs[0].add_run(b); r.font.size = Pt(13)
    for c in (c0, c1):
        c.paragraphs[0].paragraph_format.space_after = Pt(6)
        c.paragraphs[0].paragraph_format.line_spacing = 1.15

# ================================================================== 1 INTRODUCTION
H1("1. Introduction")
H2("1.1 Background")
P("A modern household contains dozens of electrical devices - refrigerators, heaters, washing machines, "
  "televisions, lights, chargers - and a growing number of sensors that report on them. Smart meters and home "
  "energy-management systems turn this stream of readings into services such as load forecasting, fault "
  "detection and demand response. Yet a data stream alone does not tell the system what is *normal*. A person "
  "who sees a meter showing low consumption at 03:00 does not need a statistical model to conclude that the "
  "house is asleep; a person who learns that the neighbourhood has lost power immediately stops expecting the "
  "fridge to hum. This kind of everyday, defeasible knowledge is called **commonsense reasoning**.")
P("Commonsense knowledge has a characteristic logical shape. It is made of generalisations that hold "
  "*normally* but not *always* (\"at night the house is quiet\"), and it is revised, not merely extended, when "
  "new information arrives (\"...unless there is a party\"). Classical logic is monotonic: adding premises can "
  "never remove conclusions, so it cannot express this behaviour. Knowledge Representation and Reasoning (KRR) "
  "therefore studies **non-monotonic** formalisms - default logic, circumscription, truth-maintenance systems "
  "and belief revision - that capture reasoning with defaults, exceptions and incomplete knowledge.")
P("At the same time, household devices behave stochastically. The next reading depends on what the device is "
  "doing now, and transitions between operating modes occur with measurable frequencies. **Markov models** "
  "describe exactly this: a set of states, a transition table and a transition probability for every pair of "
  "states. This project combines the two views - a symbolic knowledge base of defaults and exceptions and a "
  "probabilistic Markov chain - into one reasoner for household devices.")
H2("1.2 Overview of the Selected Project")
P(f"This report documents project **{CONFIG['project_id']} - {CONFIG['title']}**. The task statement asks for a "
  "system that uses the UCI *Appliances Energy Prediction* data as context for household appliances and energy "
  "use, builds default assumptions about normal device behaviour, and revises those assumptions when power, "
  "sensor or device-fault exceptions are introduced. The required KRR concepts are Markov models, states, "
  "transitions, transition probabilities, commonsense defaults, exceptions, belief revision, and a Python "
  "implementation covering commonsense reasoning, defaults, exceptions, incomplete knowledge and non-monotonic "
  "updates. The advanced-scope deliverable is a state/transition model or default-rule knowledge base, a "
  "transition table or exception trace, sample predictions and limitations, with at least 16 rules or knowledge "
  "elements and 12 test cases.")
P(f"The implemented system contains **{R['n_elements']} knowledge elements** (13 defaults, 7 exceptions and 3 "
  f"meta-rules), a first-order Markov chain with one global and four period-conditioned transition tables over "
  f"four device states, a belief-revision session that reports every retraction and restoration, and a hybrid "
  f"reasoner that turns both into a probability distribution over the next state. It is evaluated on "
  f"{q['rows_clean']:,} real ten-minute observations with {len(tests)} test cases ({n_pass} passing) and three "
  "experiments (prediction quality, default-rule validation, exception stress tests).")
H2("1.3 Contributions")
BUL([
    "A documented pipeline that converts the raw UCI energy readings into a symbolic state sequence "
    "(STANDBY, NORMAL, HIGH, SURGE) without information leakage.",
    "A default-logic style knowledge base with abnormality-based exceptions, specificity ordering and strict-over-default precedence.",
    "A truth-maintenance session that explains *what changed and why* after every new or withdrawn fact.",
    "A hybrid reasoner in which defaults act as soft preferences and exceptions act as hard constraints over a Markov prediction, including a regime-change rule for exceptions that invalidate the learned dynamics.",
    "An honest empirical study that validates each commonsense default against data, including those the data does not support.",
])
H2("1.4 Report Organisation")
P("Section 2 states the problem; Section 3 lists objectives; Section 4 reviews related work; Section 5 explains "
  "the KRR techniques and algorithms; Section 6 describes the system design, dataset preparation and Python "
  "implementation; Section 7 presents results and discussion; Section 8 concludes with recommendations; "
  "Section 9 lists references.")

# ================================================================== 2 PROBLEM STATEMENT
H1("2. Problem Statement")
H2("2.1 The Problem")
P("Given a stream of household appliance-energy readings together with a few contextual facts (time of day, "
  "whether lights are on, whether the home is known to be occupied, whether a power cut or a faulty meter has "
  "been reported), the system must **predict what a device or appliance group will normally do next, explain "
  "the prediction, and revise it correctly when exceptional information arrives**.")
P("Three properties make this problem unsuitable for either a purely logical or a purely statistical solution:")
BUL([
    "**Defeasibility.** \"Appliances are quiet at night\" is true most of the time. A rule-based system that treats it as a strict implication produces contradictions the first time a device is stuck on at 03:00.",
    "**Incomplete knowledge.** In practice the system rarely knows everything: occupancy is unobserved, a meter may be offline, fault flags arrive late. The reasoner must still produce sensible answers from whatever is known and must not invent facts it cannot support.",
    "**Regime change.** After a power outage the learned transition probabilities no longer apply - the chain trained on normal operation would assign almost zero probability to the only possible outcome. A purely statistical model has no vocabulary to say so.",
])
H2("2.2 Research Questions")
BUL([
    "RQ1 - Can everyday commonsense about household devices be expressed as a compact set of defaults and exceptions that behave non-monotonically?",
    "RQ2 - How well do these hand-written defaults agree with real consumption data?",
    "RQ3 - Does combining defaults with a Markov chain improve next-state prediction in normal operation?",
    "RQ4 - Does the combination remain reliable when sensor faults or outages are introduced?",
], style="List Bullet")
H2("2.3 Scope and Assumptions")
BUL([
    "The data describe the **aggregate appliance load of one house** (Wh per 10 minutes), not individual devices. \"Device state\" therefore means the operating level of the household appliance load.",
    "Exceptions (outage, fault, guests, away mode) are not labelled in the dataset. They are introduced as *facts told to the reasoner* and by controlled simulation, and are evaluated as such.",
    "Time is discretised at the 10-minute sampling rate and a first-order Markov assumption is made.",
    "Unknown exception flags are treated as absent (negation as failure); this closed-world default for faults is itself a documented commonsense assumption.",
])

# ================================================================== 3 OBJECTIVES
H1("3. Project Objectives")
P("The main aim is to design, implement and evaluate a Python system that reasons about normal and exceptional "
  "household-device behaviour using KRR techniques. The objectives and the evidence that each has been reached "
  "are summarised in Table 1.")
TABLE(["#", "Objective", "Expected outcome / evidence"], [
    ["O1", "Prepare the UCI dataset and abstract it into symbolic device states", "Reproducible pipeline, state thresholds, state distribution (Sec. 6.2)"],
    ["O2", "Build a Markov model with states, transitions and transition probabilities", "Global and period-conditioned transition tables (Sec. 7.2)"],
    ["O3", "Encode commonsense defaults for normal device behaviour", "13 defaults D01-D13 (Sec. 6.4)"],
    ["O4", "Encode exceptions for power, sensor and device-fault situations", "7 exceptions E01-E07 and 3 meta-rules (Sec. 6.4)"],
    ["O5", "Implement non-monotonic belief revision with explanations", "Session with TELL / RETRACT, revision reports, traces (Sec. 6.5, 7.8)"],
    ["O6", "Handle incomplete knowledge", "Reasoning with missing facts; test TC10"],
    ["O7", "Combine symbolic and probabilistic reasoning into predictions", "Hybrid reasoner and its evaluation (Sec. 6.6, 7.3)"],
    ["O8", "Validate with at least 12 test cases and report limitations", f"{len(tests)} test cases, {n_pass} passing (Sec. 7.7); limitations (Sec. 7.10)"],
], [0.45, 3.1, 2.7], "Project objectives and evidence")
P("**Success criteria.** (i) at least 16 knowledge elements; (ii) at least 12 passing test cases covering "
  "defaults, each exception type, belief revision in both directions, incomplete knowledge and conflicting "
  "exceptions; (iii) every transition row is a valid probability distribution; (iv) every default is "
  "validated against the data and the result reported whether favourable or not.")

# ================================================================== 4 LITERATURE REVIEW
H1("4. Literature Review")
H2("4.1 Commonsense Reasoning and Default Logic")
P("The difficulty of formalising everyday reasoning was recognised early in artificial intelligence. McCarthy "
  "(1980) argued that human reasoning routinely jumps to conclusions that later evidence can overturn, and "
  "proposed *circumscription*, which minimises the extension of abnormality predicates. In the resulting "
  "style, a rule reads \"birds fly unless abnormal\"; adding the fact that a bird is a penguin makes it "
  "abnormal and withdraws the conclusion. This project follows the same device: each default D has an "
  "abnormality condition and every exception rule *derives* abnormality for the defaults it defeats.")
P("Reiter (1980) introduced **default logic**, where a default has a prerequisite, a justification and a "
  "consequent: if the prerequisite is derivable and the justification is consistent with what is believed, the "
  "consequent may be concluded. McDermott and Doyle (1980) proposed a non-monotonic modal logic with a similar "
  "consistency operator. Brewka, Dix and Konolige (1997) give a comprehensive overview and show that these "
  "formalisms differ mainly in how they select among competing sets of default conclusions (\"extensions\"). "
  "Brachman and Levesque (2004) place defaults within the wider KRR landscape together with frames, "
  "description logics and rule systems, while Mueller (2014) shows how commonsense domains can be axiomatised "
  "with the event calculus.")
P("A practically important question is how conflicts between defaults are resolved. The classical answer is "
  "**specificity**: the more specific default wins (\"penguins do not fly\" over \"birds fly\"). The knowledge base "
  "built here adopts specificity as meta-rule M1, e.g. \"weekend mornings start late\" overrides \"mornings are busy\".")
H2("4.2 Truth Maintenance and Belief Revision")
P("Doyle (1979) described the **truth maintenance system (TMS)**, which records the justifications of every "
  "belief so that, when an assumption is withdrawn, all beliefs depending solely on it are withdrawn too. The "
  "AGM theory of belief revision (Alchourron, Gardenfors and Makinson, 1985) provides rationality postulates "
  "for contraction and revision of a belief set. Both lines of work motivate meta-rule M3 of this project: "
  "after every change the belief state is re-derived from the facts, which guarantees consistency and yields "
  "a precise report of what was retracted, what was revised and what was restored. The implementation is a "
  "pragmatic recomputation rather than an incremental TMS, which is adequate for a knowledge base of this size.")
H2("4.3 Reasoning About Faults")
P("Reiter (1987) formulated **diagnosis from first principles**: components are assumed to behave normally "
  "unless observations force the assumption that they are abnormal. This is precisely the status of the "
  "\"mains power is available\" and \"meter reading is reliable\" defaults (D09, D10) here: they hold unless an "
  "outage or sensor-fault exception is reported. The treatment of unknown fault flags as absent corresponds to "
  "the same closed-world assumption used in model-based diagnosis.")
H2("4.4 Markov Models of Appliance and Household Behaviour")
P("Markov chains (Norris, 1997) model a system as a sequence of states in which the future depends on the "
  "present through a transition matrix. Hidden Markov models, popularised by Rabiner (1989), add a hidden state "
  "layer and are widely used for appliance recognition. Hart (1992) founded non-intrusive appliance load "
  "monitoring (NILM), whose central idea is to infer which devices are active from aggregate power readings; "
  "since then Markov-type models of appliance operating modes have been a standard tool. Unlike NILM, the "
  "present project does not disaggregate devices; it models the *aggregate operating level* and uses the "
  "model as the probabilistic half of a hybrid reasoner.")
H2("4.5 The Appliances Energy Prediction Dataset")
P("The dataset used here was published by Candanedo, Feldheim and Deramaix (2017) and is hosted in the UCI "
  "Machine Learning Repository (Dua and Graff, 2019). It records, at ten-minute resolution over about four and "
  "a half months, the appliance and lighting energy use of a low-energy house in Belgium together with "
  "temperature and humidity from a wireless sensor network in nine rooms and weather data from a nearby "
  "airport station. The original study trained regression models (for example gradient boosting and random "
  "forests) to predict appliance energy from the sensor and weather variables and identified the importance "
  "of time-of-day features. This project uses the same data for a different purpose: instead of regressing "
  "the numeric load, it abstracts the load into symbolic states and asks what a commonsense reasoner can "
  "say about them.")
H2("4.6 Hybrid Symbolic-Probabilistic Approaches and the Gap")
P("Answer-set programming (Gelfond and Lifschitz, 1988) and probabilistic logic programming both aim to "
  "reconcile logical defaults with uncertainty. Textbook treatments (Russell and Norvig, 2020) present "
  "probabilistic reasoning and logical knowledge as complementary. For household energy data, however, "
  "published work concentrates on numerical prediction and disaggregation rather than on explicit, "
  "explainable default and exception knowledge. The gap addressed by this project is a small, transparent "
  "and testable system in which (a) commonsense defaults are explicit and individually validated against "
  "real data, (b) exceptions retract and restore conclusions in a way that can be traced, and (c) the "
  "symbolic layer modulates a learned probabilistic model rather than replacing it.")

# ================================================================== 5 METHODOLOGY
H1("5. Methodology")
P("This section explains the KRR techniques used and how they are combined. Implementation details follow in "
  "Section 6.")
H2("5.1 Overall Approach")
P("The method has four layers. (1) **State abstraction** turns numeric readings into a small set of symbolic "
  "states. (2) A **Markov chain** learns, from the training period, how states follow one another. (3) A "
  "**default-and-exception knowledge base** captures what is normal and when normality is suspended. (4) A "
  "**hybrid reasoner** modulates the Markov prediction with the beliefs derived by the knowledge base. A "
  "belief-revision session wraps the knowledge base so that facts can be told and withdrawn over time.")
H2("5.2 State Abstraction")
P(f"Let a_t be the appliance energy (Wh per ten minutes) at time step t. The state S_t is defined from "
  f"percentiles of the training data only (Table 2): STANDBY if a_t <= P25 ({th['p25']:.0f} Wh), NORMAL if "
  f"P25 < a_t <= P75 ({th['p75']:.0f} Wh), HIGH if P75 < a_t <= P95 ({th['p95']:.0f} Wh) and SURGE above P95. "
  "Percentile thresholds were chosen instead of fixed wattages because the dataset reports a whole-house "
  "load whose absolute scale is specific to one building; percentiles also guarantee that every state is "
  "observed often enough to estimate transition probabilities.")
TABLE(["State", "Definition (train percentiles)", "Commonsense meaning"], [
    ["STANDBY", f"a <= {th['p25']:.0f} Wh", "Only always-on loads (fridge, standby electronics)"],
    ["NORMAL", f"{th['p25']:.0f} < a <= {th['p75']:.0f} Wh", "Ordinary household activity"],
    ["HIGH", f"{th['p75']:.0f} < a <= {th['p95']:.0f} Wh", "Heavier activity (cooking, several appliances)"],
    ["SURGE", f"a > {th['p95']:.0f} Wh", "Short, intense peaks (oven, washer heating, kettle)"],
], [1.1, 2.3, 2.9], "Device-state definitions")
P("Each time step is also assigned a **day period** - NIGHT (00-05), MORNING (06-11), DAY (12-17) or EVENING "
  "(18-23) - a weekend flag, a lights-on flag (lights > 0 Wh) and a *kitchen-humidity-rising* flag, which is "
  f"true when the ten-minute increase of RH_1 exceeds the 90th percentile of training increases "
  f"({th['rh_rise']:.3f} percentage points). The last flag is a proxy for cooking activity.")
H2("5.3 Markov Model")
P("A first-order Markov chain over the state set S = {STANDBY, NORMAL, HIGH, SURGE} assumes that the next "
  "state depends only on the current state:")
EQ("P(S(t+1) = j | S(t) = i, S(t-1), ..., S(0)) = P(S(t+1) = j | S(t) = i) = p_ij")
P("The transition probabilities are estimated from the training sequence by counting transitions n_ij and "
  "applying Laplace (add-alpha, alpha = 1) smoothing so that no probability is exactly zero:")
EQ("p_ij = ( n_ij + alpha ) / ( sum_k n_ik + 4 * alpha )")
P("Two versions are estimated: a global matrix P and four **period-conditioned matrices** P_p, where p is the "
  "day period at time t. The period-conditioned version encodes the commonsense observation that the same "
  "current state leads to different futures at night and in the evening. Derived quantities used in the "
  "analysis are the n-step distribution (matrix power), the stationary distribution pi, which satisfies "
  "pi = pi P, and the mean sojourn time of a state, 10 / (1 - p_ii) minutes.")
EQ("P(S(t+n) = j | S(t) = i) = (P^n)_ij          pi P = pi          E[sojourn(i)] = 10 / (1 - p_ii) min")
H2("5.4 Default Rules, Exceptions and Specificity")
P("The knowledge base distinguishes **defaults** (defeasible rules) from **exceptions** (strict rules that "
  "defeat defaults). A default has the form")
EQ("D:  prerequisite  :  not ab(D)  /  conclusion")
P("meaning \"if the prerequisite holds and D has not been declared abnormal, conclude the conclusion\". A "
  "conclusion is either a literal (for example occupied = True) or an *expectation*, i.e. a set X of device "
  "states that is considered normal in the current context. An exception has the form")
EQ("E:  condition  /  ab(D1), ab(D2), ... ;  strict literals ;  strict expectation")
P("so that when its condition holds it makes the listed defaults abnormal (they are *defeated*) and may assert "
  "literals and expectations of its own. Three meta-rules govern interaction:")
BUL([
    "**M1 - Specificity.** Each rule has a specificity number. When several fired rules propose an expectation, the proposals with the highest specificity win and are united on ties. Exceptions are given higher specificity than defaults (Table 6).",
    "**M2 - Strict over default.** A literal asserted by an exception overrides a default literal for the same atom, e.g. away_mode forces occupied = False although the lights are on.",
    "**M3 - Belief revision.** After every TELL or RETRACT the complete belief state is recomputed; conclusions without remaining support are retracted and reported.",
])
P("Because defaults may depend on literals produced by other defaults (D04 needs occupied, which D06 derives), "
  "inference is a forward-chaining loop that iterates until the set of derived literals no longer changes.")
H2("5.5 Incomplete Knowledge")
P("Every fact is optional. A default whose prerequisite mentions an unknown fact is simply *not applicable* - it "
  "neither fires nor is blocked. Exception flags that are never mentioned are treated as false. As a result the "
  "reasoner degrades gracefully: with only the period known it still returns the night or morning expectation "
  "(test TC01); with nothing known about the current state it falls back to the period-stationary distribution "
  "of the Markov chain (test TC10). Conclusions are never drawn from absent facts.")
H2("5.6 Belief Revision as Non-monotonic Update")
P("The reasoning session keeps a fact base F. TELL adds or overwrites facts, RETRACT removes them. After each "
  "operation the previous belief state B_old and the new belief state B_new are compared:")
BUL([
    "**retracted** = literals in B_old that are absent in B_new (for example occupied, once the lights fact that supported it is withdrawn),",
    "**revised** = literals whose truth value changed (operational: True to False under an outage),",
    "**defeated / restored** = defaults that became blocked, respectively unblocked,",
    "**expectation change** = old versus new expected-state set.",
])
P("The same mechanism is non-monotonic in both directions: telling power_outage removes the default conclusion "
  "operational = True; retracting power_outage later restores it. This is the behaviour classical monotonic "
  "logic cannot provide.")
H2("5.7 Hybrid Prediction")
P("For a context with facts F the reasoner returns a distribution over the next state. Let M(s) be the Markov "
  "probability (from the current state if the reading is reliable, otherwise from the last reliable state "
  "advanced n steps, otherwise from the stationary distribution) and X the expected-state set of the belief "
  "state. Then")
EQ("w(s) = M(s) * 1            if s in X          w(s) = M(s) * eps     if s not in X          P(s) = w(s) / sum_s' w(s')")
P("where eps = 0.40 for soft expectations (defaults, specificity < 5) and eps = 0.02 for hard expectations "
  "(exceptions with specificity >= 5). Defaults are therefore preferences that make unusual states less likely "
  "without forbidding them, whereas exceptions are almost constraints. **Regime change:** if a hard expectation "
  "leaves less than 5% of the Markov mass inside X - for instance a power outage after a SURGE reading - the "
  "chain's evidence about the future is judged inapplicable and the prior is replaced by the period-stationary "
  "distribution restricted to X (98%) plus a 2% leak. Without this rule a strict exception could not override "
  "an extreme previous state (this was discovered through test TC12 during development, see Section 7.7).")
H2("5.8 Evaluation Methodology")
BUL([
    "**Chronological split.** The first 80% of observations (until early April) train the thresholds and Markov tables; the last 20% test. Nothing from the test period is used to set any parameter.",
    "**Prediction quality.** One-step-ahead top-1 accuracy, macro-F1 and mean negative log-likelihood (NLL) are compared for five predictors: majority class, persistence (next = current), global Markov, period-conditioned Markov and the hybrid reasoner.",
    "**Default validation.** For each default with an expectation set X, the *hit rate* (share of cases in which the next state lies in X) is compared with the *chance rate* (the share expected if X were chosen with the training state frequencies).",
    "**Exception stress tests.** (a) Sensor-fault injection: a growing fraction of readings is replaced by an implausible spike; a naive chain consumes the value, the hybrid reasoner detects the implausibility and asserts E02. (b) Outage scenario: a power outage starting in the next interval, whose true effect is minimal consumption.",
    "**Unit-style tests.** Fourteen scripted scenarios check each knowledge element and the non-monotonic behaviour (Section 7.7).",
])

# ================================================================== 6 SYSTEM DESIGN AND IMPLEMENTATION
H1("6. System Design and Implementation")
H2("6.1 Architecture")
P("The system is a small Python package, krr_household, with one module per concern. Figure 1 shows the data "
  "flow: the raw dataset is cleaned and abstracted into states; the Markov model is trained on the training "
  "part; the knowledge base and its session wrapper receive facts; the hybrid reasoner merges both sources "
  "and returns a next-state distribution together with an explanation and a revision trace.")
FIGURE("fig_architecture.png", "System architecture of the Household Device Commonsense Reasoner", 5.9)
TABLE(["Module", "Responsibility"], [
    ["data_prep.py", "Load, clean, feature engineering, chronological split, thresholds, state discretisation, plausibility check"],
    ["markov_model.py", "Count-based Markov chain (global and per period), n-step, stationary law, sojourn time, evaluation"],
    ["knowledge_base.py", "Rule objects (13 defaults, 7 exceptions, 3 meta-rules), inference engine, belief state, reasoning session"],
    ["reasoner.py", "Hybrid next-state prediction with soft/hard constraints and regime change"],
    ["pipeline.py", "build_system(): data -> model -> reasoner; translation of a data row into facts"],
    ["test_cases.py", "14 scripted test cases with expected and observed results"],
    ["evaluate.py", "All experiments, figures, tables (CSV/JSON) and logs"],
    ["main.py", "Command line: demo, interactive, test, tables, rules"],
], [1.6, 4.7], "Python modules")
H2("6.2 Dataset and Preparation")
P(f"**Source.** UCI Machine Learning Repository, *Appliances Energy Prediction* (dataset 374), file "
  f"energydata_complete.csv. It contains {q['rows_raw']:,} rows and {q['columns_raw']} columns sampled every ten "
  f"minutes from {q['date_start'][:10]} to {q['date_end'][:10]}. The target column Appliances is the energy use "
  "of appliances in Wh; lights is the energy use of light fixtures; T1-T9 and RH_1-RH_9 are temperatures (C) "
  "and relative humidities (%) in nine zones; T_out, Press_mm_hg, RH_out, Windspeed, Visibility and Tdewpoint "
  "are weather variables; rv1 and rv2 are random variables supplied for benchmarking.")
P("The preparation steps, all implemented in data_prep.py, are:")
BUL([
    "**Parsing.** The CSV pads numbers with blanks, so every column is converted with a numeric parser and the timestamp is parsed as a date-time.",
    f"**Quality checks.** Duplicate timestamps: {q['duplicate_timestamps']}; missing values: {q['missing_values']}; negative Appliances values: {q['negative_appliance_values']}; gaps other than ten minutes: {q['time_gaps_not_10min']}. The data are therefore complete and the checks are retained so that they would catch problems in a different file.",
    "**Column removal.** rv1 and rv2 are dropped because they are random numbers with no semantic meaning.",
    "**Feature derivation.** hour, weekday, weekend, day period, lights_on (lights > 0) and rh1_delta (first difference of RH_1).",
    f"**Chronological split.** {q['train_rows']:,} training and {q['test_rows']:,} test rows (80/20) - no shuffling, so no future information leaks into training.",
    "**Discretisation.** Thresholds are computed on the training part only (Table 2) and applied to the whole series.",
])
TABLE(["Statistic (Appliances, Wh / 10 min)", "Value"], [
    ["Rows after cleaning", f"{q['rows_clean']:,}"],
    ["Minimum / maximum", f"{q['appliances_min']:.0f} / {q['appliances_max']:.0f}"],
    ["Mean / median", f"{q['appliances_mean']:.1f} / {q['appliances_median']:.0f}"],
    ["Training thresholds P25 / P75 / P95", f"{th['p25']:.0f} / {th['p75']:.0f} / {th['p95']:.0f}"],
    ["Training state counts (STANDBY / NORMAL / HIGH / SURGE)", " / ".join(f"{R['state_counts_train'][s]:,}" for s in STATES)],
    ["Whole-series state counts", " / ".join(f"{R['state_counts_all'][s]:,}" for s in STATES)],
], [4.0, 2.3], "Dataset summary after preparation")
FIGURE("fig_distribution.png", "Distribution of appliance energy use with the three percentile thresholds (log scale)", 5.4)
H2("6.3 Markov Model Implementation")
P("The MarkovModel class stores raw transition counts for the global chain and for each period, normalises "
  "them with add-alpha smoothing and exposes the queries used by the reasoner. The count for a transition "
  "i -> j in period p is incremented whenever the current time step lies in p. The class also provides "
  "evaluation of top-1 accuracy and NLL for a state sequence and exports every table as a data frame/CSV file.")
CODE(snippet("krr_household/markov_model.py", "    def fit(self", "    # ----"))
H2("6.4 Knowledge Base")
P(f"The knowledge base contains {R['n_elements']} elements. Each rule is a Python object with an identifier, a "
  "natural-language reading, a condition function over a read-only view of facts and derived literals, an "
  "optional expectation set, optional literal conclusions, a specificity number and, for exceptions, the list "
  "of defaults it defeats. Table 5 lists the defaults, Table 6 the exceptions and Table 7 the meta-rules.")
rows = []
for i in [f"D{n:02d}" for n in range(1, 14)]:
    c = cat[i]
    eff = c["expect"] if c["expect"] != "-" else c["sets"]
    rows.append([i, c["text"], eff, c["specificity"]])
TABLE(["ID", "Default (reading)", "Concludes", "Spec."], rows, [0.45, 3.65, 1.7, 0.5], "Commonsense defaults D01-D13", size=9)
rows = []
for i in [f"E{n:02d}" for n in range(1, 8)]:
    c = cat[i]
    eff = "; ".join(x for x in [("expect " + c["expect"]) if c["expect"] != "-" else "", c["sets"] if c["sets"] != "-" else ""] if x)
    rows.append([i, c["text"], eff, c["defeats"], c["specificity"]])
TABLE(["ID", "Exception (reading)", "Asserts", "Defeats", "Spec."], rows, [0.45, 2.35, 1.4, 1.6, 0.5],
      "Exceptions E01-E07 (strict rules)", size=8.5)
TABLE(["ID", "Meta-rule", "Description"], [[m, cat[m]["name"], cat[m]["text"]] for m in ("M1", "M2", "M3")],
      [0.5, 1.5, 4.3], "Meta-rules governing rule interaction")
P("**Design remarks.** (i) D09 and D10 are *trivial-prerequisite* defaults: they encode the assumption that mains "
  "power and the meter are fine until proven otherwise. They are the abnormality targets of E01 and E02. (ii) "
  "D06 and D07 are conflicting ways of deriving occupancy and are mutually exclusive by construction (lights "
  "on versus off), while E04 and E05 can override either. (iii) The specificity of exceptions (4-10) "
  "reflects physical priority: a power outage (10) beats everything, a device fault (9) beats away mode (8), "
  "and so on, which is exercised by test TC14.")
H2("6.5 Inference Engine and Belief Revision Session")
P("The inference procedure is a fixpoint computation. In each iteration the engine (1) evaluates the exceptions "
  "against the facts and the literals derived so far, (2) collects the defaults they defeat, (3) fires the "
  "remaining applicable defaults, (4) derives literals (defaults first, in increasing specificity, then "
  "exceptions so that strict literals overwrite default ones) and repeats until the derived literals no longer "
  "change. Finally the expectation is resolved by specificity. The core of the implementation is shown below.")
CODE(snippet("krr_household/knowledge_base.py", "    def infer(self", "        # expectation resolution"), size=7.5)
P("The ReasoningSession class holds the fact base and implements tell and untell. After each operation it "
  "compares old and new belief states and returns a RevisionReport that lists derived, retracted and revised "
  "literals, newly defeated and restored defaults, and the change of the expectation set (see the traces in "
  "Section 7.8).")
H2("6.6 Hybrid Reasoner")
P("The HouseholdReasoner combines a MarkovModel and a KnowledgeBase. Its predict() method first asks the "
  "knowledge base for the belief state, chooses the starting state of the chain according to the reliability "
  "of the reading, applies soft or hard weighting of the expectation, and returns the final distribution, the "
  "unmodified Markov distribution and explanatory notes.")
CODE(snippet("krr_household/reasoner.py", "        markov_raw = dict(markov)", "        return Prediction("), size=7.5)
H2("6.7 Running the System")
CODE("""pip install -r requirements.txt
python -m krr_household.main demo          # scripted belief-revision demonstration
python -m krr_household.main interactive   # tell / untell / ask / trace
streamlit run app.py                       # web app (reasoner, revision demo, tables, tests)
python -m krr_household.main test          # run the 14 test cases
python -m krr_household.main rules         # print the knowledge base
python -m krr_household.main tables        # print transition tables
python -m krr_household.evaluate           # all experiments, figures, CSV/JSON, logs
python make_screenshots.py                 # console screenshots for the report
python build_report.py                     # regenerate this report from the results""", 8.5)

# ================================================================== 7 RESULTS AND DISCUSSION
H1("7. Results and Discussion")
H2("7.1 Experimental Setting")
P(f"All results below were produced by running python -m krr_household.evaluate on the real UCI file. The "
  f"training period contains {q['train_rows']:,} observations and the test period {q['test_rows']:,} "
  f"({ns['_n']:,} one-step transitions). The system was run once with fixed parameters (alpha = 1, eps_soft = 0.40, "
  "eps_hard = 0.02); the random seeds of the stress tests are fixed so that every number is reproducible. The "
  "complete console output is stored in outputs/logs.")
H2("7.2 State Distribution and Transition Tables")
P(f"The mean appliance load differs strongly across the day (Figure 3): {R['mean_by_period']['NIGHT']:.1f} Wh per "
  f"ten minutes at night, {R['mean_by_period']['MORNING']:.1f} in the morning, {R['mean_by_period']['DAY']:.1f} "
  f"during the day and {R['mean_by_period']['EVENING']:.1f} in the evening. This is the empirical basis for the "
  "time-of-day defaults D01-D04. Table 8 shows how the states are distributed in each period: at night the "
  f"house is in STANDBY {pct(R['state_by_period']['STANDBY']['NIGHT'])} of the time and almost never in HIGH or SURGE "
  f"({pct(R['state_by_period']['HIGH']['NIGHT'])} and {pct(R['state_by_period']['SURGE']['NIGHT'])}), whereas "
  "daytime and evening are dominated by NORMAL and HIGH.")
FIGURE("fig_profile.png", "Mean appliance energy by hour for weekdays and weekends", 5.4)
TABLE(["Period"] + STATES, [[p] + [pct(R["state_by_period"][s][p]) for s in STATES] for p in PERIODS],
      [1.3, 1.2, 1.2, 1.2, 1.2], "Share of each state within each day period (whole series)")
P("Table 9 and Figure 4 give the global transition matrix learned from the training period. Every row sums to "
  "one (verified by test TC12). The diagonal dominates: devices tend to stay in the state they are in, as "
  "expected for ten-minute sampling of slowly changing household activity. The off-diagonal mass shows which "
  "moves are plausible: STANDBY moves almost only to NORMAL, NORMAL moves to STANDBY or HIGH, HIGH moves to NORMAL or "
  "SURGE, and a SURGE decays mostly to HIGH.")
TABLE(["from \\ to"] + STATES, [[s] + [f"{TG[t][s]:.3f}" for t in STATES] for s in STATES],
      [1.3, 1.2, 1.2, 1.2, 1.2], "Global transition table P(next | current), training period")
FIGURE("fig_transition_global.png", "Heat map of the global transition matrix", 3.6)
P("The period-conditioned tables (Figure 5; CSV files in outputs/) show that the same current state leads to "
  "different futures depending on the period. For example, at night the probability of moving from "
  f"STANDBY to NORMAL is {R['transition_period']['NIGHT']['NORMAL']['STANDBY']:.3f}, whereas in the evening it is "
  f"{R['transition_period']['EVENING']['NORMAL']['STANDBY']:.3f}.")
FIGURE("fig_transition_periods.png", "Transition matrices conditioned on the day period", 5.0)
TABLE(["State", "Stationary probability", "Mean sojourn (min)"],
      [[s, f"{R['stationary'][s]:.3f}", f"{R['durations_min'][s]:.1f}"] for s in STATES],
      [1.6, 2.2, 2.2], "Stationary distribution and mean duration of each state (global chain)")
P("The stationary distribution says that, in the long run, the chain spends about "
  f"{pct(R['stationary']['STANDBY'])} of the time in STANDBY and only {pct(R['stationary']['SURGE'])} in SURGE. "
  "The mean sojourn times confirm the intuition that SURGE is short-lived (about "
  f"{R['durations_min']['SURGE']:.0f} minutes) whereas STANDBY persists for about {R['durations_min']['STANDBY']:.0f} minutes.")

H2("7.3 Next-State Prediction in Normal Operation")
names = ["Majority", "Persistence", "Markov (global)", "Markov (period)", "Hybrid KB+Markov"]
TABLE(["Predictor", "Accuracy", "Macro-F1", "NLL"],
      [[k, f3(ns[k]["accuracy"]), f3(ns[k]["macro_f1"]), f3(ns[k]["nll"])] for k in names],
      [2.4, 1.2, 1.2, 1.2], f"One-step prediction on the test set (n = {ns['_n']:,})")
FIGURE("fig_accuracy.png", "Top-1 accuracy of the compared predictors", 5.2)
mg, mp, hy = ns["Markov (global)"], ns["Markov (period)"], ns["Hybrid KB+Markov"]
P(f"All learned models clearly beat the majority class ({f3(ns['Majority']['accuracy'])}). Persistence and the "
  f"global chain have the same accuracy ({f3(mg['accuracy'])}), which is no coincidence: in the global matrix the "
  "most likely successor of every state is the state itself, so the most probable next state equals the current "
  "one. The chain is nevertheless far better as a *probabilistic* model: its NLL of "
  f"{f3(mg['nll'])} compares with {f3(ns['Persistence']['nll'])} for the artificial persistence distribution (0.97 "
  "for the current state, 0.01 for the others, used only to make the NLL computable). Conditioning on the day "
  f"period improves both accuracy ({f3(mp['accuracy'])}) and NLL ({f3(mp['nll'])}).")
P(f"The hybrid reasoner reaches accuracy {f3(hy['accuracy'])}, essentially the same as the period chain, but its "
  f"NLL ({f3(hy['nll'])}) and macro-F1 ({f3(hy['macro_f1'])}) are *worse* than those of the period chain "
  f"({f3(mp['nll'])} and {f3(mp['macro_f1'])}). **In normal operation the hand-written defaults therefore do "
  "not improve prediction quality**; they cost a little probabilistic sharpness because they down-weight "
  "legitimate but unexpected states. This answers RQ3 negatively and is an important result: the value of the "
  "knowledge base lies elsewhere (Sections 7.4-7.6).")
H2("7.4 Validation of the Commonsense Defaults")
P(f"Whenever at least one default expectation applied (on {dc['n']:,} of the {ns['_n']:,} test steps), the next "
  f"state fell inside the expected set in {pct(dc['hit_rate'])} of the cases. The chance rate for sets of the same "
  f"size (mean {dc['mean_set_size']:.2f} states) drawn according to the training frequencies is {pct(dc['chance_rate'])}. "
  "The defaults as a whole are thus informative, but modestly so. The per-rule picture in Table 12 is more "
  "interesting. A rule is labelled *supported* when its hit rate exceeds the chance rate by more than five "
  "percentage points, *contradicted* when it falls more than five points below, and *no evidence* otherwise.")
rows = []
for r_ in R["rule_coverage"]:
    d = r_["hit_rate"] - r_["chance_rate"]
    verdict = "supported" if d > 0.05 else ("contradicted" if d < -0.05 else "no evidence")
    rows.append([r_["id"], r_["name"], "{" + ", ".join(r_["expect"]) + "}", r_["fires"], pct(r_["hit_rate"]),
                 pct(r_["chance_rate"]), f"{100 * d:+.1f}", verdict])
TABLE(["ID", "Default", "Expectation", "Fires", "Hit", "Chance", "Diff (pp)", "Verdict"], rows,
      [0.45, 1.45, 1.35, 0.5, 0.55, 0.6, 0.6, 0.9], "Per-default validation on the test period (next state inside expectation)", size=8.5)
sup = [r_["id"] for r_ in R["rule_coverage"] if r_["hit_rate"] - r_["chance_rate"] > 0.05]
con = [r_["id"] for r_ in R["rule_coverage"] if r_["hit_rate"] - r_["chance_rate"] < -0.05]
noe = [r_["id"] for r_ in R["rule_coverage"] if abs(r_["hit_rate"] - r_["chance_rate"]) <= 0.05]
P(f"Defaults {', '.join(sup)} are supported by the data. The strongest are the night default D01, the evening "
  "default D04 and the cooking default D12, which is the intuitive result: nights are quiet, an occupied "
  "evening is busy, and rising kitchen humidity signals activity. " + (f"Default(s) {', '.join(con)} are contradicted " if con else "") +
  (f"and default(s) {', '.join(noe)} show no evidence of being better than chance. " if noe and con else
   (f"Default(s) {', '.join(noe)} show no evidence of being better than chance. " if noe else "")) +
  "Possible explanations - which are hypotheses and were not tested here - are that on this house's weekends the "
  "morning load is not particularly low (D05), that a dark house on a weekday can still run scheduled and "
  "background appliances (D08), and that a SURGE reading does not decay faster than the chain already "
  "implies (D11). The point of the validation is methodological: commonsense is a good source of hypotheses, "
  "not of facts, and each default should be checked against data before it is trusted. Figure 7 shows the "
  "hit rate by period; the evening is best explained by the defaults, the morning the worst.")
FIGURE("fig_period_coverage.png", "Share of next states inside the default expectation, by day period", 5.0)
H2("7.5 Sensitivity to the Soft-Default Penalty")
TABLE(["eps (soft)", "Accuracy", "NLL"], [[f"{s_['eps']:.1f}" + (" (default)" if s_["eps"] == 0.4 else "") +
      (" (defaults ignored)" if s_["eps"] == 1.0 else ""), f3(s_["accuracy"]), f3(s_["nll"])] for s_ in sens],
      [2.6, 1.5, 1.5], "Hybrid prediction quality for different soft-default penalties")
best = min(sens, key=lambda x: x["nll"])
P(f"Table 13 shows that the hybrid becomes monotonically better as the penalty is relaxed and is best when the "
  f"defaults are switched off (eps = {best['eps']:.1f}, NLL {f3(best['nll'])}); strong penalties (eps = 0.1 or 0.2) "
  "reduce accuracy by about three percentage points. This sensitivity analysis was run on the test set for "
  "insight only; the reported hybrid uses the pre-chosen eps = 0.40, and no parameter was tuned on test data. "
  "A practical consequence is that, for pure prediction in normal operation, defaults should be given low weight "
  "or be learned from data; their strict use is justified when they are exceptions.")
H2("7.6 Exception Stress Tests")
H3("7.6.1 Sensor-fault injection")
P("A growing fraction of current readings is replaced by an implausible value (9999 Wh, above the physical "
  "bound of 2000 Wh per interval). The naive chain treats the reading as a SURGE and predicts from it. The hybrid "
  "reasoner applies the plausibility test, asserts sensor_fault, which defeats D10 and withdraws the "
  "reliability of the reading, restarts the chain from the last reliable state and advances it by the number "
  "of intervals that have elapsed (n-step prediction).")
TABLE(["Corrupted readings", "Naive Markov", "Hybrid with E02"],
      [[f"{r_['rate'] * 100:.0f}%", f3(r_["naive"]), f3(r_["hybrid"])] for r_ in fi],
      [2.0, 1.8, 1.8], "Next-state accuracy under sensor-fault injection")
FIGURE("fig_fault_injection.png", "Accuracy under growing sensor corruption", 5.2)
P(f"Without corruption both are equal (about {f3(fi[0]['naive'])}). As corruption grows the naive chain drops "
  f"to {f3(fi[-1]['naive'])} at 30% corrupted readings, while the hybrid reasoner stays at {f3(fi[-1]['hybrid'])}, "
  "losing only a few thousandths per ten points of corruption. This is the clearest benefit of the exception "
  "mechanism: it lets the system *know that it does not know* and fall back on older, reliable information. "
  "The experiment answers RQ4 for sensor faults. It should be noted that the fault detector is an idealised "
  "range check - a real stuck-at fault would be harder to detect.")
H3("7.6.2 Power-outage scenario")
P(f"For {os_['n']} randomly chosen test steps a power outage is assumed to begin in the next interval, so that "
  f"the true next state is STANDBY. The Markov chain alone predicts STANDBY in {pct(os_['markov_only'])} of the "
  f"cases, because it has no concept of an outage. The hybrid reasoner, told power_outage = True, predicts "
  f"STANDBY in {pct(os_['hybrid'])}. This result is true *by construction* - the ground truth is defined by "
  "the scenario and not observed in the data - and is reported to demonstrate the regime-change mechanism "
  "(without it the accuracy would be limited by the chain's evidence from the previous state), not as an "
  "empirical accuracy claim.")

H2("7.7 Test Cases")
P(f"The {len(tests)} test cases (12 required plus 2 additional) are listed in Table 15. They cover default "
  "application (TC01-TC03), each exception type (TC04-TC08, TC11, TC13), belief revision in both directions "
  "(TC04, TC09), incomplete knowledge (TC10), probabilistic validity and the regime-change rule (TC12), and "
  f"conflicting exceptions (TC14). **{n_pass} of {len(tests)} test cases pass.** Two tests initially failed "
  "during development and led to real improvements: TC12 exposed that a strict exception could not override "
  "an extreme previous state, which led to the regime-change rule of Section 5.7; TC05 revealed an incorrect "
  "expectation in the test itself (the transient-surge default is not \"blocked\" after a sensor fault but "
  "simply no longer applicable because its reliability prerequisite fails), which was corrected.")
rows = [[t["id"], t["scenario"], t["expected"], t["observed"], "PASS" if t["passed"] else "FAIL"] for t in tests]
TABLE(["ID", "Scenario", "Expected", "Observed", "Result"], rows, [0.5, 1.75, 1.7, 1.95, 0.5],
      "Test cases with expected and observed results", size=8)
FIGURE("console_tests.png", "Console output of the test-case run (python -m krr_household.test_cases)", 6.2)

H2("7.8 Belief-Revision Traces")
P("The demonstration (python -m krr_household.main demo) walks through one night and shows the revision "
  "report after each event. The console output is shown in the two figures that follow. The key observations are:")
BUL([
    "**Default fires.** Telling period = NIGHT and a STANDBY reading yields the expectation {STANDBY} (D13); the hybrid gives STANDBY 0.92 against 0.82 for the chain alone.",
    "**Exception defeats defaults.** Telling device_fault = True defeats D01 and D13 (E03), the expectation changes to {HIGH, SURGE} and the hybrid prediction flips from STANDBY to HIGH (0.59) and SURGE (0.39).",
    "**Retraction restores.** Retracting device_fault restores D01 and D13 and the original prediction - non-monotonic reasoning in both directions.",
    "**Hard constraint.** A power outage makes the hybrid assign STANDBY probability 1.00, although the chain alone would give 0.82.",
    "**Unreliable reading.** After sensor_fault the reasoner discards the current reading, uses the last reliable state advanced three steps, and states so in its notes.",
])
FIGURE("console_demo_1.png", "Belief-revision demonstration, part 1", 6.2)
FIGURE("console_demo_2.png", "Belief-revision demonstration, part 2, ending with the derivation trace", 6.2)

H2("7.9 Discussion")
P("**RQ1 (representation).** Everyday device knowledge fits a compact default-and-exception form: thirteen "
  "defaults and seven exceptions were enough to express time-of-day habits, occupancy inference, device "
  "health and operating modes, and the abnormality-based encoding made exceptions easy to add without touching "
  "the defaults.")
P("**RQ2 (agreement with data).** Several defaults - night, evening and cooking - are clearly supported by "
  "data, while others are not (Table 12). The knowledge base is an explicit *hypothesis set* that can be tested, and "
  "the evaluation shows which parts of commonsense should be revised for this house.")
P("**RQ3 (normal operation).** The hybrid does not outperform the period-conditioned chain; the symbolic layer "
  "is not a free accuracy booster. Its contribution is **explainability and controllability**: every "
  "prediction comes with the rules that produced it, and a domain expert can add an exception without retraining.")
P("**RQ4 (exceptions).** Where exceptional information is available the hybrid is clearly superior: it "
  "stays robust under sensor corruption and respects outages that a purely statistical model cannot represent.")
P("**Why a hybrid.** The two halves compensate for each other's weaknesses. The Markov chain gives calibrated "
  "frequencies but is blind to rare events and regime changes; the knowledge base gives meaning to exceptional "
  "facts but cannot say how likely each normal outcome is. The soft/hard distinction between defaults and "
  "exceptions is the interface between them.")
H2("7.10 Limitations and Threats to Validity")
BUL([
    "**Aggregate load.** The dataset records the whole appliance load of one house, so states describe the household's activity level and not individual devices. Conclusions may not transfer to other houses.",
    "**Unlabelled exceptions.** The data contain no recorded outages, faults, guests or away periods. Exception behaviour is therefore demonstrated by told facts and simulation, and the outage figure is true by construction.",
    "**First-order Markov assumption.** The chain ignores longer memory (e.g. a washing cycle lasting an hour). Higher-order or hidden Markov models could capture it.",
    "**Discretisation.** Percentile thresholds are arbitrary; different thresholds would change the numbers (not the method).",
    "**Hand-written defaults.** Some defaults are not supported by the data (Table 12) and expectation sets are coarse. Parameters eps_soft, eps_hard and the regime threshold were set by reasoning, not by cross-validation.",
    "**Idealised fault detection.** The plausibility test catches out-of-range spikes only; stuck-at or drifting sensors require temporal tests.",
    "**Single test period.** The test set is one contiguous period (April to May); seasonal effects were not examined.",
    "**Recomputation-based revision.** The belief state is recomputed after every change; an incremental truth-maintenance system would scale better to large rule sets.",
])

# ================================================================== 8 CONCLUSION
H1("8. Conclusion and Future Recommendations")
H2("8.1 Conclusion")
P(f"This project built and evaluated a Household Device Commonsense Reasoner on the UCI Appliances Energy "
  f"Prediction data. The system abstracts {q['rows_clean']:,} ten-minute readings into four device states, "
  "learns global and period-conditioned Markov transition tables, and reasons with a knowledge base of "
  f"{R['n_elements']} elements - 13 commonsense defaults, 7 exceptions and 3 meta-rules - in which exceptions defeat defaults, "
  "specificity resolves conflicts, unknown facts are handled gracefully and every revision is reported and "
  "explained. A hybrid reasoner converts the beliefs into a next-state distribution with soft constraints from "
  "defaults and hard constraints from exceptions.")
P(f"All {n_pass} of {len(tests)} test cases pass. Empirically, (i) the period-conditioned Markov chain is a good "
  "probabilistic model of the household state sequence; (ii) the commonsense defaults are partly supported "
  "by data, with night, evening and cooking strongest, and a few not supported; (iii) in normal operation "
  "the defaults do not improve prediction quality, but (iv) under sensor corruption the exception mechanism "
  f"keeps accuracy near {f3(fi[-1]['hybrid'])} at 30% corrupted readings where the naive chain falls to "
  f"{f3(fi[-1]['naive'])}, and under a reported outage the hybrid gives the physically sensible answer. "
  "The project therefore achieves its goals: it demonstrates non-monotonic reasoning with defaults and "
  "exceptions over a real data-driven model and is honest about where commonsense helps and where it does not.")
H2("8.2 Future Recommendations")
BUL([
    "**Learn or tune defaults from data.** Estimate eps and expectation sets by cross-validation, or use rule-induction to propose defaults that are then reviewed by a domain expert.",
    "**Richer probabilistic layer.** Replace the first-order chain by a higher-order or hidden Markov model with latent device modes, and add the temperature, humidity and weather variables that were not used here.",
    "**Real exception data.** Evaluate on logs with annotated outages and faults, or on datasets for appliance-level monitoring, to replace simulated exceptions with observed ones.",
    "**Stronger fault detection.** Add temporal tests (stuck-at, flat-line, drift) as additional sensor-fault conditions.",
    "**Argumentation or ASP backend.** Re-implement the knowledge base in answer-set programming or a defeasible-logic tool to obtain formally defined extensions and compare them with the Python engine.",
    "**Incremental truth maintenance.** Record justifications and update beliefs incrementally for large rule bases.",
])

# ================================================================== 9 REFERENCES
H1("9. References")
REFS = [
    "Alchourron, C. E., Gardenfors, P., & Makinson, D. (1985). On the logic of theory change: Partial meet contraction and revision functions. Journal of Symbolic Logic, 50(2), 510-530.",
    "Brachman, R. J., & Levesque, H. J. (2004). Knowledge Representation and Reasoning. Morgan Kaufmann.",
    "Brewka, G., Dix, J., & Konolige, K. (1997). Nonmonotonic Reasoning: An Overview. CSLI Publications, Stanford.",
    "Candanedo, L. M., Feldheim, V., & Deramaix, D. (2017). Data driven prediction models of energy use of appliances in a low-energy house. Energy and Buildings, 140, 81-97.",
    "Doyle, J. (1979). A truth maintenance system. Artificial Intelligence, 12(3), 231-272.",
    "Dua, D., & Graff, C. (2019). UCI Machine Learning Repository. University of California, Irvine, School of Information and Computer Sciences. https://archive.ics.uci.edu",
    "UCI Machine Learning Repository. Appliances Energy Prediction (dataset 374). https://archive.ics.uci.edu/dataset/374/appliances+energy+prediction",
    "Gelfond, M., & Lifschitz, V. (1988). The stable model semantics for logic programming. In Proceedings of the 5th International Conference on Logic Programming (pp. 1070-1080). MIT Press.",
    "Hart, G. W. (1992). Nonintrusive appliance load monitoring. Proceedings of the IEEE, 80(12), 1870-1891.",
    "Harris, C. R., et al. (2020). Array programming with NumPy. Nature, 585, 357-362.",
    "Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. Computing in Science & Engineering, 9(3), 90-95.",
    "McCarthy, J. (1980). Circumscription - a form of non-monotonic reasoning. Artificial Intelligence, 13(1-2), 27-39.",
    "McDermott, D., & Doyle, J. (1980). Non-monotonic logic I. Artificial Intelligence, 13(1-2), 41-72.",
    "McKinney, W. (2010). Data structures for statistical computing in Python. In Proceedings of the 9th Python in Science Conference (pp. 56-61).",
    "Mueller, E. T. (2014). Commonsense Reasoning: An Event Calculus Based Approach (2nd ed.). Morgan Kaufmann.",
    "Norris, J. R. (1997). Markov Chains. Cambridge University Press.",
    "Rabiner, L. R. (1989). A tutorial on hidden Markov models and selected applications in speech recognition. Proceedings of the IEEE, 77(2), 257-286.",
    "Reiter, R. (1980). A logic for default reasoning. Artificial Intelligence, 13(1-2), 81-132.",
    "Reiter, R. (1987). A theory of diagnosis from first principles. Artificial Intelligence, 32(1), 57-95.",
    "Russell, S., & Norvig, P. (2020). Artificial Intelligence: A Modern Approach (4th ed.). Pearson.",
]
for i, r_ in enumerate(REFS, 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.4); p.paragraph_format.first_line_indent = Inches(-0.4)
    p.paragraph_format.line_spacing = 1.25; p.paragraph_format.space_after = Pt(4)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.add_run(f"[{i}]  {r_}")

# ================================================================== header / footer / save
sec.different_first_page_header_footer = True
hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run(f"KRR Final Project - {CONFIG['project_id']} - {CONFIG['title']}"); hr.font.size = Pt(9); hr.italic = True
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fr = fp.add_run("Page "); fr.font.size = Pt(10)
add_field(fp, "PAGE").font.size = Pt(10)

out = OUT / f"{CONFIG['project_id']}_Project_Report_{CONFIG['reg_no']}.docx"
doc.save(out)
print("saved", out)
