"""Reconstruct who is on the floor.

GameRotation gives each player's on-court intervals, but in some games it is missing players,
duplicates rows, or overlaps intervals, and its interval boundaries do not always agree with the
order of play-by-play events. Play-by-play substitutions name the outgoing player by id and the
incoming player only by name ("SUB: Je. Green FOR Porter Jr."), and substitutions made at period
breaks are not events at all. This module combines both sources:

  * period starters are inferred from play-by-play first: a player who acts in a period before
    being substituted in, or who is substituted out before being substituted in, started it.
    Missing starters are filled from GameRotation (players whose interval covers the period
    start and who were not substituted in during the period), then from the lineup that ended
    the previous period;
  * incoming substitutes are resolved by name against the team roster (accents stripped,
    suffixes such as "Jr." optional, first-name prefixes such as "Je." honoured), with the
    rotation entry time as a tie-breaker and the historical player index as a last resort.

Every decision that departs from the rotation data is recorded in `notes` so the build report
can list it.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field

from .clock import game_time, period_start

SUB_RE = re.compile(r"^SUB: (.+?) FOR (.+?)$")
SUFFIX_RE = re.compile(r"\s+(jr\.?|sr\.?|ii|iii|iv|v)$")


def norm(s: str, umlaut: bool = False) -> str:
    s = (s or "").lower().replace("\u2019", "'")
    if umlaut:
        s = s.replace("ö", "oe").replace("ü", "ue").replace("ä", "ae")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip()


def variants(last: str) -> set[str]:
    """Spelling variants of a last name as it may appear in descriptions, rotation or box score."""
    out = set()
    for v in (norm(last), norm(last, umlaut=True)):
        out |= {v, v.replace(".", "")}
    return {v.strip() for v in out if v.strip()}


def parse_name(name: str) -> tuple[str | None, str]:
    """'Je. Green' -> ('je', 'green'); 'Porter Jr.' -> (None, 'porter jr.'); 'G. Antetokounmpo' -> ('g', ...)."""
    n = norm(name)
    m = re.match(r"^([a-z'\-]+)\. (.+)$", n)
    if m and len(m.group(1)) <= 4:
        return m.group(1), m.group(2)
    return None, n


def last_keys(last: str) -> set[str]:
    """Exact keys plus suffix-stripped ones."""
    keys = set()
    for v in variants(last):
        keys |= {v, SUFFIX_RE.sub("", v).strip()}
    return {k for k in keys if k}


@dataclass
class Player:
    pid: int
    team: int
    first: str = ""
    last: str = ""
    keys: set[str] = field(default_factory=set)
    exact: set[str] = field(default_factory=set)

    def matches(self, prefix: str | None, last: str, exact: bool) -> bool:
        q = set(variants(last))
        if not exact:
            q |= {SUFFIX_RE.sub("", v).strip() for v in q}
        if not (q & (self.exact if exact else self.keys)):
            return False
        if prefix is None or not self.first:
            return True
        return self.first.startswith(prefix)


@dataclass
class Roster:
    players: dict[int, Player]
    rotation_in: dict[int, list[tuple[int, int]]]   # team_id -> [(in_time, person_id)]
    rotation_rows: list[dict]
    rotation_ok: dict[int, bool]
    index: list[dict]
    season_year: int = 0
    notes: list[str] = field(default_factory=list)
    sub_cache: dict[int, int] = field(default_factory=dict)
    sub_groups: dict[int, list[int]] = field(default_factory=dict)   # actionNumber -> actionNumbers at same team & time
    sub_names: dict[int, str] = field(default_factory=dict)          # actionNumber -> incoming name

    def add(self, team: int, pid: int, first: str = "", last: str = "") -> None:
        p = self.players.get(pid)
        if p is None:
            p = self.players[pid] = Player(pid, team)
        if first and not p.first:
            p.first = norm(first)
        if last:
            p.last = p.last or last
            p.keys |= last_keys(last)
            p.exact |= variants(last)

    def team_players(self, team: int) -> list[Player]:
        return [p for p in self.players.values() if p.team == team]


def _rotation_consistent(rows: list[dict], game_end: int) -> bool:
    """True when the sweep over the team's intervals has exactly five players on at every instant."""
    ev = []
    for r in rows:
        ev.append((r["IN_TIME_REAL"], 1))
        ev.append((r["OUT_TIME_REAL"], -1))
    ev.sort()
    cur, j = 0, 0
    while j < len(ev):
        t = ev[j][0]
        while j < len(ev) and ev[j][0] == t:
            cur += ev[j][1]
            j += 1
        if t < game_end and cur != 5:
            return False
    return cur == 0


def build_roster(actions: list[dict], rotation: dict, box: dict | None, game_end: int,
                 player_index: list[dict] | None = None, season_year: int = 0,
                 season_roster: dict | None = None) -> Roster:
    """`season_roster` maps team_id -> {person_id: (first, last)} over every game of the season, and
    catches players missing from this game's rotation file."""
    teams = (rotation["home"], rotation["away"])
    ros = Roster(players={}, rotation_in={t: [] for t in teams}, rotation_rows=rotation["rows"],
                 rotation_ok={}, index=player_index or [], season_year=season_year)
    ros.season_roster = season_roster or {}
    by_team = defaultdict(list)
    for r in rotation["rows"]:
        by_team[r["TEAM_ID"]].append(r)
        ros.add(r["TEAM_ID"], r["PERSON_ID"], r["PLAYER_FIRST"], r["PLAYER_LAST"])
        ros.rotation_in[r["TEAM_ID"]].append((int(r["IN_TIME_REAL"]), r["PERSON_ID"]))
    for t in teams:
        ros.rotation_ok[t] = _rotation_consistent(by_team[t], game_end)
        if not ros.rotation_ok[t]:
            ros.notes.append(f"rotation inconsistent for team {t}")
    if box:
        for side in ("homeTeam", "awayTeam"):
            for p in box.get(side, {}).get("players", []):
                ros.add(box[side]["teamId"], p["personId"], p.get("firstName", ""), p.get("familyName", ""))
    # Names as they appear in play-by-play: playerName is the last name, playerNameI is "F. Last".
    for a in actions:
        pid, team = a["personId"], a["teamId"]
        if pid and team and pid not in teams:
            prefix, _ = parse_name(a["playerNameI"])
            ros.add(team, pid, prefix or "", a["playerName"])
    # The outgoing name in "SUB: In FOR Out" is an alias for personId (catches renamed players).
    groups: dict[tuple[int, int], list[int]] = defaultdict(list)
    for a in actions:
        if a["actionType"] == "Substitution" and a["teamId"]:
            m = SUB_RE.match(a["description"])
            if m and a["personId"]:
                _, last = parse_name(m.group(2))
                ros.add(a["teamId"], a["personId"], "", last)
            groups[(a["teamId"], game_time(a["period"], a["clock"]))].append(a["actionNumber"])
            if m:
                ros.sub_names[a["actionNumber"]] = m.group(1)
    for members in groups.values():
        for n in members:
            ros.sub_groups[n] = members
    return ros


def resolve_incoming(ros: Roster, team: int, name: str, t: int, on_floor: set[int],
                     action_number: int | None = None) -> int | None:
    """Map the incoming name in 'SUB: In FOR Out' to a person id."""
    prefix, last = parse_name(name)
    roster = ros.team_players(team)

    def by_name(nm: str, exclude: set[int]) -> set[int]:
        pre, la = parse_name(nm)
        c = {p.pid for p in roster if p.matches(pre, la, exact=True)} - exclude
        if len(c) != 1:
            loose = {p.pid for p in roster if p.matches(pre, la, exact=False)} - exclude
            c = loose if (len(loose) == 1 or not c) else c
        if not c:   # e.g. "Yongxi": the description uses the first name
            c = {p.pid for p in roster if p.first == norm(nm)} - exclude
        return c

    # Players resolved for other substitutions at the same instant cannot be this one, unless that
    # substitution names the same player (the league sometimes logs a cancelling pair of lines).
    taken = set()
    for n in ros.sub_groups.get(action_number, []):
        if n == action_number or ros.sub_names.get(n) == name:
            continue
        if n in ros.sub_cache:
            taken.add(ros.sub_cache[n])
        elif n in ros.sub_names:
            other = by_name(ros.sub_names[n], set())
            if len(other) == 1:
                taken |= other
    cands = by_name(name, on_floor | taken)
    if not cands and by_name(name, set()) and by_name(name, set()) <= on_floor:
        ros.notes.append(f"ignored substitution {name!r} at t={t}: player already on the floor")
        return -1
    if len(cands) == 1:
        return next(iter(cands))
    timed = {pid for (tin, pid) in ros.rotation_in[team] if abs(tin - t) <= 5 and pid not in on_floor} - taken
    if len(cands) > 1:
        if len(cands & timed) == 1:
            return next(iter(cands & timed))
        ros.notes.append(f"AMBIGUOUS sub-in {name!r} for team {team} at t={t}: {sorted(cands)}")
        return None
    # No roster player matches by name: try the season-wide team roster, then the rotation entry time.
    sr = ros.season_roster.get(team, {})
    sr_c = {pid for pid, (first, lastn) in sr.items()
            if Player(pid, team, norm(first), lastn, last_keys(lastn), variants(lastn)).matches(prefix, last, exact=True)} - on_floor - taken
    if len(sr_c) == 1:
        pid = next(iter(sr_c))
        ros.add(team, pid, sr[pid][0], sr[pid][1])
        ros.notes.append(f"sub-in {name!r} at t={t} resolved via season roster -> {pid}")
        return pid
    if len(timed) == 1:
        pid = next(iter(timed))
        ros.notes.append(f"sub-in {name!r} at t={t} resolved by rotation time only -> {pid}")
        return pid
    # Last resort: the historical player index, unique last-name (+ first-name prefix) match among
    # players active in this season.
    idx = [p for p in ros.index if last in last_keys(p["PLAYER_LAST_NAME"])
           and (prefix is None or norm(p["PLAYER_FIRST_NAME"]).startswith(prefix))
           and (not ros.season_year or (int(p["FROM_YEAR"] or 0) <= ros.season_year <= int(p["TO_YEAR"] or 9999)))]
    idx = [p for p in idx if p["PERSON_ID"] not in on_floor
           and (p["PERSON_ID"] not in ros.players or ros.players[p["PERSON_ID"]].team == team)]
    if len(idx) == 1:
        pid = idx[0]["PERSON_ID"]
        ros.add(team, pid, idx[0]["PLAYER_FIRST_NAME"], idx[0]["PLAYER_LAST_NAME"])
        ros.notes.append(f"sub-in {name!r} at t={t} resolved via PlayerIndex -> {pid}")
        return pid
    ros.notes.append(f"UNRESOLVED sub-in {name!r} for team {team} at t={t} (timed {sorted(timed)})")
    return None


BENCH_FOUL = re.compile(r"Technical|Flopping|Bench|Too Many Players|Excess Timeout|Hanging")


def on_court_evidence(a: dict) -> bool:
    """Events that prove the player was on the floor (technical fouls, ejections etc. can come from the bench)."""
    typ = a["actionType"]
    if typ in ("Ejection", "Timeout", "Instant Replay", "period"):
        return False
    if typ == "Foul" and BENCH_FOUL.search(a["subType"] or ""):
        return False
    if typ == "Free Throw" and "Technical" in (a["subType"] or ""):
        return False
    return True


def infer_period_starters(actions: list[dict], ros: Roster, period: int, team: int) -> tuple[set[int], set[int]]:
    """Players of `team` who act in `period` before being substituted in (starters), and players
    whose first appearance in the period is as an incoming substitute (non-starters)."""
    starters, seen_in, first_as_in, cur_on = set(), set(), set(), set()
    for a in actions:
        if a["period"] != period:
            continue
        pid = a["personId"]
        if a["teamId"] != team or not pid or pid == team:
            continue
        if a["actionType"] == "Substitution":
            if pid not in seen_in:
                starters.add(pid)
            cur_on.discard(pid)
            m = SUB_RE.match(a["description"])
            if m:
                in_pid = ros.sub_cache.get(a["actionNumber"])
                if in_pid is None:
                    in_pid = resolve_incoming(ros, team, m.group(1), game_time(period, a["clock"]), cur_on, a["actionNumber"])
                    if in_pid is not None:
                        ros.sub_cache[a["actionNumber"]] = in_pid
                if in_pid is not None:
                    seen_in.add(in_pid)
                    if in_pid not in starters:
                        first_as_in.add(in_pid)
                    cur_on.add(in_pid)
        elif pid not in seen_in and on_court_evidence(a):
            starters.add(pid)
            cur_on.add(pid)
    return starters, first_as_in


def rotation_starters(ros: Roster, period: int, team: int) -> set[int]:
    t0 = period_start(period)
    return {r["PERSON_ID"] for r in ros.rotation_rows
            if r["TEAM_ID"] == team and r["IN_TIME_REAL"] <= t0 < r["OUT_TIME_REAL"]}


def period_starters(actions: list[dict], ros: Roster, period: int, team: int,
                    prev_end: set[int] | None) -> set[int]:
    """Five starters for `team` in `period`: play-by-play evidence first, rotation data to fill."""
    starters, first_in = infer_period_starters(actions, ros, period, team)
    s_rot = rotation_starters(ros, period, team)
    if len(starters) > 5:
        ros.notes.append(f"P{period} team {team}: {len(starters)} inferred starters {sorted(starters)}")
        return starters
    if starters - s_rot:
        ros.notes.append(f"P{period} team {team}: play-by-play starters {sorted(starters - s_rot)} absent from rotation starters {sorted(s_rot)}")
    for pool, label in ((s_rot, "rotation"), (prev_end or set(), "previous period")):
        for pid in sorted(pool - starters - first_in):
            if len(starters) == 5:
                break
            starters.add(pid)
            if label != "rotation" or not ros.rotation_ok[team]:
                ros.notes.append(f"P{period} team {team}: starter {pid} filled from {label}")
    if len(starters) != 5:
        ros.notes.append(f"P{period} team {team}: only {len(starters)} starters found {sorted(starters)}")
    return starters
