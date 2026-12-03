"""analyse.py - statistics, tables and figures from the monsim.py results.
Run: python3 analyse.py <results_dir> <figs_dir>"""
import sys, os, json, copy
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))
import monsim

R, F = sys.argv[1], sys.argv[2]
os.makedirs(F, exist_ok=True)
COL = {"ICMP": "#257de0", "SNMP": "#f47230", "TCP": "#00b894"}
HATCH = {"ICMP": "", "SNMP": "//", "TCP": ".."}
TECHS = ["ICMP", "SNMP", "TCP"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#c2c2c2",
                     "axes.linewidth": 0.8, "axes.grid": True, "grid.color": "#e7e7e7",
                     "grid.linewidth": 0.6, "axes.axisbelow": True, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False})

det = pd.read_csv(f"{R}/detection.csv")
fa = pd.read_csv(f"{R}/false_alarms.csv")
rt = pd.read_csv(f"{R}/response_times.csv")
ov = pd.read_csv(f"{R}/overhead.csv")
P = json.load(open(f"{R}/params.json"))["params"]
out = {}

def holm(pvals):
    p = np.array(pvals, float); n = len(p); order = np.argsort(p)
    adj = np.empty(n); run = 0
    for i, idx in enumerate(order):
        run = max(run, (n - i) * p[idx]); adj[idx] = min(1.0, run)
    return adj

def wilson(x, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    ph = x / n; d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d; h = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))

def cochran_q(mat):
    mat = np.asarray(mat, int); k = mat.shape[1]
    C = mat.sum(0); Rr = mat.sum(1); N = mat.sum()
    den = k * N - (Rr ** 2).sum()
    if den == 0: return (0.0, 1.0)
    Q = (k - 1) * (k * (C ** 2).sum() - N ** 2) / den
    return (Q, stats.chi2.sf(Q, k - 1))

# ---------------- Table: detection summary ----------------
blk_label = {"B4": "Host failure", "B5": "Service failure", "B6": "Host failure + 5% loss",
             "B7": "Host failure + congestion"}
rows = []
for (b, T, k, tech), g in det.groupby(["block", "T", "k", "tech"]):
    x = g.detected.sum(); n = len(g); d = g.delay_s.dropna()
    lo, hi = wilson(x, n)
    rows.append(dict(block=b, condition=blk_label[b], T=int(T), k=k, tech=tech, detected=f"{x}/{n}",
                     detect_rate=x / n, ci_lo=lo, ci_hi=hi,
                     median=d.median() if len(d) else np.nan,
                     q1=d.quantile(.25) if len(d) else np.nan, q3=d.quantile(.75) if len(d) else np.nan,
                     dmax=d.max() if len(d) else np.nan, mean=d.mean() if len(d) else np.nan,
                     cv=(d.std() / d.mean() * 100) if len(d) > 1 else np.nan))
tab_det = pd.DataFrame(rows); tab_det.to_csv(f"{R}/table_detection.csv", index=False)

# ---------------- Validation against the analytical model ----------------
to = P["timeout_s"]; amax = P["snmp_agent_delay_max_s"]
val = []
for (b, T, k, tech), g in det[det.block.isin(["B4", "B5"])].groupby(["block", "T", "k", "tech"]):
    if b == "B5" and tech == "ICMP": continue
    if b == "B4": exp = T / 2 + (k - 1) * T + to
    elif tech == "TCP": exp = T / 2 + (k - 1) * T
    else:
        # SNMP: next check after t0 + agent delay a ~ U(0, amax); E ~ T/2 + amax/2 for amax<T
        exp = T / 2 + (k - 1) * T + amax / 2 if amax < T else np.nan
    m = g.delay_s.mean()
    val.append(dict(block=b, T=int(T), k=k, tech=tech, expected=exp, simulated=m, diff=m - exp))
tab_val = pd.DataFrame(val); tab_val.to_csv(f"{R}/table_validation.csv", index=False)
# pooled check: all host-failure delays (B4) vs model, by T,k
pool = det[det.block == "B4"].groupby(["T", "k"]).delay_s.agg(["mean", "count", "std"]).reset_index()
pool["expected"] = pool["T"] / 2 + (pool["k"] - 1) * pool["T"] + to
pool["ci95"] = 1.96 * pool["std"] / np.sqrt(pool["count"])
pool.to_csv(f"{R}/table_validation_pooled.csv", index=False)

# ---------------- Statistics: detection delay ----------------
st = []
for (b, T, k), g in det[det.block.isin(["B4", "B6", "B7"])].groupby(["block", "T", "k"]):
    w = g.pivot(index="trial", columns="tech", values="delay_s").dropna()
    s, p = stats.friedmanchisquare(*[w[t] for t in TECHS])
    st.append(dict(family="H1 host-failure delay (Friedman)", block=b, T=int(T), k=k, n=len(w), stat=s, p=p))
g5 = det[det.block == "B5"]
for (T, k), g in g5.groupby(["T", "k"]):
    w = g.pivot(index="trial", columns="tech", values="delay_s")[["SNMP", "TCP"]].dropna()
    s, p = stats.wilcoxon(w.SNMP, w.TCP)
    st.append(dict(family="H2 service-failure delay SNMP vs TCP (Wilcoxon)", block="B5", T=int(T), k=k,
                   n=len(w), stat=s, p=p))
    m = g.pivot(index="trial", columns="tech", values="detected")[TECHS].astype(int)
    Q, p = cochran_q(m.values)
    st.append(dict(family="H2 service-failure detection (Cochran Q)", block="B5", T=int(T), k=k, n=len(m),
                   stat=Q, p=p))
tab_st = pd.DataFrame(st)
tab_st["p_holm"] = np.nan
for fam, idx in tab_st.groupby("family").groups.items():
    tab_st.loc[idx, "p_holm"] = holm(tab_st.loc[idx, "p"])
tab_st.to_csv(f"{R}/table_stats_detection.csv", index=False)

# T=10 vs T=30 (unpaired) for host failure B4, per tech and k
mw = []
for (tech, k), g in det[det.block == "B4"].groupby(["tech", "k"]):
    a = g[g["T"] == 10].delay_s; c = g[g["T"] == 30].delay_s
    s, p = stats.mannwhitneyu(a, c)
    mw.append(dict(tech=tech, k=k, median10=a.median(), median30=c.median(), U=s, p=p))
tab_mw = pd.DataFrame(mw); tab_mw["p_holm"] = holm(tab_mw.p); tab_mw.to_csv(f"{R}/table_mw_interval.csv", index=False)

# ---------------- False alarms ----------------
fa["cond"] = np.where(fa.block == "B3", "Congestion", np.where(fa.block == "B1", "Baseline",
                                                               "Loss " + (fa.loss * 100).round().astype(int).astype(str) + "%"))
far = fa.groupby(["cond", "T", "k", "tech"]).agg(alarms=("alarms", "sum"), checks=("checks", "sum")).reset_index()
far["per1000"] = far.alarms / far.checks * 1000
order = ["Baseline", "Loss 1%", "Loss 5%", "Loss 10%", "Congestion"]
far["cond"] = pd.Categorical(far.cond, order); far = far.sort_values(["cond", "T", "k", "tech"])
far.to_csv(f"{R}/table_false_alarms.csv", index=False)
# expected per-check failure probability and k-run alarm rate (analytical)
def p_fail(loss, cong):
    q = 1 - P["bottleneck_mbps"] / P["offered_mbps"] if cong else 0
    return 1 - (1 - loss) * (1 - q) * (1 - loss)
exp_rows = []
for c, loss, cong in [("Loss 1%", .01, 0), ("Loss 5%", .05, 0), ("Loss 10%", .10, 0), ("Congestion", 0, 1)]:
    pf = p_fail(loss, cong)
    for k in [1, 3]:
        # alarm-episode rate per check ~ (1-pf) * pf^k  (start of a run of >= k failures)
        exp_rows.append(dict(cond=c, k=k, p_fail=pf, expected_per1000=1000 * (1 - pf) * pf ** k))
pd.DataFrame(exp_rows).to_csv(f"{R}/table_false_alarms_expected.csv", index=False)

# stats: k=1 vs k=3 (paired by trial) pooled over impaired no-fault trials, per tech
fst = []
imp = fa[fa.block.isin(["B2", "B3"])]
for tech, g in imp.groupby("tech"):
    w = g.pivot_table(index="trial", columns="k", values="alarms")
    s, p = stats.wilcoxon(w[1], w[3])
    fst.append(dict(family="H3 k=1 vs k=3 false alarms (Wilcoxon)", group=tech, n=len(w), stat=s, p=p,
                    mean_k1=w[1].mean(), mean_k3=w[3].mean()))
for (c, T), g in fa[(fa.block.isin(["B2", "B3"])) & (fa.k == 1)].groupby(["cond", "T"]):
    w = g.pivot_table(index="trial", columns="tech", values="alarms")
    try:
        s, p = stats.friedmanchisquare(*[w[t] for t in TECHS])
    except ValueError:
        s, p = np.nan, 1.0
    fst.append(dict(family="False alarms across techniques, k=1 (Friedman)", group=f"{c}, T={int(T)} s",
                    n=len(w), stat=s, p=p))
# loss level effect (k=1, pooled techniques): Kruskal-Wallis across 0/1/5/10%
kw = fa[(fa.block.isin(["B1", "B2"])) & (fa.k == 1)].copy(); kw["rate"] = kw.alarms / kw.checks * 1000
s, p = stats.kruskal(*[g.rate for _, g in kw.groupby("loss")])
fst.append(dict(family="H3 effect of loss level, k=1 (Kruskal-Wallis)", group="all techniques",
                n=len(kw), stat=s, p=p))
tab_fst = pd.DataFrame(fst); tab_fst["p_holm"] = np.nan
for fam, idx in tab_fst.groupby("family").groups.items():
    tab_fst.loc[idx, "p_holm"] = holm(tab_fst.loc[idx, "p"])
tab_fst.to_csv(f"{R}/table_stats_false_alarms.csv", index=False)

# ---------------- Response times ----------------
rt["cond"] = np.where(rt.block == "B3", "Congestion", np.where(rt.block == "B1", "Baseline",
                                                               "Loss " + (rt.loss * 100).round().astype(int).astype(str) + "%"))
rtt = rt.groupby(["cond", "tech"]).agg(mean_ms=("rtt_mean_ms", "mean"), sd_ms=("rtt_sd_ms", "mean"),
                                       min_ms=("rtt_min_ms", "min"), max_ms=("rtt_max_ms", "max"),
                                       fail_pct=("fail_frac", lambda x: 100 * x.mean())).reset_index()
rtt["cond"] = pd.Categorical(rtt.cond, order); rtt = rtt.sort_values(["cond", "tech"])
rtt.to_csv(f"{R}/table_response_times.csv", index=False)

# ---------------- Overhead ----------------
o = ov[ov.block == "B1"].groupby(["tech"]).agg(pkts=("pkts", "sum"), bytes=("bytes", "sum"), checks=("checks", "sum"))
o["pkts_per_check_ok"] = o.pkts / o.checks; o["bytes_per_check_ok"] = o.bytes / o.checks
fl = ov[(ov.block.isin(["B4"])) & (~ov.ok)].groupby("tech").agg(pkts=("pkts", "sum"), bytes=("bytes", "sum"), checks=("checks", "sum"))
o["pkts_per_check_fail_host"] = fl.pkts / fl.checks; o["bytes_per_check_fail_host"] = fl.bytes / fl.checks
fs = ov[(ov.block.isin(["B5"])) & (~ov.ok)].groupby("tech").agg(pkts=("pkts", "sum"), bytes=("bytes", "sum"), checks=("checks", "sum"))
o["pkts_per_check_fail_service"] = fs.pkts / fs.checks
o["bytes_per_hour_T10"] = o.bytes_per_check_ok * 360; o["bytes_per_hour_T30"] = o.bytes_per_check_ok * 120
o = o.reset_index(); o.to_csv(f"{R}/table_overhead.csv", index=False)

# ---------------- Consistency (CV of delay) ----------------
cv = tab_det[["block", "T", "k", "tech", "cv"]]; cv.to_csv(f"{R}/table_cv.csv", index=False)

# ---------------- Discrimination ----------------
disc = []
for (b, T, k), g in det.groupby(["block", "T", "k"]):
    truth = "host" if b in ("B4", "B6", "B7") else "service"
    w = g.pivot(index="trial", columns="tech", values="detected")
    cls = np.where(w.ICMP, "host", np.where(w.TCP | w.SNMP, "service", "none"))
    disc.append(dict(block=b, T=int(T), k=k, correct=(cls == truth).sum(), n=len(w)))
pd.DataFrame(disc).to_csv(f"{R}/table_discrimination.csv", index=False)

# ---------------- Sensitivity analysis ----------------
sens = []
host_only = [b for b in monsim.BLOCKS if b[0] in ("B4", "B5")]
loss_only = [("B2", "Packet loss", "nofault", [0.05], False)]
for name, key, vals in [("Timeout", "timeout_s", [0.5, 1.0, 2.0]),
                        ("SNMP agent update delay (max)", "snmp_agent_delay_max_s", [0.0, 5.0, 15.0])]:
    for v in vals:
        PP = copy.deepcopy(monsim.PARAMS); PP[key] = v
        o2 = monsim.run_all(os.path.join(R, "sensitivity"), seed=777, P=PP, reps=30,
                            blocks=host_only + loss_only, tag=f"_{key}_{v}")
        d = o2["detection"]; f2 = o2["false_alarms"]
        for (b, tech), g in d[(d["T"] == 10) & (d.k == 1)].groupby(["block", "tech"]):
            if b == "B5" and tech == "ICMP": continue
            sens.append(dict(factor=name, value=v, block=b, tech=tech, mean_delay=g.delay_s.mean()))
        for tech, g in f2[(f2["T"] == 10) & (f2.k == 1)].groupby("tech"):
            sens.append(dict(factor=name, value=v, block="B2 (5% loss)", tech=tech,
                             fa_per1000=g.alarms.sum() / g.checks.sum() * 1000))
pd.DataFrame(sens).to_csv(f"{R}/table_sensitivity.csv", index=False)

# ======================= FIGURES =======================
def boxfig(blocks, titles, fname, techs=TECHS):
    fig, axes = plt.subplots(1, len(blocks), figsize=(3.3 * len(blocks), 3.4), sharey=False)
    axes = np.atleast_1d(axes)
    for ax, b, ttl in zip(axes, blocks, titles):
        pos, data, cols, labs = [], [], [], []
        x = 0
        for T in [10, 30]:
            for k in [1, 3]:
                for tech in techs:
                    d = det[(det.block == b) & (det["T"] == T) & (det.k == k) & (det.tech == tech)].delay_s.dropna()
                    if len(d) == 0:
                        x += 1; continue
                    data.append(d.values); pos.append(x); cols.append(COL[tech]); x += 1
                labs.append((x - len(techs) / 2 - 0.5, f"T={T}s\nk={k}"))
                x += 0.8
        bp = ax.boxplot(data, positions=pos, widths=0.7, patch_artist=True, showfliers=True,
                        medianprops=dict(color="#0b0b0b", linewidth=1.2),
                        whiskerprops=dict(color="#666"), capprops=dict(color="#666"),
                        flierprops=dict(marker="o", markersize=3, markerfacecolor="#999", markeredgecolor="none"))
        for patch, c, p_ in zip(bp["boxes"], cols, pos):
            patch.set_facecolor(c); patch.set_edgecolor("white"); patch.set_linewidth(1)
        ax.set_xticks([l[0] for l in labs]); ax.set_xticklabels([l[1] for l in labs])
        ax.set_title(ttl, fontsize=10, loc="left"); ax.set_ylabel("Detection delay (s)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=COL[t]) for t in techs]
    fig.legend(handles, techs, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(f"{F}/{fname}", dpi=200); plt.close(fig)

boxfig(["B4", "B5"], ["(a) Host failure", "(b) Service failure"], "fig_delay_host_service.png")
boxfig(["B6", "B7"], ["(a) Host failure during 5% loss", "(b) Host failure during congestion"], "fig_delay_impaired.png")

# false alarms vs condition, T=10
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=False)
conds = order[1:]
for ax, k in zip(axes, [1, 3]):
    w = 0.26; xs = np.arange(len(conds))
    for i, tech in enumerate(TECHS):
        vals = [far[(far.cond == c) & (far["T"] == 10) & (far.k == k) & (far.tech == tech)].per1000.values[0] for c in conds]
        ax.bar(xs + (i - 1) * (w + 0.02), vals, width=w, color=COL[tech], hatch=HATCH[tech], edgecolor="white",
               linewidth=0.8, label=tech)
    ax.set_xticks(xs); ax.set_xticklabels(conds, fontsize=8)
    ax.set_ylabel("False alarms per 1,000 checks"); ax.set_title(f"k = {k}", loc="left", fontsize=10)
axes[0].legend(loc="upper left")
fig.tight_layout(); fig.savefig(f"{F}/fig_false_alarms.png", dpi=200); plt.close(fig)

# overhead
fig, ax = plt.subplots(figsize=(5.6, 3.0))
cats = [("bytes_per_check_ok", "Successful check"), ("bytes_per_check_fail_host", "Failed (host down)")]
xs = np.arange(len(cats)); w = 0.26
for i, tech in enumerate(TECHS):
    row = o[o.tech == tech].iloc[0]
    vals = [row[c] for c, _ in cats]
    bars = ax.bar(xs + (i - 1) * (w + 0.02), vals, width=w, color=COL[tech], hatch=HATCH[tech], edgecolor="white", label=tech)
    for b_, v in zip(bars, vals):
        ax.text(b_.get_x() + b_.get_width() / 2, v + 6, f"{v:.0f}", ha="center", fontsize=7.5, color="#333")
ax.set_xticks(xs); ax.set_xticklabels([l for _, l in cats]); ax.set_ylabel("Bytes on the wire per check")
ax.legend(loc="upper right"); fig.tight_layout(); fig.savefig(f"{F}/fig_overhead.png", dpi=200); plt.close(fig)

# validation: simulated vs expected (B4 pooled)
fig, ax = plt.subplots(figsize=(4.2, 3.4))
for _, r_ in pool.iterrows():
    ax.errorbar(r_["expected"], r_["mean"], yerr=r_["ci95"], fmt="o", color="#257de0", markersize=6, capsize=3)
    ax.annotate(f"T={int(r_['T'])}s, k={int(r_['k'])}", (r_["expected"], r_["mean"]), textcoords="offset points",
                xytext=(6, -10), fontsize=7.5, color="#333")
lim = [0, 85]; ax.plot(lim, lim, color="#999", linewidth=1, linestyle="--")
ax.set_xlim(lim); ax.set_ylim(lim); ax.set_xlabel("Expected delay from model (s)"); ax.set_ylabel("Simulated mean delay (s)")
ax.set_title("Host failure: simulation vs analytical model", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(f"{F}/fig_validation.png", dpi=200); plt.close(fig)

print("done")
