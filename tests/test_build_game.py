"""Possession, stint and lineup rules of synergy.stints.build_game on hand-built play-by-play.

Ports the milestone tests (which targeted the removed parse_game) to the rebuilt pipeline and adds
regression tests for the data fixes in reports/data_fixes.md.
"""
from synergy.stints import build_game

H, A = 1610612701, 1610612702
HOME = {101: "Adams", 102: "Baker", 103: "Clark", 104: "Davis", 105: "Evans", 106: "Foster"}
AWAY = {201: "Green", 202: "Hill", 203: "Irwin", 204: "Jones", 205: "King", 206: "Lewis"}
NAMES = {**HOME, **AWAY}
HOME5, AWAY5 = [101, 102, 103, 104, 105], [201, 202, 203, 204, 205]


def rotation(home_spans, away_spans):
    """spans: list of (person_id, in_tenths, out_tenths), in GameRotation's units."""
    rows = []
    for team, side, spans in ((H, "home", home_spans), (A, "away", away_spans)):
        for pid, t_in, t_out in spans:
            rows.append({"TEAM_ID": team, "PERSON_ID": pid, "PLAYER_FIRST": "X", "PLAYER_LAST": NAMES[pid],
                         "IN_TIME_REAL": t_in, "OUT_TIME_REAL": t_out, "side": side})
    return {"home": H, "away": A, "rows": rows}


def full(players, end=7200):
    return [(p, 0, end) for p in players]


class PBP:
    def __init__(self, period=1):
        self.actions, self.score, self.period = [], {H: 0, A: 0}, period
        self.add("period", "start", team=0, clock="PT12M00.00S", score=True)

    def add(self, typ, sub="", team=H, person=None, desc="", clock="PT06M00.00S", pts=0, score=False,
            shot_value=2, distance=5):
        if pts:
            self.score[team] += pts
            score = True
        pid = person if person is not None else ((HOME5[0] if team == H else AWAY5[0]) if team else 0)
        self.actions.append({
            "actionNumber": len(self.actions) + 1, "actionType": typ, "subType": sub,
            "period": self.period, "clock": clock, "teamId": team, "personId": pid,
            "playerName": NAMES.get(pid, ""), "playerNameI": f"X. {NAMES[pid]}" if pid in NAMES else "",
            "description": desc, "shotValue": shot_value, "shotDistance": distance,
            "scoreHome": str(self.score[H]) if score else "", "scoreAway": str(self.score[A]) if score else "",
        })
        return self

    def team_rebound(self, team, clock="PT06M00.00S"):
        """Team-level events carry teamId 0 and personId equal to the team id."""
        return self.add("Rebound", "", team=0, person=team, desc="TEAM Rebound", clock=clock)

    def sub(self, team, out_pid, in_pid, clock="PT06M00.00S"):
        return self.add("Substitution", "", team=team, person=out_pid,
                        desc=f"SUB: {NAMES[in_pid]} FOR {NAMES[out_pid]}", clock=clock)

    def ft(self, team, k, n, made=True, kind="", clock="PT06M00.00S"):
        sub = f"Free Throw{' ' + kind if kind else ''} {k} of {n}"
        return self.add("Free Throw", sub, team=team, desc=("" if made else "MISS ") + "X " + sub,
                        pts=int(made), clock=clock)

    def end(self):
        return self.add("period", "end", team=0, clock="PT00M00.00S", score=True)


def run(pbp, rot=None):
    rot = rot or rotation(full(HOME5), full(AWAY5))
    return build_game("g", pbp.actions, rot, None)


def totals(res, key):
    return sum(getattr(s, key) for s in res.stints)


# ---------------------------------------------------------------- milestone rules, ported

def test_made_fg_and_defensive_rebound_end_possessions():
    p = PBP()
    p.add("Made Shot", team=H, pts=2)                         # home poss 1 ends
    p.add("Missed Shot", team=A)
    p.add("Rebound", team=H)                                  # away poss 1 ends (DREB)
    p.add("Turnover", "Bad Pass", team=H, clock="PT00M00.00S")  # home poss 2 ends
    res = run(p.end())
    assert res.lineup_errors == []
    assert (totals(res, "poss_home"), totals(res, "poss_away")) == (2, 1)
    assert res.final == {"home": 2, "away": 0}


def test_team_offensive_rebound_continues_possession():
    p = PBP()
    p.add("Missed Shot", team=H)
    p.team_rebound(H)                                         # live team OREB after a missed FG
    p.add("Made Shot", team=H, pts=2)
    res = run(p.end())
    assert totals(res, "poss_home") == 1
    assert res.team_stats[H]["TEAM_OREB"] == 1
    assert res.team_stats[H]["DEADBALL_REB"] == 0


def test_and_one_is_one_possession():
    p = PBP()
    p.add("Made Shot", team=H, pts=2)
    p.add("Foul", "Shooting", team=A)
    p.ft(H, 1, 1)
    p.add("Made Shot", team=A, pts=2, clock="PT00M00.00S")
    res = run(p.end())
    assert totals(res, "poss_home") == 1
    assert totals(res, "pts_home") == 3
    assert res.team_stats[H]["AND1"] == 1


def test_technical_free_throw_does_not_end_possession():
    p = PBP()
    p.add("Foul", "Technical", team=A)
    p.add("Free Throw", "Free Throw Technical", team=H, desc="X Free Throw Technical", pts=1)
    p.add("Made Shot", team=H, pts=2, clock="PT00M00.00S")
    res = run(p.end())
    assert totals(res, "poss_home") == 1
    assert res.team_stats[H]["TECH_FTA"] == 1


def test_sub_between_free_throws_credits_trip_to_foul_lineup():
    rot = rotation(full(HOME5[:4]) + [(105, 0, 3600), (106, 3600, 7200)], full(AWAY5))
    p = PBP()
    p.add("Foul", "Shooting", team=A)
    p.ft(H, 1, 2)
    p.sub(H, 105, 106)
    p.ft(H, 2, 2)
    p.add("Made Shot", team=A, pts=2, clock="PT05M00.00S")
    res = run(p.end(), rot)
    assert res.lineup_errors == []
    assert len(res.stints) == 2
    first, second = res.stints
    assert 105 in first.home and 106 in second.home
    assert (first.pts_home, first.poss_home) == (2, 1)       # whole trip -> foul lineup
    assert (second.pts_away, second.poss_away) == (2, 1)


def test_same_lineup_across_period_break_is_one_stint():
    rot = rotation(full(HOME5, 14400), full(AWAY5, 14400))
    p = PBP()
    p.add("Made Shot", team=H, pts=2, clock="PT00M00.00S")
    p.end()
    p.period = 2
    p.add("period", "start", team=0, clock="PT12M00.00S", score=True)
    p.add("Made Shot", team=A, pts=2, clock="PT00M00.00S")
    p.end()
    res = run(p, rot)
    assert len(res.stints) == 1
    assert (res.stints[0].poss_home, res.stints[0].poss_away) == (1, 1)


# ---------------------------------------------------------------- regression tests, data_fixes.md

def test_deadball_team_rebound_after_missed_first_ft_is_not_a_rebound():
    """Fix 1: the league logs a team 'rebound' after a missed non-final free throw."""
    p = PBP()
    p.add("Foul", "Shooting", team=A)
    p.ft(H, 1, 2, made=False)
    p.team_rebound(H)
    p.ft(H, 2, 2)
    res = run(p.end())
    st = res.team_stats[H]
    assert (st["DEADBALL_REB"], st["TEAM_OREB"], st["OREB"]) == (1, 0, 0)
    assert totals(res, "poss_home") == 1
    assert totals(res, "poss_away") == 0


def test_sub_after_deadball_rebound_mid_trip_still_waits_for_trip():
    """Miss 1 of 2 -> dead-ball team rebound -> sub -> 2 of 2: the trip belongs to the foul lineup.

    The dead-ball rebound is part of the trip; it must not close the trip early and let the sub in
    before the second free throw (about 1.7 trips per game follow this pattern).
    """
    rot = rotation(full(HOME5[:4]) + [(105, 0, 3600), (106, 3600, 7200)], full(AWAY5))
    p = PBP()
    p.add("Foul", "Shooting", team=A)
    p.ft(H, 1, 2, made=False)
    p.team_rebound(H)
    p.sub(H, 105, 106)
    p.ft(H, 2, 2)
    p.add("Made Shot", team=A, pts=2, clock="PT05M00.00S")
    res = run(p.end(), rot)
    assert res.lineup_errors == []
    first, second = res.stints
    assert 105 in first.home and 106 in second.home
    assert (first.pts_home, first.poss_home) == (1, 1)
    assert (second.pts_home, second.poss_home) == (0, 0)


def test_deadball_rebound_switch_off_reproduces_old_behaviour():
    rot = rotation(full(HOME5[:4]) + [(105, 0, 3600), (106, 3600, 7200)], full(AWAY5))
    p = PBP()
    p.add("Foul", "Shooting", team=A)
    p.ft(H, 1, 2, made=False)
    p.team_rebound(H)
    p.sub(H, 105, 106)
    p.ft(H, 2, 2)
    p.add("Made Shot", team=A, pts=2, clock="PT05M00.00S")
    res = build_game("g", p.end().actions, rot, None, deadball_reb_keeps_trip=False)
    first, second = res.stints
    assert (first.pts_home, first.poss_home) == (0, 0)
    assert (second.pts_home, second.poss_home) == (1, 1)


def test_team_turnover_with_team_id_zero_is_counted():
    """Fix 8: shot-clock violations etc. carry teamId 0 and personId = team id."""
    p = PBP()
    p.add("Turnover", "Shot Clock", team=0, person=A)
    p.add("Made Shot", team=H, pts=2, clock="PT00M00.00S")
    res = run(p.end())
    assert res.team_stats[A]["TOV"] == 1
    assert (totals(res, "poss_home"), totals(res, "poss_away")) == (1, 1)


def test_heave_is_not_a_field_goal_attempt():
    """Fix 9: 2025-26 'Heave' events end a possession but do not count in FGA."""
    p = PBP()
    p.add("Heave", "", team=H, clock="PT00M00.00S", shot_value=3, distance=60)
    res = run(p.end())
    st = res.team_stats[H]
    assert (st["FGA"], st["HEAVES"]) == (0, 1)
    assert totals(res, "poss_home") == 1


def test_starters_come_from_play_by_play_when_rotation_is_wrong():
    """Fix 2: rotation lists 106 as a starter, but 105 acts first and is subbed out for 106."""
    rot = rotation(full(HOME5[:4]) + [(106, 0, 7200)], full(AWAY5))
    p = PBP()
    p.add("Made Shot", team=H, person=105, pts=2, clock="PT11M00.00S")
    p.sub(H, 105, 106, clock="PT10M00.00S")
    p.add("Made Shot", team=A, pts=2, clock="PT00M00.00S")
    res = run(p.end(), rot)
    assert res.lineup_errors == []
    assert 105 in res.stints[0].home and 106 not in res.stints[0].home
    assert 106 in res.stints[-1].home


def test_unclosed_trip_closes_on_next_live_event():
    """Fix 6: a trip whose final free throw is missing must not hold substitutions to period end."""
    rot = rotation(full(HOME5[:4]) + [(105, 0, 3600), (106, 3600, 7200)], full(AWAY5))
    p = PBP()
    p.add("Foul", "Shooting", team=A, clock="PT07M00.00S")
    p.ft(H, 1, 2, clock="PT07M00.00S")                        # 2 of 2 never logged
    p.add("Made Shot", team=A, pts=2, clock="PT06M30.00S")
    p.sub(H, 105, 106, clock="PT06M00.00S")
    p.add("Made Shot", team=H, pts=2, clock="PT00M00.00S")
    res = run(p.end(), rot)
    assert 106 in res.stints[-1].home
    assert res.stints[-1].pts_home == 2
