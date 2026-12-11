"""Build the self-contained Colab notebook (the course's Colab deliverable).

    python scripts/make_colab.py

Writes colab/CS224W_Lineup_Synergy.ipynb: every module, config file, run script and test is written to disk
with %%writefile in a documented section, then the pipeline and the model suite run. The notebook downloads
cs224w_data_raw.zip (RAW_ID) and cs224w_player_tables.zip (PLAYERS_ID, the prior-season player tables that are
not in the raw zip) from Google Drive with gdown, so both must be shared as "anyone with the link"; it falls
back to copies in the user's own My Drive. Also writes dist/cs224w_code.zip, a code bundle (not used by the
notebook). Left out: the stats.nba.com scraper (refused from cloud IPs), the milestone-era pipeline and the
LaTeX write-ups.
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


RAW_ID = "1o9tlfqCrBXUygz1RN9bv5gaEet3GQ5yn"       # cs224w_data_raw.zip (Drive, share: anyone with the link)
PLAYERS_ID = "1y8gHM1cvOXYf6G4BtqnBh4_Y-H9XOBdc"   # cs224w_player_tables.zip (prior-season player tables)
W = "/content/cs224w_project"

# (section title, explanation, files written by %%writefile in that section)
SECTIONS = [
    ("Configuration and raw-file helpers",
     "`config.yaml` holds every data-processing rule (seasons, splits, garbage time, neutral-site games, the "
     "possession check). `io.py` loads the cached NBA API JSON; `clock.py` converts game clocks to tenths of "
     "a second since tip-off, the unit of the rotation data.",
     ["config.yaml", "pyproject.toml", "src/synergy/__init__.py", "src/synergy/io.py", "src/synergy/clock.py"]),
    ("Stints from play-by-play",
     "A stint is a stretch with the same ten players on the floor. `lineups.py` works out who is on the floor "
     "(period starters from play-by-play first, then GameRotation) and resolves substitution names; "
     "`stints.py` walks each game's events, counts possessions and points per stint and side; `build.py` runs "
     "it over all 6,153 games in parallel; `validate.py` checks five players a side, final scores and the "
     "possession count against the box score.",
     ["src/synergy/lineups.py", "src/synergy/stints.py", "src/synergy/build.py", "src/synergy/validate.py"]),
    ("Splits and player-season node features",
     "`splits.py` assigns whole games to train / validation / test (seed 224), holds out the 2025-26 season, "
     "and flags lineups never seen in training. `features.py` builds the 26 prior-season features of every "
     "player-season node, z-scored on the training seasons.",
     ["src/synergy/splits.py", "src/synergy/features.py"]),
    ("Baselines: RAPM and lineup-indicator ridge",
     "RAPM (regularised adjusted plus-minus) is the additive player model every GNN is compared with: "
     "margin = home court + sum of home player values - sum of away player values, fitted by possession-"
     "weighted ridge. The lineup-indicator ridge adds one coefficient per lineup.",
     ["src/synergy/rapm.py", "src/synergy/lineup_ridge.py"]),
    ("The hypergraph",
     "Nodes are player-seasons with their features; every distinct five-player lineup in a season is a "
     "hyperedge (86,461 of them), optionally with pair and trio hyperedges. Each stint points at its home and "
     "away hyperedges. Built from features and lineup membership only, never from margins, so no labels leak.",
     ["src/synergy/hypergraph.py"]),
    ("Models: hypergraph encoders and the RAPM-initialised decoder",
     "Encoders: ED-HNN, AllSet (AllDeepSets) and PyG's `HypergraphConv`, with DeepSets (no message passing) as "
     "the ablation. A lineup embedding is pooled from its five node states. Decoder: y = h * home + sum beta_A "
     "- sum beta_B + g(z_A, z_B) - g(z_B, z_A); beta and h start at the RAPM solution and g's last layer at "
     "zero, so epoch 0 is exactly RAPM. Also a factorization-machine baseline and an optional context head on "
     "period, clock and score.",
     ["src/synergy/models.py"]),
    ("Training",
     "Full-batch training on the possession-weighted squared error plus the RAPM ridge penalty, early "
     "stopping on validation. Writes per-stint predictions and metrics to `data/results/`.",
     ["src/synergy/train.py"]),
    ("Evaluation",
     "`evaluate.py`: paired difference in weighted squared error against RAPM with a 95% interval from "
     "resampling whole games, by test set and stint length, plus lineup-level error. `seeds.py`: the same "
     "averaged over seeds, with a paired bootstrap over lineups.",
     ["src/synergy/evaluate.py", "src/synergy/seeds.py"]),
    ("Extensions: planted synergy and lower-noise targets",
     "Semi-synthetic targets with a known planted synergy (can the models recover it?), the expected-points "
     "margin and per-team process targets, and the process model that predicts them.",
     ["src/synergy/synthetic.py", "src/synergy/synthetic_process.py", "src/synergy/process.py",
      "src/synergy/train_process.py", "src/synergy/evaluate_process.py"]),
    ("Run scripts and tests",
     "`run_models.py` runs the model suite in order; the shell scripts run the optional checks. The tests "
     "check the possession and lineup rules on hand-built play-by-play.",
     ["scripts/run_models.py", "scripts/run_checks.sh", "scripts/run_targets.sh", "scripts/run_seeds.sh",
      "tests/test_build_game.py"]),
]


def writefile(rel: str) -> dict:
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read().rstrip("\n") + "\n"
    if rel == "scripts/make_colab.py":
        raise ValueError
    return code(f"%%writefile {W}/{rel}\n" + src)


def build_cells() -> list[dict]:
    cells = [md(f"""
# NBA lineup synergy with hypergraph neural networks (CS224W)

**Task.** Predict the point margin of a stint (a stretch of play with the same ten players on the floor) from
the two opposing five-player lineups, and ask whether lineups are worth more than the sum of their players.
The baseline is RAPM, an additive player model; the graph models treat each lineup as a hyperedge over
player-season nodes and add a learned lineup-interaction ("synergy") term on top of RAPM.

**Data.** NBA play-by-play, rotation and box-score data for the 2021-22 to 2025-26 regular seasons (6,153
games, about 185,000 stints) from the public stats.nba.com API, cached as JSON and downloaded below.

**This notebook** contains all the code: data processing, the hypergraph, the models, training and
evaluation. Every module is written to disk with `%%writefile` in its own section, then the pipeline is run.
Runs on a standard CPU runtime (no GPU needed): data pipeline about 10 minutes, quick model suite about an hour.
"""),
        md("## Settings"),
        code(f"""
WORK = "{W}"
SUITE = "quick"                 # "quick": one config per encoder, seed 0 | "full": grid x seeds 0,1,2 (hours)
RUN_SYNTHETIC = False           # planted-synergy targets; roughly doubles the model suite
RUN_CHECKS = False              # context head and n_s >= 3 checks
RUN_TARGETS = False             # expected-points and process targets
# Free-throw trip rule: True keeps a trip open across the dead-ball team rebound after a missed first free
# throw (the corrected rule); False reproduces the project's committed tables and reports exactly.
DEADBALL_REBOUND_KEEPS_TRIP = False

import os
for d in ("src/synergy", "scripts", "tests", "data/raw", "data/processed", "data/results", "reports"):
    os.makedirs(f"{{WORK}}/{{d}}", exist_ok=True)
"""),
        md("## Download the data\n\nThe raw API cache (113 MB) and the prior-season player tables used for node "
           "features, from Google Drive. If the download fails, put `cs224w_data_raw.zip` in your own My Drive "
           "and the cell falls back to it."),
        code(f"""
import glob, shutil, subprocess, zipfile
RAW_ID, PLAYERS_ID = "{RAW_ID}", "{PLAYERS_ID}"

def fetch(file_id, dest, fallback_name):
    \"\"\"Download a shared Drive file with gdown; fall back to a copy in the mounted My Drive.\"\"\"
    if subprocess.run(["gdown", "-q", file_id, "-O", dest]).returncode == 0 and zipfile.is_zipfile(dest):
        return
    from google.colab import drive
    drive.mount("/content/drive")
    hits = glob.glob(f"/content/drive/MyDrive/**/{{fallback_name}}", recursive=True)
    assert hits, f"{{fallback_name}} not found: share it by link or put it in My Drive"
    shutil.copy(hits[0], dest)

fetch(RAW_ID, "/content/raw.zip", "cs224w_data_raw.zip")
fetch(PLAYERS_ID, "/content/players.zip", "cs224w_player_tables.zip")
for z in ("/content/raw.zip", "/content/players.zip"):        # both hold raw/<Endpoint>/<file>.json
    zipfile.ZipFile(z).extractall(f"{{WORK}}/data")
print(len(os.listdir(f"{{WORK}}/data/raw/PlayByPlayV3")), "games of play-by-play")
"""),
    ]
    for i, (title, text, files) in enumerate(SECTIONS, 1):
        cells.append(md(f"## {i}. {title}\n\n{text}"))
        cells.extend(writefile(f) for f in files)
    cells += [
        md("## Install, apply the settings and run the tests"),
        code("""
!pip -q install torch_geometric tabulate
import re
cfg = open(f"{WORK}/config.yaml").read()
cfg = re.sub(r"deadball_rebound_keeps_trip: (true|false)",
             f"deadball_rebound_keeps_trip: {str(DEADBALL_REBOUND_KEEPS_TRIP).lower()}", cfg)
open(f"{WORK}/config.yaml", "w").write(cfg)
%cd {WORK}/src
!python -m pytest -q {WORK}/tests

from IPython.display import Markdown, display

def show(report, start=None):
    \"\"\"Render reports/<report>.md, optionally from the first line containing `start`.\"\"\"
    txt = open(f"{WORK}/reports/{report}.md", encoding="utf-8").read()
    display(Markdown(txt[txt.index(start):] if start and start in txt else txt))

def sh(cmd):
    \"\"\"Run a shell command from src/ and stream its output into the cell.\"\"\"
    print(">>", cmd, flush=True)
    p = subprocess.Popen(cmd, shell=True, cwd=f"{WORK}/src", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        print(line, end="", flush=True)
    assert p.wait() == 0, f"failed: {cmd}"
"""),
        md("## Run the data pipeline\n\nStints for every game, splits, node features, validation checks, the "
           "RAPM baseline and the hypergraph."),
        code("""
import time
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
        md("## Train and evaluate the models\n\nBaselines, DeepSets and the three hypergraph encoders, each "
           "compared with RAPM. `*` marks a 95% game-bootstrap interval that excludes zero."),
        code("""
t0 = time.time()
args = "--quick --seeds 0" if SUITE == "quick" else "--seeds 0 1 2"
sh(f"python -W ignore ../scripts/run_models.py {args}{'' if RUN_SYNTHETIC else ' --skip-synthetic'}")
if SUITE != "quick":
    sh("python -W ignore -m synergy.seeds --out model_results_seeds.md > /dev/null")
print(f"model suite done in {(time.time() - t0) / 60:.1f} min")
show("model_results", "## Paired difference")
if SUITE != "quick":
    show("model_results_seeds")
"""),
        code("""
# Optional suites (switch on in the settings cell).
if RUN_CHECKS:
    sh("sh ../scripts/run_checks.sh")
    show("model_results_context_vs_ctxonly", "## Paired difference")
if RUN_TARGETS:
    sh("sh ../scripts/run_targets.sh")
    show("model_results_xpts", "## Paired difference")
"""),
        md("## Which 2025-26 lineups does the model think have synergy?\n\nThe `synergy` column of a run's "
           "predictions is g(A, B) - g(B, A) per stint (home minus away). Averaged over a lineup's possessions in "
           "the held-out season it is the model's estimate of the lineup's value beyond its players' RAPM, in "
           "points per 100 possessions."),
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
    ]
    return cells


def notebook() -> dict:
    return {"nbformat": 4, "nbformat_minor": 5, "cells": build_cells(),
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
