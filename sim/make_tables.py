"""Build Markdown tables for the dissertation directly from the results CSVs,
so that no number is copied by hand."""
import sys, json, pandas as pd, numpy as np
R, OUT = sys.argv[1], sys.argv[2]
import os; os.makedirs(OUT, exist_ok=True)

def md(df, cols, heads):
    lines = ["| " + " | ".join(heads) + " |", "|" + "|".join(["---"] * len(heads)) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines) + "\n"

def f1(x): return "—" if pd.isna(x) else f"{x:.1f}"
def f2(x): return "—" if pd.isna(x) else f"{x:.2f}"
def f3(x): return "—" if pd.isna(x) else f"{x:.3f}"
def pfmt(p): return "< 0.001" if p < 0.001 else f"{p:.3f}"

d = pd.read_csv(f"{R}/table_detection.csv")
d["delay"] = d.apply(lambda r: "—" if pd.isna(r["median"]) else f"{r['median']:.1f} ({r['q1']:.1f}–{r['q3']:.1f})", axis=1)
d["ci"] = d.apply(lambda r: f"{r.ci_lo*100:.0f}–{r.ci_hi*100:.0f}%", axis=1)
d["cvs"] = d.cv.map(f1)
for b in ["B4", "B5", "B6", "B7"]:
    x = d[d.block == b].copy()
    open(f"{OUT}/det_{b}.md", "w").write(md(x, ["T", "k", "tech", "detected", "ci", "delay", "cvs"],
        ["T (s)", "k", "Technique", "Detected", "95% CI (Wilson)", "Median delay, s (IQR)", "CV (%)"]))

v = pd.read_csv(f"{R}/table_validation_pooled.csv")
v["T"] = v["T"].astype(int); v["exp"] = v.expected.map(f1); v["sim"] = v["mean"].map(f2)
v["ci"] = v.ci95.map(lambda x: f"± {x:.2f}")
v["inside"] = np.where((v.expected >= v["mean"] - v.ci95) & (v.expected <= v["mean"] + v.ci95), "Yes", "No")
open(f"{OUT}/validation.md", "w").write(md(v, ["T", "k", "exp", "sim", "ci", "inside"],
    ["T (s)", "k", "Model E[D] (s)", "Simulated mean (s)", "95% CI", "Model inside CI?"]))

s = pd.read_csv(f"{R}/table_stats_detection.csv")
s["fam"] = s.family.str.replace(r" \(.*\)", "", regex=True)
s["test"] = s.family.str.extract(r"\((.*)\)")
s["st"] = s.stat.map(f2); s["pp"] = s.p.map(pfmt); s["ph"] = s.p_holm.map(pfmt)
open(f"{OUT}/stats_det.md", "w").write(md(s, ["test", "block", "T", "k", "n", "st", "pp", "ph"],
    ["Test", "Block", "T (s)", "k", "n", "Statistic", "p", "p (Holm)"]))

mw = pd.read_csv(f"{R}/table_mw_interval.csv")
mw["m10"] = mw.median10.map(f1); mw["m30"] = mw.median30.map(f1); mw["U"] = mw.U.map(f1)
mw["pp"] = mw.p.map(pfmt); mw["ph"] = mw.p_holm.map(pfmt)
open(f"{OUT}/mw.md", "w").write(md(mw, ["tech", "k", "m10", "m30", "U", "pp", "ph"],
    ["Technique", "k", "Median, T = 10 s", "Median, T = 30 s", "U", "p", "p (Holm)"]))

fa = pd.read_csv(f"{R}/table_false_alarms.csv")
ex = pd.read_csv(f"{R}/table_false_alarms_expected.csv")
rows = []
for c in ["Baseline", "Loss 1%", "Loss 5%", "Loss 10%", "Congestion"]:
    for T in [10, 30]:
        r = {"cond": c, "T": T}
        for k in [1, 3]:
            for t in ["ICMP", "SNMP", "TCP"]:
                q = fa[(fa.cond == c) & (fa["T"] == T) & (fa.k == k) & (fa.tech == t)].iloc[0]
                r[f"{t}{k}"] = f"{q.per1000:.1f}"
            e = ex[(ex.cond == c) & (ex.k == k)]
            r[f"E{k}"] = f"{e.expected_per1000.values[0]:.1f}" if len(e) else "0.0"
        rows.append(r)
x = pd.DataFrame(rows)
open(f"{OUT}/false_alarms.md", "w").write(md(x, ["cond", "T", "ICMP1", "SNMP1", "TCP1", "E1", "ICMP3", "SNMP3", "TCP3", "E3"],
    ["Condition", "T (s)", "ICMP k=1", "SNMP k=1", "TCP k=1", "Model k=1", "ICMP k=3", "SNMP k=3", "TCP k=3", "Model k=3"]))

sf = pd.read_csv(f"{R}/table_stats_false_alarms.csv")
sf["test"] = sf.family.str.extract(r"\((.*)\)"); sf["what"] = sf.family.str.replace(r" \(.*\)", "", regex=True)
sf["st"] = sf.stat.map(f2); sf["pp"] = sf.p.map(pfmt); sf["ph"] = sf.p_holm.map(pfmt)
open(f"{OUT}/stats_fa.md", "w").write(md(sf, ["what", "test", "group", "n", "st", "pp", "ph"],
    ["Comparison", "Test", "Group", "n", "Statistic", "p", "p (Holm)"]))

rt = pd.read_csv(f"{R}/table_response_times.csv")
for c in ["mean_ms", "sd_ms", "min_ms", "max_ms"]: rt[c] = rt[c].map(f3 if c != "max_ms" else f3)
rt["fail_pct"] = rt.fail_pct.map(f1)
open(f"{OUT}/rtt.md", "w").write(md(rt, ["cond", "tech", "mean_ms", "sd_ms", "min_ms", "max_ms", "fail_pct"],
    ["Condition", "Technique", "Mean RTT (ms)", "Mean within-trial SD (ms)", "Min (ms)", "Max (ms)", "Failed checks (%)"]))

o = pd.read_csv(f"{R}/table_overhead.csv")
o["pk"] = o.pkts_per_check_ok.map(lambda x: f"{x:.0f}"); o["by"] = o.bytes_per_check_ok.map(lambda x: f"{x:.0f}")
o["pf"] = o.pkts_per_check_fail_host.map(lambda x: f"{x:.0f}"); o["bf"] = o.bytes_per_check_fail_host.map(lambda x: f"{x:.0f}")
o["h10"] = o.bytes_per_hour_T10.map(lambda x: f"{x:,.0f}"); o["h30"] = o.bytes_per_hour_T30.map(lambda x: f"{x:,.0f}")
open(f"{OUT}/overhead.md", "w").write(md(o, ["tech", "pk", "by", "pf", "bf", "h10", "h30"],
    ["Technique", "Packets / successful check", "Bytes / successful check", "Packets / failed check (host down)",
     "Bytes / failed check (host down)", "Bytes / hour, T = 10 s", "Bytes / hour, T = 30 s"]))

se = pd.read_csv(f"{R}/table_sensitivity.csv")
rows = []
for (fac, val), g in se.groupby(["factor", "value"], sort=False):
    r = {"fac": fac, "val": f"{val:g} s"}
    for b, t, key in [("B4", "ICMP", "h_icmp"), ("B4", "SNMP", "h_snmp"), ("B4", "TCP", "h_tcp"),
                      ("B5", "SNMP", "s_snmp"), ("B5", "TCP", "s_tcp")]:
        r[key] = f"{g[(g.block == b) & (g.tech == t)].mean_delay.values[0]:.1f}"
    fl = g[g.block == "B2 (5% loss)"]
    r["fa"] = " / ".join(f"{fl[fl.tech == t].fa_per1000.values[0]:.1f}" for t in ["ICMP", "SNMP", "TCP"])
    rows.append(r)
open(f"{OUT}/sensitivity.md", "w").write(md(pd.DataFrame(rows), ["fac", "val", "h_icmp", "h_snmp", "h_tcp", "s_snmp", "s_tcp", "fa"],
    ["Factor varied", "Value", "Host fail ICMP (s)", "Host fail SNMP (s)", "Host fail TCP (s)",
     "Service fail SNMP (s)", "Service fail TCP (s)", "False alarms /1,000 at 5% loss (ICMP / SNMP / TCP)"]))

P = json.load(open(f"{R}/params.json"))
open(f"{OUT}/params.json.txt", "w").write(json.dumps(P, indent=2))
print("tables written")

vt = pd.read_csv(f"{R}/table_verification.csv")
open(f"{OUT}/verification.md", "w").write(md(vt, ["check", "result", "detail"], ["Check", "Result", "Detail"]))
fp = pd.read_csv(f"{R}/table_failprob.csv")
fp["e"] = fp.expected_pct.map(lambda x: f"{x:.2f}"); fp["s"] = fp.simulated_pct.map(lambda x: f"{x:.2f}")
open(f"{OUT}/failprob.md", "w").write(md(fp, ["condition", "e", "s"], ["Condition", "Model (%)", "Simulated (%)"]))
print("verification tables written")
