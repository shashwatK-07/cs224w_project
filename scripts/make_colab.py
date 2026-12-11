"""Build the Colab notebook and the code bundle it runs.

    python scripts/make_colab.py

Writes
    colab/CS224W_Lineup_Synergy.ipynb   the notebook (upload next to the bundle in Google Drive)
    dist/cs224w_code.zip                code, config, tests, run scripts, reports and the prior-season
                                        player tables that are not in cs224w_data_raw.zip

Left out on purpose: the raw play-by-play cache (the notebook reads cs224w_data_raw.zip from Drive), every
regenerable table and result (data/processed, data/results, data/interim, logs), the local venv and caches,
the stats.nba.com scraper (fetch.py, config.py; stats.nba.com refuses most cloud IPs, so it cannot run on
Colab), the milestone-era pipeline that no longer imports (build_stints.py, milestone_stats.py,
probe_game.py) and the LaTeX/PDF write-ups.
"""
from __future__ import annotations

import glob
import json
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLE = "cs224w_code.zip"
NOTEBOOK = "CS224W_Lineup_Synergy.ipynb"
DRIVE_FOLDER = "CS224W Lineup Synergy"

INCLUDE = ["config.yaml", "pyproject.toml", "README.md", "DECISIONS.md", "data/bad_data_log.csv",
           "src/synergy/*.py", "tests/*.py", "reports/*.md", "reports/ftfix/*.md", "scripts/*.py", "scripts/*.sh",
           "data/raw/LeagueDashPlayerStats/*.json", "data/raw/LeagueDashPlayerBioStats/*.json"]
EXCLUDE = {"src/synergy/build_stints.py", "src/synergy/fetch.py", "src/synergy/config.py",
           "scripts/milestone_stats.py", "scripts/probe_game.py", "scripts/fetch_player_stats.py",
           "scripts/make_colab.py"}


def bundle() -> list[str]:
    files = []
    for pat in INCLUDE:
        for p in sorted(glob.glob(os.path.join(ROOT, pat))):
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            if rel not in EXCLUDE and "__pycache__" not in rel:
                files.append(rel)
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    with zipfile.ZipFile(os.path.join(ROOT, "dist", BUNDLE), "w", zipfile.ZIP_DEFLATED) as z:
        for rel in files:
            z.write(os.path.join(ROOT, rel), rel)
    return files


def md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(keepends=True)}


def code(text: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n").splitlines(keepends=True)}


CELLS = [
    md(f"""
# NBA lineup synergy with hypergraph neural networks (CS224W)

Runs the whole project end to end: stint building from play-by-play, validation, RAPM, the hypergraph
encoders (ED-HNN, AllSet, HypergraphConv, DeepSets) and the evaluation against RAPM. The write-up of what the
results mean is `reports/model_summary.md` (shown at the end).

**Needs in Google Drive**

* `My Drive/cs224w_data_raw.zip`: the raw API cache (found anywhere in My Drive if not there).
* `My Drive/{DRIVE_FOLDER}/{BUNDLE}`: the code bundle, uploaded next to this notebook.
  Rebuild it with `python scripts/make_colab.py` after changing the code.

**Runtime.** Everything runs on CPU; a GPU runtime does not help (training is CPU-only for now). On a standard
Colab CPU runtime: setup and the data pipeline about 10 minutes, the quick model suite about an hour, the full
grid with three seeds several hours. Switch on the optional suites in the settings cell.

**Not in this notebook:** the stats.nba.com scraper (stats.nba.com refuses most cloud IPs; the cache comes from
the zip), the milestone-era pipeline, and the LaTeX write-ups.
"""),
    md("## Settings"),
    code(f"""
DRIVE_DIR = "/content/drive/MyDrive/{DRIVE_FOLDER}"   # folder with {BUNDLE}; runs are saved under runs/
RAW_ZIP = None                  # None = look for cs224w_data_raw.zip anywhere in My Drive
WORK = "/content/cs224w_project"

# Stint rule (reports/model_summary.md, "Update"): True keeps a free-throw trip open across the dead-ball team
# rebound after a missed first free throw (the corrected rule, results in reports/ftfix/). False reproduces the
# committed tables and reports exactly.
DEADBALL_REBOUND_KEEPS_TRIP = False

SUITE = "quick"                 # "quick": one config per encoder, seed 0 | "full": grid x seeds 0,1,2 (hours)
RUN_SYNTHETIC = False           # planted-synergy targets (1 and 3 per 100); roughly doubles the model suite
RUN_CHECKS = False              # context head and n_s >= 3 checks       -> model_results_context*, _n3ng*
RUN_TARGETS = False             # expected-points and process targets    -> model_results_xpts*, _process*
RUN_SEEDS_XPTS = False          # expected-points target at three seeds  -> model_results_seeds_xpts.md
SAVE_TO_DRIVE = True            # copy reports/ and data/results/ to DRIVE_DIR/runs/<timestamp>/
"""),
    md("## 1. Mount Drive, unpack the code and the raw data"),
    code("""
from google.colab import drive
drive.mount("/content/drive")

import glob, os, re, shutil, subprocess, sys, time, zipfile
if RAW_ZIP is None:
    hits = glob.glob("/content/drive/MyDrive/cs224w_data_raw.zip") or \\
           glob.glob("/content/drive/MyDrive/**/cs224w_data_raw.zip", recursive=True)
    assert hits, "cs224w_data_raw.zip not found in My Drive: set RAW_ZIP"
    RAW_ZIP = hits[0]
print("raw data:", RAW_ZIP)

shutil.rmtree(WORK, ignore_errors=True)
zipfile.ZipFile(os.path.join(DRIVE_DIR, "cs224w_code.zip")).extractall(WORK)
shutil.copy(RAW_ZIP, "/content/raw.zip")                 # local copy: much faster to extract than over Drive
with zipfile.ZipFile("/content/raw.zip") as z:           # the zip holds raw/<Endpoint>/<file>.json
    for m in z.infolist():
        if not os.path.exists(os.path.join(WORK, "data", m.filename)):   # bundle's player tables win
            z.extract(m, os.path.join(WORK, "data"))
print(len(os.listdir(f"{WORK}/data/raw/PlayByPlayV3")), "games of play-by-play")

cfg_path = f"{WORK}/config.yaml"
cfg_txt = open(cfg_path).read()
cfg_txt = re.sub(r"deadball_rebound_keeps_trip: (true|false)",
                 f"deadball_rebound_keeps_trip: {str(DEADBALL_REBOUND_KEEPS_TRIP).lower()}", cfg_txt)
open(cfg_path, "w").write(cfg_txt)
"""),
    md("## 2. Install and test"),
    code("""
!pip -q install torch_geometric tabulate
!pip -q install --no-deps -e {WORK}
%cd {WORK}/src
!python -m pytest -q {WORK}/tests
"""),
    code("""
from IPython.display import Markdown, display

def show(report, start=None):
    \"\"\"Render reports/<report>.md, optionally from the first line containing `start`.\"\"\"
    txt = open(f"{WORK}/reports/{report}.md", encoding="utf-8").read()
    if start and start in txt:
        txt = txt[txt.index(start):]
    display(Markdown(txt))

def sh(cmd):
    \"\"\"Run a shell command from src/ and stream its output into the cell.\"\"\"
    print(">>", cmd, flush=True)
    p = subprocess.Popen(cmd, shell=True, cwd=f"{WORK}/src", stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        print(line, end="", flush=True)
    assert p.wait() == 0, f"failed: {cmd}"

os.makedirs(f"{WORK}/data/results", exist_ok=True)
"""),
    md("## 3. Data pipeline: stints, splits, node features, validation, RAPM, hypergraph"),
    code("""
t0 = time.time()
sh(f"python -W ignore -m synergy.build --workers {os.cpu_count()}")
sh("python -W ignore -m synergy.splits")
sh("python -W ignore -m synergy.features")
sh("python -W ignore -m synergy.validate > /dev/null")
sh("python -W ignore -m synergy.rapm")
sh("python -W ignore -m synergy.hypergraph")
print(f"pipeline done in {(time.time() - t0) / 60:.1f} min")
show("validation_summary")
"""),
    md("""
## 4. Model suite

`quick`: lineup-indicator ridge, factorization machine, DeepSets and the three hypergraph encoders at one
configuration (depth 1, width 64, dropout 0.2), seed 0. `full`: the depth x width grid chosen on validation,
then the best configuration at seeds 1 and 2, and a seed-aggregated report (`model_results_seeds.md`).
"""),
    code("""
t0 = time.time()
args = "--quick --seeds 0" if SUITE == "quick" else "--seeds 0 1 2"
sh(f"python -W ignore ../scripts/run_models.py {args}{'' if RUN_SYNTHETIC else ' --skip-synthetic'}")
if SUITE != "quick":
    sh("python -W ignore -m synergy.seeds --out model_results_seeds.md > /dev/null")
print(f"model suite done in {(time.time() - t0) / 60:.1f} min")
show("model_results", "## Paired difference")
"""),
    code("""
if SUITE != "quick":
    show("model_results_seeds")
if RUN_SYNTHETIC:
    for s in ("3", "1"):
        show(f"model_results_synthetic_{s}", "## Recovery")
"""),
    md("## 5. Optional suites (switch on in the settings cell)"),
    code("""
if RUN_CHECKS:
    sh("sh ../scripts/run_checks.sh")
    show("model_results_context_vs_ctxonly", "## Paired difference")
if RUN_TARGETS:
    sh("sh ../scripts/run_targets.sh")
    show("model_results_xpts", "## Paired difference")
if RUN_SEEDS_XPTS:
    sh("sh ../scripts/run_seeds.sh")
    show("model_results_seeds_xpts")
"""),
    md("""
## 6. Which 2025-26 lineups does a model think have synergy?

The `synergy` column of a run's predictions is the antisymmetric term g(A, B) - g(B, A) per stint (home minus
away). Averaged over a lineup's held-out-season possessions it is that model's estimate of the lineup's
synergy beyond the players' additive RAPM values, in points per 100 possessions.
"""),
    code("""
import json
import pandas as pd

RUN = "edhnn_d1_w64_p0.2_s0"      # any data/results/preds_<run>.parquet
MIN_POSS = 200

st = pd.read_parquet(f"{WORK}/data/processed/stints_model.parquet").reset_index(drop=True)
pr = pd.read_parquet(f"{WORK}/data/results/preds_{RUN}.parquet").sort_values("row").reset_index(drop=True)
st["syn"] = pr.synergy.to_numpy()
d = st[st.season == "2025-26"]
parts = [pd.DataFrame({"lineup": d[f"{side}_players"], "team": d[f"{side}_team"], "n": d.n_s,
                       "syn": sign * d.syn * d.n_s, "y": sign * d.y_s * d.n_s})
         for side, sign in (("home", 1.0), ("away", -1.0))]
g = pd.concat(parts).groupby("lineup").agg(team=("team", "first"), n=("n", "sum"), syn=("syn", "sum"), y=("y", "sum"))
g = g[g.n >= MIN_POSS].copy()
g["synergy /100"] = (g.syn / g.n).round(2)
g["actual margin /100"] = (g.y / g.n).round(1)

ix = json.load(open(glob.glob(f"{WORK}/data/raw/PlayerIndex/*.json")[0], encoding="utf-8"))["resultSets"][0]
h = ix["headers"]
name = {r[h.index("PERSON_ID")]: f'{r[h.index("PLAYER_FIRST_NAME")][:1]}. {r[h.index("PLAYER_LAST_NAME")]}' for r in ix["rowSet"]}
gl = json.load(open(f"{WORK}/data/raw/LeagueGameLog/2025-26_RegularSeason.json", encoding="utf-8"))["resultSets"][0]
hh = gl["headers"]
abbr = {r[hh.index("TEAM_ID")]: r[hh.index("TEAM_ABBREVIATION")] for r in gl["rowSet"]}
g["team"] = g.team.map(lambda t: abbr.get(t, t))
g["players"] = [", ".join(name.get(int(p), p) for p in lu.split(",")) for lu in g.index]
cols = ["team", "players", "n", "synergy /100", "actual margin /100"]
print(f"{len(g)} lineups with at least {MIN_POSS} possessions in 2025-26 ({RUN})")
display(g.sort_values("synergy /100", ascending=False)[cols].head(10).reset_index(drop=True))
display(g.sort_values("synergy /100")[cols].head(10).reset_index(drop=True))
"""),
    md("## 7. Save to Drive and read the summary"),
    code("""
if SAVE_TO_DRIVE:
    dest = os.path.join(DRIVE_DIR, "runs", time.strftime("%Y%m%d-%H%M%S"))
    shutil.copytree(f"{WORK}/reports", os.path.join(dest, "reports"))
    shutil.copytree(f"{WORK}/data/results", os.path.join(dest, "results"))
    print("saved to", dest)
show("model_summary")
"""),
]


def notebook() -> dict:
    return {"nbformat": 4, "nbformat_minor": 5, "cells": CELLS,
            "metadata": {"colab": {"name": NOTEBOOK, "provenance": []},
                         "kernelspec": {"name": "python3", "display_name": "Python 3"},
                         "language_info": {"name": "python"}}}


def main() -> int:
    files = bundle()
    os.makedirs(os.path.join(ROOT, "colab"), exist_ok=True)
    with open(os.path.join(ROOT, "colab", NOTEBOOK), "w", encoding="utf-8") as f:
        json.dump(notebook(), f, indent=1, ensure_ascii=False)
        f.write("\n")
    size = os.path.getsize(os.path.join(ROOT, "dist", BUNDLE))
    print(f"{len(files)} files -> dist/{BUNDLE} ({size / 1e6:.1f} MB); notebook -> colab/{NOTEBOOK}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
