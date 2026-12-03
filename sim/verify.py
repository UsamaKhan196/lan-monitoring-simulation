"""verify.py - verification checks for monsim.py (run: python3 verify.py <results_dir>)."""
import sys, os, math, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import monsim
R = sys.argv[1]
res = []
def check(name, cond, detail):
    res.append(dict(check=name, result="Pass" if cond else "FAIL", detail=detail))

det = pd.read_csv(f"{R}/detection.csv"); fa = pd.read_csv(f"{R}/false_alarms.csv")
rt = pd.read_csv(f"{R}/response_times.csv"); ov = pd.read_csv(f"{R}/overhead.csv")
P = monsim.PARAMS

b1 = rt[rt.block == "B1"]
check("V1 No failed checks under baseline", (b1.fail_frac == 0).all(),
      f"{int((b1.fail_frac > 0).sum())} of {len(b1)} baseline trial-technique pairs had any failed check")
check("V2 No false alarms under baseline", fa[fa.block == "B1"].alarms.sum() == 0,
      f"{int(fa[fa.block=='B1'].alarms.sum())} false alarms in {int(fa[(fa.block=='B1')&(fa.k==1)].checks.sum())} baseline checks (both thresholds)")
icmp5 = det[(det.block == "B5") & (det.tech == "ICMP")]
check("V3 ICMP never alarms on a service failure", (~icmp5.detected).all(),
      f"{int(icmp5.detected.sum())} of {len(icmp5)} ICMP service-failure cases alarmed")
h = det[det.block.isin(["B4"])]
check("V4 Every host failure is detected by every technique (no loss)", h.detected.all(),
      f"{int(h.detected.sum())} of {len(h)} detected")
# delay lower bound: k=3 delay >= 2T (two full intervals) and <= 3T + timeout
x = det[(det.block == "B4") & (det.k == 3)]
lo = (x.delay_s >= 2 * x["T"]).all(); hi = (x.delay_s <= 3 * x["T"] + P["timeout_s"] + 1e-9).all()
check("V5 Host-failure delay with k=3 lies within [2T, 3T + timeout]", lo and hi,
      f"min {x.delay_s.min():.2f} s, max {x.delay_s.max():.2f} s")
# per-check failure probability vs analytical 1-(1-p)^2 (loss) and 1-(1-q) (congestion)
rows = []
for blk, loss, cong, lab in [("B2", .01, 0, "Loss 1%"), ("B2", .05, 0, "Loss 5%"), ("B2", .10, 0, "Loss 10%"), ("B3", 0, 1, "Congestion")]:
    g = rt[(rt.block == blk) & (np.isclose(rt.loss, loss))]
    q = (1 - P["bottleneck_mbps"] / P["offered_mbps"]) if cong else 0
    exp = 1 - (1 - loss) ** 2 * (1 - q)
    sim = g.fail_frac.mean()
    se = math.sqrt(exp * (1 - exp) / ((g.n_ok + 0).sum() / (1 - sim)))
    rows.append(dict(condition=lab, expected_pct=100 * exp, simulated_pct=100 * sim))
    check(f"V6 Per-check failure probability matches model ({lab})", abs(sim - exp) < 4 * se + 0.005,
          f"model {100*exp:.2f}%, simulated {100*sim:.2f}%")
pd.DataFrame(rows).to_csv(f"{R}/table_failprob.csv", index=False)
o = ov[ov.block == "B1"].groupby("tech").apply(lambda g: g.pkts.sum() / g.checks.sum(), include_groups=False)
check("V7 Packets per successful check = 2 (ICMP), 2 (SNMP), 7 (TCP)",
      o["ICMP"] == 2 and o["SNMP"] == 2 and o["TCP"] == 7, f"ICMP {o['ICMP']:.0f}, SNMP {o['SNMP']:.0f}, TCP {o['TCP']:.0f}")
# reproducibility: same seed -> identical detection results
o1 = monsim.run_all(os.path.join(R, "repro_a"), seed=99, reps=2)
o2 = monsim.run_all(os.path.join(R, "repro_b"), seed=99, reps=2)
check("V8 Same seed reproduces identical results", o1["detection"].equals(o2["detection"]),
      "two runs with seed 99 compared row by row")
out = pd.DataFrame(res); out.to_csv(f"{R}/table_verification.csv", index=False)
print(out.to_string())
