# LAN Monitoring Techniques: Simulation Code and Results

Companion repository for the MSc IT Masters Project report
**"A Comparative Analysis of Network Monitoring Techniques for LAN Performance and Fault Detection"**
by Usama Khan (B01848329), University of the West of Scotland, 2026/27.

The code is a discrete-event simulation that compares ICMP echo, SNMP GET and TCP connect checks as
fault detectors on a small LAN. It covers baseline operation, packet loss, congestion, host failure and
service failure, at polling intervals of 10 s and 30 s and failure thresholds of 1 and 3 (180 trials).
**All results are simulated.** Every assumed parameter is listed in `sim/monsim.py` (`PARAMS`) and in
Table 4.1 of the report.

## Contents

| Path | Purpose |
|---|---|
| `sim/monsim.py` | Simulation engine: runs all trials and writes the result CSV files |
| `sim/verify.py` | Eight automated verification checks (report Table 5.1) |
| `sim/analyse.py` | Statistics, validation, sensitivity analysis and figures |
| `sim/make_tables.py` | Builds the report tables from the result files |
| `results/` | Result files from the run used in the report (seed 20261128) |
| `figs/` | Figures used in the report |

## Requirements

Python 3.10 or later and the packages in `requirements.txt` (pandas must be version 2.2 or newer).

macOS / Linux:

```
pip3 install -r requirements.txt
```

Windows 10 / 11 (use `py`, not `python3`, which may open the Microsoft Store):

```
py -m pip install -r requirements.txt
```

If Python is not installed on Windows, install it from https://www.python.org/downloads/ and choose
"Install for current user" (no administrator rights needed).

## Reproducing the results

Run these commands from the folder that contains this README.

macOS / Linux:

```
python3 sim/monsim.py results            # run all 180 trials (seed 20261128)
python3 sim/verify.py results            # verification checks
python3 sim/analyse.py results figs      # statistics, sensitivity analysis, figures
python3 sim/make_tables.py results build # tables used in the report
```

Windows 10 / 11 (Command Prompt or PowerShell):

```
py sim/monsim.py results
py sim/verify.py results
py sim/analyse.py results figs
py sim/make_tables.py results build
```

The full experiment runs in about one second. A fixed random seed makes every result reproducible.
