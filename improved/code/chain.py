"""Chain of the main number of Alekseeva, Gine, Samila and Taska (2020), Table 6, Panel A, column (2).

Our code, written from the paper; never run on the authors' data. Every open choice is a switch in settings.json.
Steps: Table A1 skill list (read from the paper's text) -> AI flag of each posting -> firm-year shares (eq. 1, p.8)
-> link to Compustat -> sample rules (p.9) -> period averages and changes (eq. 3, p.13) -> OLS with 2-digit NAICS
fixed effects, standard errors clustered by 2-digit NAICS (Table 6 note).
`faults` is used only by the tests, to plant errors that the checks must catch.
"""
import os
import re
import sys
import unicodedata

import numpy as np
import pandas as pd
from scipy import stats


def fold(s):
    return unicodedata.normalize("NFKC", str(s)).strip().lower()


# ---------- Table A1 ----------
def read_table_a1(text_path, vowpal_wabbit_as_one=True):
    """Read the numbered skill list of Table A1 from the paper's text file. Returns {number: name}."""
    lines = open(text_path, encoding="utf-8").read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("Table A1. List of skills"))
    end = next(i for i, l in enumerate(lines) if i > start and l.startswith("Table A2."))
    skip = re.compile(r"^(N|Skill|Continued on next page|Table A1 .*Continued from previous page|=== PAGE \d+ ===)$")
    entries, cur = {}, None
    for raw in lines[start + 1:end]:
        l = unicodedata.normalize("NFKC", raw).strip()
        if not l or skip.match(l):
            continue
        # an entry number: an integer not seen before (the table is printed in two interleaved columns);
        # a page number repeats a number already seen
        if l.isdigit() and int(l) not in entries:
            cur = int(l)
            entries[cur] = []
            continue
        if l.isdigit():  # a page number
            continue
        if cur is None:
            continue
        if entries[cur] and entries[cur][-1] == l:  # a line doubled by the text extraction
            continue
        entries[cur].append(l)
    names = {k: " ".join(v) for k, v in entries.items()}
    if vowpal_wabbit_as_one and names.get(68) == "Vowpal" and names.get(69) == "Wabbit":
        names[68] = "Vowpal Wabbit"
        names[69] = "Vowpal Wabbit"
    return names


# ---------- postings to firm-year ----------
def firm_year_postings(postings, skills, ai_names, S, faults):
    p = postings.copy()
    p["year"] = pd.to_datetime(p["JobDate"]).dt.year
    y0, y1 = S["posting_years"]
    p = p[(p["year"] >= y0) & (p["year"] <= y1)]
    if S["exclude_internships"] and "keep_intern" not in faults:
        p = p[p["Internship"].fillna(0).astype(int) == 0]
    ai_set = {fold(n) for n in ai_names}
    sk = skills.copy()
    sk["is_ai"] = sk["Skill"].map(fold).isin(ai_set)
    if S["software_rule"] == "software_and_specialized":
        sk["is_sw"] = (sk["IsSoftware"].fillna(0).astype(int) == 1) & (sk["IsSpecialized"].fillna(0).astype(int) == 1)
    else:
        sk["is_sw"] = sk["IsSoftware"].fillna(0).astype(int) == 1
    flags = sk.groupby("BGTJobId")[["is_ai", "is_sw"]].any()
    p = p.merge(flags, left_on="BGTJobId", right_index=True, how="left")
    p[["is_ai", "is_sw"]] = p[["is_ai", "is_sw"]].fillna(False).astype(bool)
    return p


def link_firms(p, link):
    lk = link.drop_duplicates()
    if lk["Employer"].duplicated().any():
        raise SystemExit("link.csv: an employer name points to more than one gvkey")
    return p.merge(lk, on="Employer", how="inner")


def gvkey_year_counts(p):
    g = p.groupby(["gvkey", "year"]).agg(n_post=("BGTJobId", "size"), n_ai=("is_ai", "sum"), n_sw=("is_sw", "sum"))
    return g.reset_index()


# ---------- Compustat ----------
RATIOS = {"cash_at": ("che", "at"), "rd_sale": ("xrd0", "sale"), "ppe_at": ("ppent", "at"),
          "capx_at": ("capx", "at"), "inv_at": ("inv", "at")}


def prepare_compustat(cs, S, cpi, faults, counts):
    c = cs.copy()
    c["gvkey"] = c["gvkey"].astype(str).str.zfill(6)
    c["datadate"] = pd.to_datetime(c["datadate"])
    c["year"] = c["fyear"] if S["year_match"] == "fyear" else c["datadate"].dt.year
    c = c.sort_values(["gvkey", "year", "datadate"]).drop_duplicates(["gvkey", "year"], keep="last")
    counts["compustat_firm_years"] = len(c)
    c = c[c["at"].notna() & (c["at"] >= 0) & c["sale"].notna() & (c["sale"] >= 0)]
    counts["after_assets_sales_rule"] = len(c)
    c["naics"] = c["naics"].astype("string").str.replace(r"\.0$", "", regex=True)
    c["naics2"] = c["naics"].str[:2]
    c["naics3"] = c["naics"].str[:3]
    if S["naics2_merge_manuf"]:
        c.loc[c["naics2"].isin(["31", "32", "33"]), "naics2"] = "31-33"
    if "keep_5154" not in faults:
        c = c[~c["naics2"].isin(S["exclude_naics2"])]
    counts["after_naics_51_54_rule"] = len(c)
    money = ["at", "sale", "che", "xrd", "ppent", "capx", "aqc"]
    if cpi is not None:
        c = c.merge(cpi[["year", "cpi"]], on="year", how="left")
        if c["cpi"].isna().any():
            raise SystemExit("cpi.csv lacks a year used by the sample")
        for m in money:
            c[m] = c[m] / c["cpi"]
    c["rd_missing"] = c["xrd"].isna().astype(int)
    c["xrd0"] = c["xrd"].fillna(0.0)
    c["inv"] = c["xrd0"] + c["capx"].fillna(0.0) + c["aqc"].fillna(0.0)
    for r, (a, b) in RATIOS.items():
        c[r] = np.where(c[b] > 0, c[a] / c[b], np.nan)
    for v, src in {"log_sale": "sale", "log_emp": "emp", "log_at": "at", "log_capx": "capx", "log_inv": "inv",
                   "log_xrd": "xrd0"}.items():
        x = c[src].astype(float)
        if src.rstrip("0") in S["log1p_vars"] or src in S["log1p_vars"]:
            c[v] = np.log1p(x.where(x >= 0))
        else:
            c[v] = np.log(x.where(x > 0))
    if "lag_merge" in faults:  # planted error: Compustat joined to the postings of the year before
        c["year"] = c["year"] + 1
    return c


def winsorize(s, lo, hi):
    a, b = np.nanpercentile(s.astype(float), [lo, hi])
    return s.clip(a, b)


# ---------- long differences ----------
def long_differences(cs, fy, S, faults, counts):
    yrs = S["start_years"] + S["end_years"]
    m = cs.merge(fy, on=["gvkey", "year"], how="inner")
    m = m[m["year"].isin(yrs)]
    have = m.groupby("gvkey")["year"].nunique()
    keep = have[have == len(yrs)].index
    m = m[m["gvkey"].isin(keep)].copy()
    counts["firms_all_four_years"] = len(keep)
    if S["winsor_stage"] == "levels":
        lo, hi = S["winsor_pct"]
        for r in S["winsor_vars"]:
            m[r] = winsorize(m[r], lo, hi)
    scale = 100.0 if S["ai_share_unit"] == "percent" else 1.0
    m["ai_share"] = scale * m["n_ai"] / m["n_post"]
    m["sw_share"] = scale * m["n_sw"] / m["n_post"]
    m["log_vac"] = np.log(m["n_post"])
    m["period"] = np.where(m["year"].isin(S["start_years"]), "a", "b")

    levels = ["ai_share", "sw_share", "log_sale", "log_emp", "log_at", "log_capx", "log_inv", "log_vac",
              "cash_at", "rd_sale", "ppe_at", "capx_at", "inv_at"]
    per = m.groupby(["gvkey", "period"])[levels].mean().unstack("period")
    if "sum_years" in faults:  # planted error: the two years of the share summed, not averaged
        per["ai_share"] = m.groupby(["gvkey", "period"])["ai_share"].sum().unstack("period")
    if S["share_average"] == "pooled_counts":
        cnt = m.groupby(["gvkey", "period"])[["n_ai", "n_sw", "n_post"]].sum().unstack("period")
        for pr in "ab":
            per[("ai_share", pr)] = scale * cnt[("n_ai", pr)] / cnt[("n_post", pr)]
            per[("sw_share", pr)] = scale * cnt[("n_sw", pr)] / cnt[("n_post", pr)]
    if S["log_average"] == "log_of_mean":
        lev = {"log_sale": "sale", "log_emp": "emp", "log_at": "at", "log_capx": "capx", "log_inv": "inv",
               "log_vac": "n_post"}
        mm = m.groupby(["gvkey", "period"])[list(lev.values())].mean().unstack("period")
        for lv, src in lev.items():
            for pr in "ab":
                x = mm[(src, pr)]
                per[(lv, pr)] = np.log(x.where(x > 0))
    d = pd.DataFrame(index=per.index)
    for v in levels:
        d["d_" + v] = per[(v, "b")] - per[(v, "a")]
    for v in ["log_at", "rd_sale", "cash_at", "ppe_at"]:
        d["i_" + v] = per[(v, "a")]
    if S["winsor_stage"] == "changes":
        lo, hi = S["winsor_pct"]
        for r in S["winsor_vars"]:
            d["d_" + r] = winsorize(d["d_" + r], lo, hi)
    if S["rd_missing_rule"] == "any_year":
        d["rd_missing"] = m.groupby("gvkey")["rd_missing"].max()
    else:
        d["rd_missing"] = m[m["period"] == "a"].groupby("gvkey")["rd_missing"].max()
    last = m.sort_values("year").groupby("gvkey").last()
    d["naics2"] = last["naics2"]
    d["naics3"] = last["naics3"]
    d["emp_initial"] = m[m["period"] == "a"].groupby("gvkey")["emp"].mean()
    return d.reset_index()


def cz_controls(p_linked, cz_chars, S):
    q = p_linked[p_linked["year"].isin(S["cz_weight_years"])]
    w = q.groupby(["gvkey", "CZ"]).size().rename("n").reset_index()
    w = w.merge(cz_chars, on="CZ", how="inner")
    w["w"] = w["n"] / w.groupby("gvkey")["n"].transform("sum")
    out = {}
    for v in S["cz_vars"]:
        out[v] = (w["w"] * w[v]).groupby(w["gvkey"]).sum()
    return pd.DataFrame(out).reset_index()


# ---------- regression ----------
CONTROLS_D = ["d_sw_share", "d_log_emp", "d_log_at", "d_cash_at", "d_rd_sale", "d_ppe_at", "d_log_vac"]
CONTROLS_I = ["i_log_at", "i_rd_sale", "i_cash_at", "i_ppe_at", "rd_missing"]


def ols_cluster(y, X, groups, w=None):
    """OLS (or WLS) with Stata's CR1 cluster-robust variance. X includes the constant and dummies."""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    if w is not None:
        sw = np.sqrt(np.asarray(w, float))
        y, X = y * sw, X * sw[:, None]
    n, k = X.shape
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    k_eff = np.linalg.matrix_rank(X)
    g = pd.Series(groups).astype(str).values
    G = len(set(g))
    meat = np.zeros((k, k))
    for gg in set(g):
        idx = g == gg
        s = X[idx].T @ e[idx]
        meat += np.outer(s, s)
    c = G / (G - 1) * (n - 1) / (n - k_eff)
    V = c * XtX_inv @ meat @ XtX_inv
    yc = y - (np.average(y) if w is None else y.mean())
    r2 = 1 - (e @ e) / (yc @ yc) if w is None else np.nan
    return b, np.sqrt(np.diag(V)), G, k_eff, r2


def regress(d, outcome_var, drop, S, extra_controls):
    cols = ["d_ai_share"] + [c for c in CONTROLS_D if c not in drop] + CONTROLS_I + extra_controls
    y = "d_" + outcome_var
    use = d.dropna(subset=[y] + cols + ["naics2"]).copy()
    if S["weights"] == "emp_initial":
        use = use[use["emp_initial"] > 0]
    fe = pd.get_dummies(use["naics2"], prefix="fe", drop_first=True, dtype=float)
    X = pd.concat([pd.Series(1.0, index=use.index, name="const"), use[cols].astype(float), fe], axis=1)
    w = use["emp_initial"].values if S["weights"] == "emp_initial" else None
    b, se, G, k, r2 = ols_cluster(use[y].values, X.values, use["naics2"].values, w)
    t = b[1] / se[1]
    p = 2 * stats.t.sf(abs(t), G - 1)
    stars = "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""
    return {"outcome": y, "coef": b[1], "se": se[1], "t": t, "p": p, "stars": stars, "n": len(use),
            "clusters": G, "k": k, "r2": r2, "controls": cols, "used": use, "X": X}


# ---------- whole chain ----------
def need(folder, name, optional=False):
    f = os.path.join(folder, name)
    if not os.path.exists(f):
        if optional:
            return None
        raise SystemExit(f"missing input: {name} (expected in {folder})")
    return f


def run_chain(inputs, S, paper_text=None, faults=frozenset(), with_cpi=True, ai_names=None):
    """ai_names: only for the tests on made-up files, which must run without the paper's text."""
    counts = {}
    if ai_names is None:
        paper_text = paper_text or need(inputs, S["paper_text"])
        a1 = read_table_a1(paper_text, S["vowpal_wabbit_as_one"])
        ai_names = sorted(set(a1.values()))
    else:
        a1 = {i + 1: n for i, n in enumerate(sorted(set(ai_names)))}
    postings = pd.read_csv(need(inputs, "postings.csv"), dtype={"Employer": str, "SOC": str})
    skills = pd.read_csv(need(inputs, "skills.csv"))
    link = pd.read_csv(need(inputs, "link.csv"), dtype={"gvkey": str})
    link["gvkey"] = link["gvkey"].str.zfill(6)
    cs = pd.read_csv(need(inputs, "compustat.csv"), dtype={"gvkey": str, "naics": str})
    cz = pd.read_csv(need(inputs, "cz_chars.csv"))
    iw = pd.read_csv(need(inputs, "ind_wage.csv"), dtype={"naics3": str})
    cpi_f = need(inputs, "cpi.csv", optional=True)
    cpi = pd.read_csv(cpi_f) if (cpi_f and with_cpi) else None
    counts["postings_rows"] = len(postings)
    p = firm_year_postings(postings, skills, ai_names, S, faults)
    counts["postings_kept"] = len(p)
    pl = link_firms(p, link)
    counts["postings_linked"] = len(pl)
    fy = gvkey_year_counts(pl)
    c = prepare_compustat(cs, S, cpi, faults, counts)
    d = long_differences(c, fy, S, faults, counts)
    d = d.merge(cz_controls(pl, cz, S), on="gvkey", how="left")
    d = d.merge(iw, on="naics3", how="left")
    extra = list(S["cz_vars"]) + ["lwage_ind"]
    res = {}
    for name, spec in S["outcomes"].items():
        res[name] = regress(d, spec["var"], spec["drop"], S, extra)
    return {"a1": a1, "counts": counts, "firms": d, "results": res}
