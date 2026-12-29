"""Made-up input files shaped like the authors' records (Burning Glass postings and skills, a linking table,
Compustat annual fundamentals, commuting-zone and industry characteristics). Made-up data never count for a level.

The generator decides by design which firms belong in the long-differences sample, and writes their keys to
expected_firms.txt. It plants a coefficient of 0.85 of the change in log sales on the realised change in AI share
(computed here from the generator's own flags, not by the chain), and -2.0 for firms of NAICS 51 and 54.
Usage: python3 make_fake.py <out folder> [seed]
"""
import os
import sys

import numpy as np
import pandas as pd

BETA, BETA_5154, BETA_CAPX = 0.85, -2.0, 2.3

AI_SKILLS = ["Machine Learning", "Artificial Intelligence", "Deep Learning", "Natural Language Processing",
             "TensorFlow", "Computer Vision", "Image Processing", "Speech Recognition", "IBM Watson",
             "Neural Networks", "Random Forests", "Vowpal Wabbit", "Xgboost", "MACHINE LEARNING"]
SW_SPEC = ["SQL", "Python", "Java", "SAP", "Salesforce", "Tableau", "AutoCAD", "Oracle"]
SW_GEN = ["Microsoft Excel", "Microsoft Office", "Spreadsheets", "Microsoft PowerPoint"]
OTHER = ["Communication Skills", "Project Management", "Budgeting", "Customer Service", "Scheduling", "Sales",
         "Teamwork / Collaboration", "Data Analysis", "Accounting", "Mathematics", "Supervisory Skills"]
SOCS = ["11-1021", "11-2021", "11-3031", "15-1132", "15-1121", "15-1199", "13-2011", "17-2141", "41-4012",
        "43-4051", "19-1042", "29-1141", "53-3032"]
NAICS6 = ["311111", "325412", "334413", "336111", "423430", "445110", "481111", "522110", "524126", "621111",
          "221122", "211120", "336411", "452112", "531120", "721110", "511210", "518210", "541511", "541712"]


def main(out, seed=7):
    rng = np.random.default_rng(seed)
    os.makedirs(out, exist_ok=True)
    nf = 1500
    years = list(range(2008, 2020))
    firms = pd.DataFrame({"gvkey": [f"{1000 + 37 * i:06d}" for i in range(nf)]})
    firms["naics"] = rng.choice(NAICS6, nf)
    firms["naics2"] = firms["naics"].str[:2]
    # design flags: reasons a firm leaves the sample
    r = rng.random(nf)
    firms["reason"] = np.select(
        [r < 0.05, r < 0.09, r < 0.12, r < 0.14, r < 0.16],
        ["enters_2012", "exits_2016", "neg_assets_2017", "no_postings_2011", "only_intern_2018"], "ok")
    firms.loc[firms["naics2"].isin(["51", "54"]) & (firms["reason"] == "ok"), "reason"] = "naics_5154"
    firms["unlinked"] = rng.random(nf) < 0.04
    firms.loc[firms["unlinked"] & (firms["reason"] == "ok"), "reason"] = "unlinked"
    # firms first listed in fiscal 2010 (an entry by IPO in 2010): in the sample, with no record before 2010
    firms.loc[(firms["reason"] == "ok") & (rng.random(nf) < 0.06), "reason"] = "ok_first_2010"
    firms["lam"] = np.exp(rng.normal(3.3, 0.8, nf))          # postings a year
    firms["ai0"] = rng.beta(0.6, 30, nf)                      # AI rate in 2010
    firms["ai_growth"] = rng.choice([0.0, 1.0], nf, p=[0.4, 0.6]) * rng.gamma(1.2, 0.03, nf)
    cz_ids = np.arange(100, 400)

    # ---------- postings and skills ----------
    P, K = [], []
    jid = 50_000_000
    real_share = {}
    for f in firms.itertuples():
        names = [f"FIRM {f.gvkey} INC", f"Firm {f.gvkey} Holdings"][: 1 + (int(f.gvkey) % 3 == 0)]
        czs = rng.choice(cz_ids, 1 + int(rng.integers(0, 3)), replace=False)
        for y in range(2010, 2020):
            if f.reason == "no_postings_2011" and y == 2011:
                continue
            n = max(1, rng.poisson(f.lam))
            months = 7 if y == 2019 else 12
            p_ai = min(0.6, f.ai0 + f.ai_growth * (y - 2010))
            n_int = min(rng.binomial(n, 0.1), n - 1)
            if f.reason == "only_intern_2018" and y == 2018:
                n_int = n
            n_ai_real = 0
            for j in range(n):
                intern = j < n_int
                # interns: no AI at the start, many AI skills at the end (so keeping them moves the change)
                pa = (0.0 if y < 2014 else 0.7) if intern else p_ai
                is_ai = rng.random() < pa
                if not intern:
                    n_ai_real += is_ai
                jid += 1
                P.append((jid, f"{y}-{int(rng.integers(1, months + 1)):02d}-{int(rng.integers(1, 29)):02d}",
                          names[j % len(names)], rng.choice(SOCS), int(intern), int(rng.choice(czs))))
                ks = list(rng.choice(OTHER, int(rng.integers(1, 4)), replace=False))
                if rng.random() < 0.3:
                    ks.append(rng.choice(SW_SPEC))
                if rng.random() < 0.3:
                    ks.append(rng.choice(SW_GEN))
                if is_ai:
                    ks.append(rng.choice(AI_SKILLS))
                for s in ks:
                    K.append((jid, s, int(s in SW_SPEC or s in SW_GEN or s in AI_SKILLS[4:5]), int(s in SW_SPEC)))
            n_real = n - n_int
            real_share[(f.gvkey, y)] = n_ai_real / n_real if n_real else np.nan
    postings = pd.DataFrame(P, columns=["BGTJobId", "JobDate", "Employer", "SOC", "Internship", "CZ"])
    skills = pd.DataFrame(K, columns=["BGTJobId", "Skill", "IsSoftware", "IsSpecialized"])

    # ---------- link ----------
    L = []
    for f in firms.itertuples():
        if f.unlinked:
            continue
        L.append((f"FIRM {f.gvkey} INC", f.gvkey))
        if int(f.gvkey) % 3 == 0:
            L.append((f"Firm {f.gvkey} Holdings", f.gvkey))
    L.append(("SOME OTHER EMPLOYER LLC", "999999"))
    link = pd.DataFrame(L, columns=["Employer", "gvkey"])

    # ---------- Compustat ----------
    fe = {k: rng.normal(0, 0.1) for k in sorted(firms["naics2"].unique())}
    C, truth = [], []
    for f in firms.itertuples():
        sh = lambda y: real_share.get((f.gvkey, y), np.nan)
        d_ai = np.nanmean([sh(2017), sh(2018)]) - np.nanmean([sh(2010), sh(2011)])
        if not np.isfinite(d_ai):
            d_ai = 0.0
        truth.append((f.gvkey, d_ai))
        la0, le0 = rng.normal(7, 1.5), rng.normal(1.5, 1.2)
        d_la, d_le = rng.normal(0.25, 0.3), rng.normal(0.1, 0.25)
        beta = BETA_5154 if f.naics2 in ("51", "54") else BETA
        d_ls = beta * d_ai + 0.5 * d_la + 0.4 * d_le + fe[f.naics2] + rng.normal(0, 0.12)
        d_lc = BETA_CAPX * d_ai + 0.6 * d_la + rng.normal(0, 0.3)
        ls0, lc0 = la0 + rng.normal(-0.1, 0.4), la0 - 2.5 + rng.normal(0, 0.5)
        u = rng.normal(0, 0.05, 4)
        has_rd = rng.random() < 0.55
        zero_capx = rng.random() < 0.01
        for y in years:
            if f.reason == "enters_2012" and y < 2012:
                continue
            if f.reason == "ok_first_2010" and y < 2010:
                continue
            if f.reason == "exits_2016" and y > 2016:
                continue
            frac = min(1.0, max(0.0, (y - 2011) / 6.0))  # 0 in 2010-2011, 1 in 2017-2018: period means exact
            # paired shocks so that each period's mean of logs is exact
            sgn = {2010: u[0], 2011: -u[0], 2017: u[1], 2018: -u[1]}.get(y, u[2] * (y % 2 - 0.5))
            la = la0 + frac * d_la
            le = le0 + frac * d_le
            ls = ls0 + frac * d_ls + sgn
            lc = lc0 + frac * d_lc - sgn
            at = np.exp(la)
            if f.reason == "neg_assets_2017" and y == 2017:
                at = -5.0
            C.append({"gvkey": f.gvkey, "datadate": f"{y}-12-31", "fyear": y, "conm": f"FIRM {f.gvkey} INC",
                      "naics": f.naics, "at": at, "sale": np.exp(ls), "emp": np.exp(le),
                      "che": np.exp(la) * rng.uniform(0.02, 0.3), "xrd": np.exp(ls) * rng.uniform(0.01, 0.1) if has_rd else np.nan,
                      "ppent": np.exp(la) * rng.uniform(0.05, 0.6), "capx": 0.0 if zero_capx else np.exp(lc),
                      "aqc": np.exp(la) * rng.uniform(0, 0.05) if rng.random() < 0.3 else np.nan})
    cs = pd.DataFrame(C)
    cz = pd.DataFrame({"CZ": cz_ids, "lpopdens": rng.normal(5, 1, len(cz_ids)), "sh_college": rng.uniform(.15, .5, len(cz_ids)),
                       "lwage_cz": rng.normal(10.6, .2, len(cz_ids)), "sh_fin": rng.uniform(.02, .1, len(cz_ids)),
                       "sh_manuf": rng.uniform(.05, .25, len(cz_ids)), "sh_female": rng.uniform(.45, .52, len(cz_ids)),
                       "sh_color": rng.uniform(.1, .6, len(cz_ids)), "sh_compmath": rng.uniform(.01, .06, len(cz_ids))})
    iw = pd.DataFrame({"naics3": sorted({n[:3] for n in NAICS6})})
    iw["lwage_ind"] = rng.normal(10.8, 0.3, len(iw))
    cpi = pd.DataFrame({"year": years, "cpi": [215.3 * 1.018 ** (y - 2008) for y in years]})

    postings.to_csv(os.path.join(out, "postings.csv"), index=False)
    skills.to_csv(os.path.join(out, "skills.csv"), index=False)
    link.to_csv(os.path.join(out, "link.csv"), index=False)
    cs.to_csv(os.path.join(out, "compustat.csv"), index=False)
    cz.to_csv(os.path.join(out, "cz_chars.csv"), index=False)
    iw.to_csv(os.path.join(out, "ind_wage.csv"), index=False)
    cpi.to_csv(os.path.join(out, "cpi.csv"), index=False)
    ok = firms[firms["reason"].isin(["ok", "ok_first_2010"])].copy()
    t = pd.DataFrame(truth, columns=["gvkey", "d_ai_true"])
    t[t["gvkey"].isin(ok["gvkey"])].to_csv(os.path.join(out, "truth_d_ai.csv"), index=False)
    ok["gvkey"].to_csv(os.path.join(out, "expected_firms.txt"), index=False, header=False)
    firms["reason"].value_counts().to_csv(os.path.join(out, "design_counts.tsv"), sep="\t")
    print(f"made-up files in {out}: {len(postings)} postings, {len(skills)} skill rows, {len(cs)} firm-years, "
          f"{len(ok)} firms expected in the sample")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 7)
