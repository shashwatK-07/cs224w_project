"""Fetch the prior-season player tables that the node features need.

Node features for season t come from season t-1, so seasons 2021-22 .. 2025-26
need LeagueDashPlayerStats / LeagueDashPlayerBioStats for 2020-21 .. 2024-25.
Every response is written to disk as raw JSON next to the existing files, with
the same file naming, and existing files are never re-fetched.

Usage:  python scripts/fetch_player_stats.py [--raw RAW_DIR] [--seasons 2020-21 2021-22 ...]
"""
import argparse, json, os, sys, time

DEFAULT_RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                           "cs224w_data_raw", "raw")
TABLES = [("Advanced", "PerGame"), ("Base", "Per100Possessions"), ("Base", "Totals")]


def fetch(fn, path, retries=4):
    if os.path.exists(path):
        print("cached ", os.path.basename(path)); return
    for k in range(retries):
        try:
            d = fn()
            with open(path, "w", encoding="utf-8") as f:
                json.dump(d, f)
            print("fetched", os.path.basename(path), len(d["resultSets"][0]["rowSet"]), "rows")
            time.sleep(1.0)
            return
        except Exception as e:  # noqa: BLE001
            print("retry", k, os.path.basename(path), type(e).__name__, str(e)[:120]); time.sleep(5 * (k + 1))
    sys.exit(f"failed: {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=DEFAULT_RAW)
    ap.add_argument("--seasons", nargs="+", default=["2020-21", "2021-22", "2024-25", "2025-26"])
    a = ap.parse_args()
    from nba_api.stats.endpoints import leaguedashplayerstats, leaguedashplayerbiostats
    for season in a.seasons:
        for measure, per_mode in TABLES:
            path = os.path.join(a.raw, "LeagueDashPlayerStats", f"{season}_{measure}_{per_mode}.json")
            fetch(lambda: leaguedashplayerstats.LeagueDashPlayerStats(
                season=season, measure_type_detailed_defense=measure, per_mode_detailed=per_mode,
                season_type_all_star="Regular Season", timeout=60).get_dict(), path)
        path = os.path.join(a.raw, "LeagueDashPlayerBioStats", f"{season}.json")
        fetch(lambda: leaguedashplayerbiostats.LeagueDashPlayerBioStats(
            season=season, season_type_all_star="Regular Season", timeout=60).get_dict(), path)


if __name__ == "__main__":
    main()
