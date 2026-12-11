"""Build stints and count possessions for one game.

A stint is a maximal stretch with the same ten players on the floor. For each stint we record the
two lineups, points for each side, and each side's possessions. Rules (see config.yaml and the
milestone report):

  * A possession ends on a made field goal (or on the and-one free throw that follows it), a
    defensive rebound, a turnover, the made last free throw of a trip, or the end of a period.
    Technical, flagrant and clear-path free throws never end a possession.
  * If the ball changes hands without one of those events being recorded (for example a jump ball
    after a miss), the previous team's open possession is closed when the other team acts.
  * Substitutions made while a free-throw trip is open are deferred until the trip resolves.
  * A period break does not start a new stint when the same ten players stay on.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .clock import game_time, period_len, period_start, clock_tenths
from .lineups import SUB_RE, Roster, build_roster, period_starters, resolve_incoming

FT_RE = re.compile(r"^Free Throw(?: (Flagrant|Clear Path))? (\d) of (\d)$")

# Shot buckets for the expected-points target: attempts and makes per bucket are kept per stint and
# side, and league make rates per bucket are fitted later on training stints (process.py).
BUCKETS = ["dunk", "layup", "short2", "mid2", "long2", "three", "deep3"]
BOX_KEYS = ["FGA", "FGM", "FG3A", "FG3M", "FTA", "FTM", "TOV", "OREB", "DREB", "AST"] + \
           [f"SA_{b}" for b in BUCKETS] + [f"SM_{b}" for b in BUCKETS]


def shot_bucket(a: dict) -> str:
    v = int(a.get("shotValue") or 2)
    sub = (a.get("subType") or "").lower()
    d = a.get("shotDistance") or 0            # 0 also stands for "not recorded"
    if v == 3:
        return "deep3" if d >= 27 else "three"
    if "dunk" in sub:
        return "dunk"
    if "layup" in sub or "tip" in sub or "putback" in sub:
        return "layup"
    if d <= 0:
        return "mid2"                          # distance missing: the modal two-point jump shot
    return "short2" if d < 8 else ("mid2" if d < 17 else "long2")


def _box() -> dict:
    return dict.fromkeys(BOX_KEYS, 0)


@dataclass
class Stint:
    idx: int
    period_start: int
    t_start: int
    home: tuple[int, ...]
    away: tuple[int, ...]
    margin_start: int           # home minus away at the start, for the garbage-time flag
    clock_start: int            # tenths remaining in the period at the start
    period_end: int = 0
    t_end: int = 0
    pts_home: int = 0
    pts_away: int = 0
    poss_home: int = 0
    poss_away: int = 0
    n_events: int = 0
    period_end_poss: int = 0    # possessions closed by a period ending (both teams)
    home_box: dict = field(default_factory=_box)   # per-side counts inside the stint (process targets)
    away_box: dict = field(default_factory=_box)

    def touched(self) -> bool:
        return self.n_events > 0 or self.pts_home or self.pts_away or self.poss_home or self.poss_away


@dataclass
class GameResult:
    game_id: str
    home_team: int
    away_team: int
    stints: list[Stint]
    team_stats: dict[int, dict]          # per-team counts from play-by-play (FGA, OREB, ...)
    final: dict[str, int]                # final score from the last period-end event
    notes: list[str]
    rotation_ok: dict[int, bool]
    lineup_errors: list[str] = field(default_factory=list)


class StintBuilder:
    def __init__(self, game_id: str, actions: list[dict], rotation: dict, box: dict | None,
                 player_index: list[dict] | None = None, season_year: int = 0, season_roster: dict | None = None,
                 deadball_reb_keeps_trip: bool = True):
        self.game_id = game_id
        self.deadball_reb_keeps_trip = deadball_reb_keeps_trip
        self.actions = actions
        self.home, self.away = rotation["home"], rotation["away"]
        self.teams = (self.home, self.away)
        self.last_period = max(a["period"] for a in actions)
        self.game_end = period_start(self.last_period) + period_len(self.last_period)
        self.ros: Roster = build_roster(actions, rotation, box, self.game_end, player_index, season_year, season_roster)
        self.stats = {t: dict(FGA=0, FGM=0, FG3A=0, FG3M=0, FTA=0, FTM=0, OREB=0, TEAM_OREB=0, DREB=0, TEAM_DREB=0,
                              TOV=0, PTS=0, POSS=0, PERIOD_END_POSS=0, HEAVES=0, TRIPS=0, AND1=0, FT1_OTHER=0,
                              TECH_FTA=0, FLAG_FTA=0, EMPTY_END=0, DEADBALL_REB=0) for t in self.teams}
        self.stints: list[Stint] = []
        self.errors: list[str] = []
        # possession state
        self.ball: int | None = None
        self.open = {t: False for t in self.teams}
        self.pending_fg = None       # (team, stint) a made FG waiting to see whether an and-one follows
        self.pending_miss = None     # (team, stint, origin) a miss waiting for its rebound
        self.trip_open = False
        self.deferred: list[tuple[int, int, int]] = []
        self.on = {t: set() for t in self.teams}
        self.score = {self.home: 0, self.away: 0}
        self.started: set[int] = set()
        self.causes: dict[str, int] = {}

    # ----- helpers -------------------------------------------------------------------------
    def other(self, team: int) -> int:
        return self.away if team == self.home else self.home

    def team_of_action(self, a: dict) -> int | None:
        """Team acting; team-level events carry teamId 0 and personId equal to the team id."""
        if a["teamId"]:
            return a["teamId"]
        if a["personId"] in self.teams:
            return a["personId"]
        return None

    @property
    def cur(self) -> Stint:
        return self.stints[-1]

    def new_stint(self, period: int, t: int, clock: int) -> None:
        home, away = tuple(sorted(self.on[self.home])), tuple(sorted(self.on[self.away]))
        if self.stints:
            s = self.cur
            if s.home == home and s.away == away:
                return
            if not s.touched():            # nothing happened: overwrite instead of keeping a 0-length stint
                self.stints.pop()
            else:
                s.period_end, s.t_end = period, t
        self.stints.append(Stint(idx=len(self.stints), period_start=period, t_start=t, home=home, away=away,
                                 margin_start=self.score[self.home] - self.score[self.away], clock_start=clock))

    def end_poss(self, team: int, stint: Stint | None, by_period_end: bool = False, cause: str = "?") -> None:
        stint = stint or self.cur
        self.causes[cause] = self.causes.get(cause, 0) + 1
        if team == self.home:
            stint.poss_home += 1
        else:
            stint.poss_away += 1
        self.stats[team]["POSS"] += 1
        if by_period_end:
            stint.period_end_poss += 1
            self.stats[team]["PERIOD_END_POSS"] += 1
        self.open[team] = False
        self.ball = self.other(team)
        self.open[self.ball] = False

    def resolve_pending(self) -> None:
        """A made FG with no and-one, or a miss with no rebound recorded, ends that possession."""
        if self.pending_fg:
            team, stint = self.pending_fg
            self.pending_fg = None
            if self.open[team]:
                self.end_poss(team, stint, cause="fgm")
        if self.pending_miss:
            team, stint, origin = self.pending_miss
            self.pending_miss = None
            if self.open[team]:
                self.end_poss(team, stint, cause=f"miss_no_rebound_{origin}")

    def offense_acts(self, team: int) -> None:
        """Team `team` does something on offense: close the other side's open possession first."""
        o = self.other(team)
        if self.ball == o and self.open[o]:
            self.pending_fg = None
            self.pending_miss = None
            self.end_poss(o, None, cause="other_team_acts")
        self.ball = team
        self.open[team] = True

    def sbox(self, team: int) -> dict:
        return self.cur.home_box if team == self.home else self.cur.away_box

    def add_points(self, team: int, pts: int) -> None:
        self.score[team] += pts
        self.stats[team]["PTS"] += pts
        if team == self.home:
            self.cur.pts_home += pts
        else:
            self.cur.pts_away += pts

    def apply_sub(self, team: int, out_pid: int, in_pid: int, period: int, t: int, clock: int) -> None:
        if out_pid not in self.on[team]:
            self.errors.append(f"P{period} t={t}: {out_pid} subbed out of team {team} but not on floor {sorted(self.on[team])}")
        self.on[team].discard(out_pid)
        if in_pid in self.on[team]:
            self.errors.append(f"P{period} t={t}: {in_pid} subbed in for team {team} but already on floor")
        self.on[team].add(in_pid)
        self.new_stint(period, t, clock)

    def flush_deferred(self, period: int, t: int, clock: int) -> None:
        for team, out_pid, in_pid in self.deferred:
            self.apply_sub(team, out_pid, in_pid, period, t, clock)
        self.deferred = []

    # ----- main loop -----------------------------------------------------------------------
    def start_period(self, period: int) -> None:
        if period in self.started:
            return
        self.started.add(period)
        prev = {t: set(self.on[t]) for t in self.teams}
        for t in self.teams:
            self.on[t] = period_starters(self.actions, self.ros, period, t, prev[t] or None)
        self.ball = None
        self.open = {t: False for t in self.teams}
        self.pending_fg = self.pending_miss = None
        self.trip_open = False
        self.deferred = []
        self.new_stint(period, period_start(period), period_len(period))

    def end_period(self, period: int, a: dict) -> None:
        self.resolve_pending()
        for t in self.teams:
            if self.open[t]:
                self.end_poss(t, None, by_period_end=True, cause="period_end")
        if self.ball is not None and not self.open[self.ball]:
            self.stats[self.ball]["EMPTY_END"] += 1       # had the ball at the buzzer without an event
        self.trip_open = False
        self.flush_deferred(period, game_time(period, a["clock"]), 0)
        self.open = {t: False for t in self.teams}
        if a["scoreHome"] != "":
            sh, sa = int(a["scoreHome"]), int(a["scoreAway"])
            if (sh, sa) != (self.score[self.home], self.score[self.away]):
                self.ros.notes.append(f"score after P{period}: counted {self.score[self.home]}-{self.score[self.away]} vs play-by-play {sh}-{sa}")

    def run(self) -> GameResult:
        period = 0
        for a in self.actions:
            typ = a["actionType"]
            if a["period"] != period:
                period = a["period"]
                self.start_period(period)
            t = game_time(period, a["clock"])
            clock = clock_tenths(a["clock"])
            team = self.team_of_action(a)

            if typ == "period":
                if a["subType"] == "start":
                    self.start_period(period)
                elif a["subType"] == "end":
                    self.end_period(period, a)
                continue
            if typ == "Substitution":
                m = SUB_RE.match(a["description"])
                in_pid = self.ros.sub_cache.get(a["actionNumber"])
                if in_pid is None and m:
                    in_pid = resolve_incoming(self.ros, team, m.group(1), t, self.on[team], a["actionNumber"])
                    if in_pid is not None:
                        self.ros.sub_cache[a["actionNumber"]] = in_pid
                if in_pid is None:
                    self.errors.append(f"P{period} t={t}: unresolved substitution {a['description']!r}")
                    continue
                if in_pid == -1:          # duplicate line: the player is already on the floor
                    continue
                if self.trip_open:
                    self.deferred.append((team, a["personId"], in_pid))
                else:
                    self.apply_sub(team, a["personId"], in_pid, period, t, clock)
                continue
            if team is None or typ in ("", "Timeout", "Instant Replay", "Ejection", "Foul", "Jump Ball", "Violation"):
                continue
            # The team "rebound" logged after a missed non-final free throw is a dead ball inside the
            # trip (no live miss is pending while a trip is open), so it must not close the trip.
            # config.yaml stints.deadball_rebound_keeps_trip: false reproduces the earlier behaviour.
            deadball_reb = (self.deadball_reb_keeps_trip and typ == "Rebound" and a["teamId"] == 0
                            and self.pending_miss is None)
            if self.trip_open and typ != "Free Throw" and not deadball_reb:
                # A shot, live rebound or turnover means the trip is over even if its last free throw is missing.
                self.trip_open = False
                self.flush_deferred(period, t, clock)
            self.cur.n_events += 1
            st = self.stats[team]

            if typ == "Made Shot":
                self.resolve_pending()
                self.offense_acts(team)
                st["FGA"] += 1; st["FGM"] += 1
                b = self.sbox(team); k = shot_bucket(a)
                b["FGA"] += 1; b["FGM"] += 1; b[f"SA_{k}"] += 1; b[f"SM_{k}"] += 1
                if " AST)" in (a["description"] or ""):
                    b["AST"] += 1
                if a["shotValue"] == 3:
                    st["FG3A"] += 1; st["FG3M"] += 1
                    b["FG3A"] += 1; b["FG3M"] += 1
                self.add_points(team, int(a["shotValue"]))
                self.pending_fg = (team, self.cur)
            elif typ == "Missed Shot" or typ == "Heave":
                self.resolve_pending()
                self.offense_acts(team)
                if typ == "Heave":
                    st["HEAVES"] += 1
                else:
                    st["FGA"] += 1
                    b = self.sbox(team); b["FGA"] += 1; b[f"SA_{shot_bucket(a)}"] += 1
                    if a["shotValue"] == 3:
                        st["FG3A"] += 1; b["FG3A"] += 1
                self.pending_miss = (team, self.cur, "heave" if typ == "Heave" else "fga")
            elif typ == "Rebound":
                is_team = a["teamId"] == 0
                if self.pending_miss:
                    miss_team, stint, origin = self.pending_miss
                    self.pending_miss = None
                    if team != miss_team:
                        st["TEAM_DREB" if is_team else "DREB"] += 1
                        self.sbox(team)["DREB"] += 1
                        self.end_poss(miss_team, stint, cause=f"dreb_after_{origin}")
                    else:
                        st["TEAM_OREB" if is_team else "OREB"] += 1
                        self.sbox(team)["OREB"] += 1
                        self.causes[f"oreb_after_{origin}_{'team' if is_team else 'player'}"] = self.causes.get(f"oreb_after_{origin}_{'team' if is_team else 'player'}", 0) + 1
                        self.ball = team; self.open[team] = True
                else:
                    # Rebound without a live miss. The league logs a team "rebound" after a missed
                    # non-final free throw (1 of 2, technical, ...): a dead-ball rebound that neither
                    # ends nor continues a possession. A rebound by the other side while the ball
                    # team has an open possession is treated as a change of possession.
                    if is_team:
                        st["DEADBALL_REB"] += 1
                    elif self.ball is not None and team != self.ball and self.open[self.ball]:
                        st["DREB"] += 1; self.sbox(team)["DREB"] += 1
                        self.end_poss(self.ball, None, cause="dreb_no_pending")
                    elif self.ball == team:
                        st["OREB"] += 1; self.sbox(team)["OREB"] += 1
            elif typ == "Turnover":
                if "No Turnover" in (a["subType"] or ""):
                    continue
                self.resolve_pending()
                self.offense_acts(team)
                st["TOV"] += 1; self.sbox(team)["TOV"] += 1
                self.end_poss(team, None, cause="tov")
            elif typ == "Free Throw":
                made = not a["description"].startswith("MISS")
                st["FTA"] += 1; self.sbox(team)["FTA"] += 1
                if made:
                    st["FTM"] += 1; self.sbox(team)["FTM"] += 1
                    self.add_points(team, 1)
                sub = a["subType"] or ""
                m = FT_RE.match(sub)
                if m is None:                       # technical free throw: no possession change
                    st["TECH_FTA"] += 1
                    continue
                kind, k, n = m.group(1), int(m.group(2)), int(m.group(3))
                if kind is not None:
                    st["FLAG_FTA"] += 1
                if k == 1 and self.trip_open:            # a new trip starts while the old one never closed
                    self.trip_open = False
                    self.flush_deferred(period, t, clock)
                can_end = kind is None
                and_one = (k == n == 1 and kind is None and self.pending_fg is not None and self.pending_fg[0] == team)
                if and_one:
                    self.pending_fg = None
                    st["AND1"] += 1
                elif k == 1:
                    self.resolve_pending()
                    if kind is None:
                        st["TRIPS" if n >= 2 else "FT1_OTHER"] += 1
                self.offense_acts(team)
                if k < n:
                    self.trip_open = True
                    continue
                self.trip_open = False
                if can_end and (and_one or n >= 2):
                    if made:
                        self.end_poss(team, None, cause="ft_and1_made" if and_one else "ft_made")
                    else:
                        self.pending_miss = (team, self.cur, "ft_and1" if and_one else "ft")
                # 1-of-1 without a pending FG (away-from-play foul): the shooting team keeps the ball.
                self.flush_deferred(period, t, clock)
        # finish
        if self.stints:
            self.cur.period_end, self.cur.t_end = period, self.game_end
        final = {"home": self.score[self.home], "away": self.score[self.away]}
        self.stints = [s for s in self.stints if s.touched() or s.t_end > s.t_start]
        for i, s in enumerate(self.stints):
            s.idx = i
        res = GameResult(self.game_id, self.home, self.away, self.stints, self.stats, final,
                         self.ros.notes, self.ros.rotation_ok, self.errors)
        res.causes = self.causes
        return res


def build_game(game_id: str, actions: list[dict], rotation: dict, box: dict | None,
               player_index: list[dict] | None = None, season_year: int = 0,
               season_roster: dict | None = None, deadball_reb_keeps_trip: bool = True) -> GameResult:
    return StintBuilder(game_id, actions, rotation, box, player_index, season_year, season_roster,
                        deadball_reb_keeps_trip).run()
