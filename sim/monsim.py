"""
monsim.py - Discrete-event simulation of polling-based LAN fault detection
using ICMP echo, SNMP GET and TCP connect checks.

MSc IT project, University of the West of Scotland
"A Comparative Analysis of Network Monitoring Techniques for LAN Performance
and Fault Detection" - Usama Khan (B01848329)

The model reproduces the testbed and experimental design defined in the
Weeks 3-4 deliverable (monitor -> router -> target, with packet loss,
congestion, host failure and service failure). Every assumed value is held
in PARAMS below so that it can be reported and varied.

Run:  python3 monsim.py <output_dir> [seed]
"""
import sys, os, json, math
import numpy as np
import pandas as pd

TECHS = ["ICMP", "SNMP", "TCP"]

PARAMS = {
    # --- timing -----------------------------------------------------------
    "timeout_s": 1.0,                 # check timeout, equal for all techniques
    "warmup_s": 120.0,                # warm-up before measurement / fault
    "nofault_measure_s": 1200.0,      # measurement period in no-fault trials
    "fault_hold_s": 180.0,            # fault duration
    "window_s": 180.0,                # detection window W after injection
    # --- one-way delay on the virtual LAN (monitor -> router -> target) ---
    "oneway_median_ms": 0.15,         # lognormal median, two virtual hops
    "oneway_sigma": 0.30,             # lognormal shape (jitter)
    # --- end-host processing ---------------------------------------------
    "icmp_proc_ms": 0.02,             # kernel echo reply
    "tcp_proc_ms": 0.03,              # kernel SYN-ACK / RST
    "snmp_proc_median_ms": 1.0,       # user-space snmpd, lognormal median
    "snmp_proc_sigma": 0.5,
    "snmp_agent_delay_max_s": 5.0,    # prErrorFlag reflects a stopped
                                      # process after U(0, max) seconds
    # --- congestion (tbf 100 Mbit/s, iperf3 UDP 110 Mbit/s) --------------
    "bottleneck_mbps": 100.0,
    "offered_mbps": 110.0,
    "queue_delay_mean_ms": 40.0,      # standing queue at the bottleneck
    "queue_delay_sd_ms": 5.0,
    # --- frame sizes on the wire (bytes, Ethernet II) ---------------------
    "icmp_req_B": 98, "icmp_rep_B": 98,        # 56-byte fping payload
    "snmp_req_B": 103, "snmp_rep_B": 110,      # v2c GET, two varbinds
    "tcp_syn_B": 74, "tcp_synack_B": 74, "tcp_small_B": 66, "tcp_rst_B": 60,
    # TCP: the client's first SYN retransmission occurs at the initial RTO
    # of 1 s (RFC 6298), i.e. not before the 1 s check timeout, so a lost
    # SYN or SYN-ACK makes the check fail at the timeout.
}

BLOCKS = [
    # id, label, kind, loss levels, congestion
    ("B1", "Baseline", "nofault", [0.0], False),
    ("B2", "Packet loss", "nofault", [0.01, 0.05, 0.10], False),
    ("B3", "Congestion", "nofault", [0.0], True),
    ("B4", "Host failure", "host", [0.0], False),
    ("B5", "Service failure", "service", [0.0], False),
    ("B6", "Host failure during loss", "host", [0.05], False),
    ("B7", "Host failure during congestion", "host", [0.0], True),
]
INTERVALS = [10.0, 30.0]
THRESHOLDS = [1, 3]
REPS = 10


class Net:
    """Per-packet delay and loss on the monitored path."""
    def __init__(self, rng, P, loss, congested):
        self.rng, self.P, self.loss, self.cong = rng, P, loss, congested
        self.cong_drop = max(0.0, 1.0 - P["bottleneck_mbps"] / P["offered_mbps"]) if congested else 0.0

    def oneway(self, forward):
        """Return delay in seconds, or None if the packet is lost.
        forward = monitor -> target (crosses the congested bottleneck)."""
        P, r = self.P, self.rng
        if r.random() < self.loss:          # NetEm loss, applied per direction
            return None
        d = r.lognormal(math.log(P["oneway_median_ms"]), P["oneway_sigma"]) / 1000.0
        if forward and self.cong:
            if r.random() < self.cong_drop:  # tail drop at the full queue
                return None
            d += max(0.0, r.normal(P["queue_delay_mean_ms"], P["queue_delay_sd_ms"])) / 1000.0
        return d


def run_check(tech, t, net, state, P):
    """Simulate one check starting at time t.
    state: dict with host_up(t), service_up(t), snmp_flag(t).
    Returns (ok, done_time, rtt or None, pkts, bytes, kind)."""
    to = P["timeout_s"]
    host_up = state["host_up"](t)
    r = net.rng
    if tech == "ICMP":
        f = net.oneway(True)
        if f is None or not host_up:
            return (False, t + to, None, 1, P["icmp_req_B"], "timeout")
        b = net.oneway(False)
        if b is None:
            return (False, t + to, None, 1, P["icmp_req_B"], "timeout")
        rtt = f + P["icmp_proc_ms"] / 1000 + b
        if rtt >= to:
            return (False, t + to, None, 2, P["icmp_req_B"] + P["icmp_rep_B"], "timeout")
        return (True, t + rtt, rtt, 2, P["icmp_req_B"] + P["icmp_rep_B"], "ok")

    if tech == "SNMP":
        f = net.oneway(True)
        if f is None or not host_up:
            return (False, t + to, None, 1, P["snmp_req_B"], "timeout")
        b = net.oneway(False)
        proc = r.lognormal(math.log(P["snmp_proc_median_ms"]), P["snmp_proc_sigma"]) / 1000
        if b is None:
            return (False, t + to, None, 1, P["snmp_req_B"], "timeout")
        rtt = f + proc + b
        if rtt >= to:
            return (False, t + to, None, 2, P["snmp_req_B"] + P["snmp_rep_B"], "timeout")
        flag = state["snmp_flag"](t + f)
        if flag:   # agent answered, but reports the service process missing
            return (False, t + rtt, rtt, 2, P["snmp_req_B"] + P["snmp_rep_B"], "errorflag")
        return (True, t + rtt, rtt, 2, P["snmp_req_B"] + P["snmp_rep_B"], "ok")

    if tech == "TCP":
        f = net.oneway(True)
        if f is None or not host_up:
            return (False, t + to, None, 1, P["tcp_syn_B"], "timeout")
        b = net.oneway(False)
        proc = P["tcp_proc_ms"] / 1000
        if not state["service_up"](t + f):     # closed port -> RST
            if b is None:
                return (False, t + to, None, 1, P["tcp_syn_B"], "timeout")
            rtt = f + proc + b
            return (False, t + rtt, rtt, 2, P["tcp_syn_B"] + P["tcp_rst_B"], "refused")
        if b is None:
            return (False, t + to, None, 1, P["tcp_syn_B"], "timeout")
        rtt = f + proc + b
        if rtt >= to:
            return (False, t + to, None, 2, P["tcp_syn_B"] + P["tcp_synack_B"], "timeout")
        # handshake complete: SYN, SYN-ACK, ACK + 4-packet close
        nbytes = P["tcp_syn_B"] + P["tcp_synack_B"] + 5 * P["tcp_small_B"]
        return (True, t + rtt, rtt, 7, nbytes, "ok")
    raise ValueError(tech)


def simulate_trial(rng, P, kind, loss, congested, T):
    """Run one trial; returns per-check records for all three techniques."""
    net = Net(rng, P, loss, congested)
    if kind == "nofault":
        end = P["warmup_s"] + P["nofault_measure_s"]
        t0 = None
    else:
        t0 = P["warmup_s"] + rng.uniform(0, T)
        end = t0 + P["fault_hold_s"]
    agent_delay = rng.uniform(0, P["snmp_agent_delay_max_s"])
    in_fault = (lambda t: t0 is not None and t0 <= t < t0 + P["fault_hold_s"])
    state = {
        "host_up": (lambda t: not (kind == "host" and in_fault(t))),
        "service_up": (lambda t: not (kind == "service" and in_fault(t))),
        "snmp_flag": (lambda t: kind == "service" and t0 is not None and
                      t0 + agent_delay <= t < t0 + P["fault_hold_s"]),
    }
    recs = []
    for tech in TECHS:
        phase = rng.uniform(0, T)          # independent schedule per technique
        t = phase
        while t < end:
            ok, done, rtt, pk, by, how = run_check(tech, t, net, state, P)
            recs.append((tech, t, done, ok, rtt, pk, by, how))
            t += T
    df = pd.DataFrame(recs, columns=["tech", "start", "done", "ok", "rtt", "pkts", "bytes", "how"])
    return df, t0, agent_delay


def first_alarm(checks, k, t_from):
    """Completion time of the k-th consecutive failed check among checks that
    start at or after t_from (None if none)."""
    run = 0
    for _, c in checks[checks.start >= t_from].iterrows():
        run = run + 1 if not c.ok else 0
        if run >= k:
            return c.done
    return None


def count_alarms(checks, k):
    """Number of distinct alarm episodes (runs of >= k consecutive failures)."""
    run, n = 0, 0
    for ok in checks.ok.values:
        if not ok:
            run += 1
            if run == k:
                n += 1
        else:
            run = 0
    return n


def run_all(outdir, seed=20261128, P=None, reps=REPS, blocks=BLOCKS, tag=""):
    P = P or PARAMS
    rng = np.random.default_rng(seed)
    os.makedirs(outdir, exist_ok=True)
    trials, det, fa, rtts, ovh = [], [], [], [], []
    tid = 0
    for bid, label, kind, losses, cong in blocks:
        for loss in losses:
            for T in INTERVALS:
                for rep in range(1, reps + 1):
                    tid += 1
                    df, t0, adelay = simulate_trial(rng, P, kind, loss, cong, T)
                    trials.append(dict(trial=tid, block=bid, condition=label, kind=kind, loss=loss,
                                       congestion=cong, T=T, rep=rep, t0=t0, snmp_agent_delay=adelay))
                    # overhead (whole trial)
                    for tech, g in df.groupby("tech"):
                        for okv, gg in g.groupby("ok"):
                            ovh.append(dict(trial=tid, block=bid, loss=loss, T=T, tech=tech, ok=bool(okv),
                                            checks=len(gg), pkts=gg.pkts.sum(), bytes=gg.bytes.sum()))
                    if kind == "nofault":
                        m = df[df.start >= P["warmup_s"]]
                        for tech, g in m.groupby("tech"):
                            g = g.sort_values("start")
                            r = g.rtt.dropna()
                            rtts.append(dict(trial=tid, block=bid, loss=loss, T=T, tech=tech,
                                             n_ok=len(r), rtt_mean_ms=r.mean() * 1000,
                                             rtt_sd_ms=r.std() * 1000, rtt_min_ms=r.min() * 1000,
                                             rtt_max_ms=r.max() * 1000, fail_frac=1 - g.ok.mean()))
                            for k in THRESHOLDS:
                                fa.append(dict(trial=tid, block=bid, loss=loss, T=T, tech=tech, k=k,
                                               checks=len(g), alarms=count_alarms(g, k)))
                    else:
                        for tech, g in df.groupby("tech"):
                            g = g.sort_values("start")
                            for k in THRESHOLDS:
                                ta = first_alarm(g, k, t0)
                                detected = ta is not None and ta - t0 <= P["window_s"]
                                det.append(dict(trial=tid, block=bid, kind=kind, loss=loss,
                                                congestion=cong, T=T, tech=tech, k=k,
                                                detected=detected,
                                                delay_s=(ta - t0) if detected else np.nan))
    out = {}
    for name, rows in [("trials", trials), ("detection", det), ("false_alarms", fa),
                       ("response_times", rtts), ("overhead", ovh)]:
        d = pd.DataFrame(rows)
        d.to_csv(os.path.join(outdir, f"{name}{tag}.csv"), index=False)
        out[name] = d
    with open(os.path.join(outdir, f"params{tag}.json"), "w") as fh:
        json.dump(dict(seed=seed, reps=reps, intervals=INTERVALS, thresholds=THRESHOLDS,
                       params=P), fh, indent=2)
    return out


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "results"
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261128
    out = run_all(outdir, seed)
    print({k: len(v) for k, v in out.items()})
