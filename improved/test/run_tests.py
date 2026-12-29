"""Tests of the chain on made-up files (frozen as T1 to T5 and P1 to P4 in the frozen note).
Usage: python3 test/run_tests.py <out folder> [<folder of made-up files>] [<paper text file>]
Without the paper's text, T1 is skipped and the chain uses the made-up files' own skill names in place of Table A1.
Writes <out folder>/checks.txt. Exit code 1 if any check fails."""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "code"))
import chain  # noqa: E402

PLANTED = 0.85  # the generator's coefficient; a value of the made-up data, not of the paper


def main():
    out = sys.argv[1]
    fake = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="fake1537_")
    paper = sys.argv[3] if len(sys.argv) > 3 else None
    sys.path.insert(0, HERE)
    import make_fake  # noqa: E402
    names = None if paper else make_fake.AI_SKILLS
    os.makedirs(out, exist_ok=True)
    S = json.load(open(os.path.join(ROOT, "code", "settings.json")))
    if not os.path.exists(os.path.join(fake, "postings.csv")):
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_fake.py"), fake, "7"], check=True)
    expected = set(open(os.path.join(fake, "expected_firms.txt")).read().split())
    lines, bad = [], 0

    def check(name, ok, detail):
        nonlocal bad
        bad += (not ok)
        lines.append(f"{'PASS' if ok else 'FAIL'}\t{name}\t{detail}")

    # T1 Table A1 from the paper's text
    if paper:
        a1 = chain.read_table_a1(paper, S["vowpal_wabbit_as_one"])
        check("T1 Table A1 parse", sorted(a1) == list(range(1, 72)),
              f"entries read {len(a1)}, numbers 1 to 71 each once: {sorted(a1) == list(range(1, 72))}")
    else:
        lines.append("SKIP\tT1 Table A1 parse\tno paper text given; the made-up files' own skill names stand in for Table A1")

    base = chain.run_chain(fake, S, paper_text=paper, ai_names=names)
    m = base["results"]["dlog_sales"]
    got = set(base["firms"].loc[base["firms"].index.isin(m["used"].index), "gvkey"])
    check("T2 sample equals the generator's design", got == expected,
          f"firms in regression {m['n']}, expected {len(expected)}, same keys: {got == expected}")
    z = (m["coef"] - PLANTED) / m["se"]
    check("T3 planted coefficient recovered", abs(z) < 3 and m["n"] == len(expected),
          f"estimate {m['coef']:.4f} (se {m['se']:.4f}) against planted {PLANTED}; z = {z:.2f}")

    import pandas as pd
    tr = pd.read_csv(os.path.join(fake, "truth_d_ai.csv"), dtype={"gvkey": str})
    mm = base["firms"][["gvkey", "d_ai_share"]].merge(tr, on="gvkey", how="inner")
    gap = float((mm["d_ai_share"] - mm["d_ai_true"]).abs().max()) if len(mm) else float("nan")
    check("T6 change in AI share equals the generator's own count", len(mm) == len(expected) and gap < 1e-12,
          f"firms compared {len(mm)} of {len(expected)}; largest gap {gap:.2e}")

    nocpi = chain.run_chain(fake, S, paper_text=paper, with_cpi=False, ai_names=names)["results"]["dlog_sales"]
    check("T4 CPI does not move the coefficient", abs(nocpi["coef"] - m["coef"]) < 1e-9,
          f"with CPI {m['coef']:.10f}, without {nocpi['coef']:.10f}")

    import statsmodels.api as sm
    y = m["used"][m["outcome"]].astype(float).values
    fit = sm.OLS(y, m["X"].values).fit(cov_type="cluster", cov_kwds={"groups": m["used"]["naics2"].astype("category").cat.codes.values})
    check("T5 clustered standard error against statsmodels", abs(fit.bse[1] - m["se"]) < 1e-8 and abs(fit.params[1] - m["coef"]) < 1e-10,
          f"ours {m['coef']:.6f} ({m['se']:.8f}); statsmodels {fit.params[1]:.6f} ({fit.bse[1]:.8f})")

    for name, fault in [("P1 keep NAICS 51 and 54", "keep_5154"), ("P2 keep internships", "keep_intern"),
                        ("P3 join Compustat to the postings of the year before", "lag_merge"),
                        ("P4 sum the two years of the share", "sum_years")]:
        try:
            r = chain.run_chain(fake, S, paper_text=paper, faults={fault}, ai_names=names)["results"]["dlog_sales"]
            zz = (r["coef"] - PLANTED) / r["se"]
            caught = not (abs(zz) < 3 and r["n"] == len(expected))
            detail = f"estimate {r['coef']:.4f} (se {r['se']:.4f}), N {r['n']} against {len(expected)}; z = {zz:.1f}"
        except (Exception, SystemExit) as e:  # a stop of the chain also stops the error
            caught, detail = True, f"the chain stopped: {e}"
        check(name + " (planted error must be caught)", caught, detail)

    with open(os.path.join(out, "checks.txt"), "w") as f:
        f.write("# Checks of study 1537, on made-up files (they never count for a level). T = test, P = planted error.\n")
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
