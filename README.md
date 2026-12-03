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

- [What is in this repository](#what-is-in-this-repository)
- [Quick start (if you already use Python)](#quick-start-if-you-already-use-python)
- [Step 1: Download the code](#step-1-download-the-code)
- [Step 2: Set up and run on Windows 10 / 11](#step-2-set-up-and-run-on-windows-10--11)
- [Step 2: Set up and run on macOS](#step-2-set-up-and-run-on-macos)
- [Step 2: Set up and run on Linux](#step-2-set-up-and-run-on-linux)
- [What the commands produce](#what-the-commands-produce)
- [Running your own experiments](#running-your-own-experiments)
- [Reproducibility](#reproducibility)
- [Troubleshooting](#troubleshooting)

## What is in this repository

| Path | Purpose |
|---|---|
| `sim/monsim.py` | Simulation engine: runs all 180 trials and writes the raw result files |
| `sim/verify.py` | Eight automated verification checks (report Table 5.1) |
| `sim/analyse.py` | Statistics, validation, sensitivity analysis and figures |
| `sim/make_tables.py` | Builds the report tables (Markdown) from the result files |
| `results/` | Result files from the run used in the report (seed 20261128) |
| `figs/` | Figures used in the report |
| `requirements.txt` | Python packages needed: NumPy, pandas (2.2 or newer), SciPy, Matplotlib |

**Requirements:** Python 3.10 or later, about 350 MB of disk space for the packages, and an internet
connection for the one-time package install. No administrator rights, network equipment or virtual
machines are needed.

## Quick start (if you already use Python)

```
# macOS / Linux
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python sim/monsim.py my_results && python sim/verify.py my_results
python sim/analyse.py my_results my_figs && python sim/make_tables.py my_results my_tables
```

```
:: Windows (Command Prompt)
py -m venv .venv && .venv\Scripts\activate.bat
pip install -r requirements.txt
python sim\monsim.py my_results && python sim\verify.py my_results
python sim\analyse.py my_results my_figs && python sim\make_tables.py my_results my_tables
```

The step-by-step guides below explain each of these commands.

## Step 1: Download the code

**Option A, no Git needed:** at the top of this page, click the green **Code** button, then
**Download ZIP**. Unzip the file. You get a folder called `lan-monitoring-simulation-main`.

- Windows: right-click the ZIP in File Explorer, choose **Extract All…**, then **Extract**.
- macOS: double-click the ZIP in Finder.
- Linux: `unzip lan-monitoring-simulation-main.zip`

**Option B, with Git:**

```
git clone https://github.com/UsamaKhan196/lan-monitoring-simulation.git
cd lan-monitoring-simulation
```

All later commands are run from inside this folder: the one that contains `README.md`,
`requirements.txt` and the `sim` folder.

## Step 2: Set up and run on Windows 10 / 11

### 2.1 Install Python (skip if `py --version` already shows 3.10 or later)

Use **one** of these. Each installs the official Python from python.org for your user account only,
so no administrator password is needed.

- **Microsoft Store (easiest):** open the Microsoft Store, search for **Python Install Manager**
  (published by the Python Software Foundation), and click **Install**.
- **python.org:** go to https://www.python.org/downloads/, download the Windows installer and
  double-click it.
- **Command line:** in PowerShell, run
  `winget install 9NQ7512CXL7T -e --accept-package-agreements`

Then **close and reopen** your terminal and check:

```
py --version
```

It should print `Python 3.x.y` with x of 10 or more. If no runtime is installed yet, the
first `py` or `python` command downloads the latest one for you.

> If an older Python came from the classic python.org `.exe` installer, `py` still works.
> Make sure it reports 3.10 or later.

### 2.2 Open a terminal in the project folder

- **Windows 11:** open the project folder in File Explorer, right-click an empty area, and
  choose **Open in Terminal**.
- **Windows 10:** open the project folder in File Explorer, click the address bar, type `cmd`,
  and press Enter.

Check that you are in the right place. Running `dir` should list `README.md`, `requirements.txt` and `sim`.

### 2.3 Create a virtual environment and install the packages

A virtual environment keeps this project's packages separate from everything else on your computer.
You only do this once.

```
py -m venv .venv
```

Activate it. Use the line that matches your terminal:

| Terminal | Command |
|---|---|
| Command Prompt (`cmd`) | `.venv\Scripts\activate.bat` |
| PowerShell (Windows 11 Terminal default) | `.venv\Scripts\Activate.ps1` |

The prompt now starts with `(.venv)`. Install the packages:

```
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

> **PowerShell says "running scripts is disabled on this system"?** Either use Command Prompt
> instead, or allow local scripts for your account only. To do that, run
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer `Y`, and activate again.
> On a university or work computer, check the IT policy first.

### 2.4 Run the simulation

With `(.venv)` showing, run:

```
python sim\monsim.py my_results
python sim\verify.py my_results
python sim\analyse.py my_results my_figs
python sim\make_tables.py my_results my_tables
```

| Command | What it does |
|---|---|
| `monsim.py` | Runs all 180 trials (seed 20261128). Takes about a second. |
| `verify.py` | Runs the eight verification checks. All eight should show `Pass`. |
| `analyse.py` | Runs the statistics, the sensitivity analysis and draws the five figures. Takes about 10 seconds; allow up to a minute on an older laptop. |
| `make_tables.py` | Writes the report tables as Markdown files. |

To open the figures, run `start my_figs`, or open the `my_figs` folder in File Explorer.

### 2.5 Next time

Open a terminal in the folder again and activate the environment. That is
`.venv\Scripts\activate.bat` in Command Prompt or `.venv\Scripts\Activate.ps1` in PowerShell.
Then run the commands in 2.4. To leave the environment, type `deactivate`.

## Step 2: Set up and run on macOS

### 2.1 Install Python (skip if `python3 --version` already shows 3.10 or later)

Use **one** of these:

- **python.org (recommended):** download the macOS installer from
  https://www.python.org/downloads/ and run it.
- **Homebrew:** `brew install python`

> On a new Mac, typing `python3` may offer to install the Xcode Command Line Tools. That
> also works, but its Python can be older than 3.10, so check the version.

### 2.2 Open a terminal in the project folder

Open **Terminal** (Applications → Utilities). Type `cd `, with a space after it, then drag the
project folder from Finder into the Terminal window, and press Return. Running `ls` should list
`README.md`, `requirements.txt` and `sim`.

### 2.3 Create a virtual environment and install the packages

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The prompt now starts with `(.venv)`. A virtual environment is required with Homebrew Python, which
blocks system-wide `pip install`. It is a good idea with any Python.

### 2.4 Run the simulation

```
python sim/monsim.py my_results
python sim/verify.py my_results
python sim/analyse.py my_results my_figs
python sim/make_tables.py my_results my_tables
open my_figs
```

The commands do the same as on Windows (see the table in the Windows section).

### 2.5 Next time

Run `cd` into the folder, then `source .venv/bin/activate`, then the commands in 2.4.

## Step 2: Set up and run on Linux

### 2.1 Install Python and the venv module

Most distributions already include Python 3.10 or later. Install the virtual-environment support
if it is missing:

| Distribution | Command |
|---|---|
| Ubuntu / Debian / Linux Mint | `sudo apt update && sudo apt install python3 python3-venv python3-pip` |
| Fedora | `sudo dnf install python3 python3-pip` |
| Arch / Manjaro | `sudo pacman -S python python-pip` |

Check the version with `python3 --version`.

### 2.2 Create a virtual environment, install and run

From the project folder:

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python sim/monsim.py my_results
python sim/verify.py my_results
python sim/analyse.py my_results my_figs
python sim/make_tables.py my_results my_tables
xdg-open my_figs
```

Recent Ubuntu and Debian releases block system-wide `pip install`, which is why the virtual
environment is used.

## What the commands produce

| Folder | Files |
|---|---|
| `my_results/` | Raw data: `trials.csv`, `detection.csv`, `false_alarms.csv`, `response_times.csv`, `overhead.csv`, `params.json` |
| `my_results/` | Summary tables written by `verify.py` and `analyse.py` (`table_*.csv`) |
| `my_results/sensitivity/` | Re-runs with different check timeouts and SNMP agent delays |
| `my_figs/` | The five figures used in the report (PNG) |
| `my_tables/` | The report tables as Markdown files |

The commands write to `my_results`, `my_figs` and `my_tables`, so the original `results/` and
`figs/` folders are not touched. You can compare your output with them. If you prefer, you
can pass `results` and `figs` to regenerate the originals in place.

The CSV files open directly in Excel, LibreOffice Calc, Numbers or Google Sheets.

## Running your own experiments

- **Different random seed:** add the seed after the output folder, for example
  `python sim/monsim.py seed_42 42`. Then run the other three scripts on `seed_42`.
- **Different network assumptions:** edit the `PARAMS` dictionary near the top of `sim/monsim.py`.
  Examples are the check timeout, delay and jitter, the SNMP agent delay, the congestion settings
  and the packet sizes. Each value has a comment that explains it. Save the file, then run all four
  commands into a new output folder.
- **Different scenarios:** the polling intervals, failure thresholds, number of repetitions and
  scenario blocks B1–B7 are defined just below `PARAMS` (`INTERVALS`, `THRESHOLDS`, `REPS`,
  `BLOCKS`).
- **Using the data elsewhere:** every result file is a plain CSV with one row per trial, check
  series or alarm. You can load it into pandas, R, SPSS or a spreadsheet.

## Reproducibility

The simulation uses a fixed random seed (20261128 by default) and NumPy's platform-independent
random generator, so the raw result files (`trials.csv`, `detection.csv`, `false_alarms.csv`,
`response_times.csv`, `overhead.csv`) are the same on every run. A clean install with the newest
package versions (Python 3.13, NumPy 2.5, pandas 3.1, SciPy 1.18, Matplotlib 3.11) reproduced
them byte for byte. With newer
versions of NumPy, pandas or SciPy, some derived statistics in the `table_*.csv` files can differ in
the last decimal place, or in the last rounded digit of a percentage. This comes from
floating-point arithmetic, and it does not change any result or conclusion in the report.

## Troubleshooting

| Problem | Fix |
|---|---|
| Windows: `python` opens the Microsoft Store | Use `py` instead. Or turn the "Python (default)" aliases off and on again in **Settings → Apps → Advanced app settings → App execution aliases**. |
| Windows: `'py' is not recognized` | Python is not installed, or the terminal was opened before installing it. Install Python (Windows 2.1) and open a new terminal. |
| PowerShell: "running scripts is disabled" | Use Command Prompt, or see the note in Windows step 2.3. |
| `externally-managed-environment` error from pip | You are not inside the virtual environment. Activate `.venv` first (the prompt must show `(.venv)`). |
| `No module named numpy` (or pandas, scipy, matplotlib) | The virtual environment is not active, or the install step was skipped. Activate it and run `python -m pip install -r requirements.txt`. |
| `can't open file ... sim/monsim.py` | The terminal is not in the project folder. Go to the folder that contains `README.md` and try again. |
| macOS/Linux: `python: command not found` before activating | Use `python3`. Inside the activated `.venv`, `python` works. |
| Python older than 3.10 | Install a newer Python (see step 2.1 for your system) and recreate `.venv`. |

## Citation

If you use this code, please cite the report:

> Khan, U. (2026) *A Comparative Analysis of Network Monitoring Techniques for LAN Performance and
> Fault Detection*. MSc IT Masters Project, University of the West of Scotland.
