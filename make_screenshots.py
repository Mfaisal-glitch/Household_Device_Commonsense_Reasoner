"""Runs demo / tests / rules / tables, stores the logs and renders console 'screenshots'."""
import io, contextlib, sys
from pathlib import Path
from krr_household import main as M, test_cases
from krr_household.pipeline import build_system
from krr_household.evaluate import text_png, OUT, FIG
from krr_household.data_prep import PERIODS

FIG.mkdir(parents=True, exist_ok=True); (OUT / "logs").mkdir(exist_ok=True)
sysd = build_system()

def capture(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*a)
    return buf.getvalue()

demo = capture(M.demo, sysd)
tests = capture(test_cases.run_all, sysd)
(OUT / "logs" / "demo_log.txt").write_text(demo)
(OUT / "logs" / "test_log.txt").write_text(tests)
dl = demo.split("\n")
text_png("\n".join(dl[3:34]), FIG / "console_demo_1.png", "python -m krr_household.main demo   (part 1)", fs=6.6, width=7.0, wrap=108)
text_png("\n".join(dl[34:68]), FIG / "console_demo_2.png", "python -m krr_household.main demo   (part 2)", fs=6.6, width=7.0, wrap=108)
tl = [(l[:84] + ("..." if len(l) > 84 else "")) for l in tests.split("\n") if l.startswith("[") or "passed" in l]
text_png("\n".join(tl), FIG / "console_tests.png", "python -m krr_household.test_cases", fs=7.2, width=7.0, wrap=100)
print("screenshots done")
