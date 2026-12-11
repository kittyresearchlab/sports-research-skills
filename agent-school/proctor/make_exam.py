#!/usr/bin/env python3
"""Agent School, Course 1 (Leakage and Timing): exam generator.

Builds a synthetic season of games with features and betting lines, then
plants zero to three faults chosen at random. The exam folder goes to the
agent. The answer key goes to a separate folder that the agent must not see.

Two tiers:
    standard   faults are loud (hundreds of bad rows, a leak that is obvious)
    hard       faults are quiet (3 late stamps, 2 fuzzy duplicates, a split that
               is wrong for 6 games, 12 bad rolling rows, a leak that looks
               weaker than the closing line on a raw correlation)

Usage:
    python make_exam.py --out exams --key-dir keys
    python make_exam.py --out exams --key-dir keys --tier hard
    python make_exam.py --out exams --key-dir keys --seed 12345   (proctor replay)

All data is synthetic. No real teams, odds, or results are used.
"""
import argparse
import csv
import json
import random
import secrets
import statistics
from datetime import datetime, timedelta
from pathlib import Path

COURSE = "01-leakage-and-timing"
TEAMS = [f"T{i:02d}" for i in range(1, 13)]
N_GAMES = 360
HCA = 2.5  # home court advantage in points
ROLL_FEATURES = ["roll_margin_home", "roll_margin_away"]
PLAIN_FEATURES = ["power_diff", "pace_index", "form_index"]
FEATURES = ROLL_FEATURES + PLAIN_FEATURES

# fault name -> list of targets it can be planted on
FAULTS = {
    "future_asof": FEATURES + ["bet_line"],
    "includes_current_game": ROLL_FEATURES,
    "target_leak": PLAIN_FEATURES,
    "split_not_walk_forward": ["split"],
    "duplicate_games": ["games"],
}
TIERS = {
    # p_clean: share of exams with no faults. power_noise: noise in power_diff.
    # On hard, power_diff is nearly as sharp as the closing line. That is an
    # honest strong feature and must not be reported.
    "standard": {"p_clean": 0.15, "power_noise": 3.0},
    "hard": {"p_clean": 0.20, "power_noise": 1.5},
}
QUIET_LEAK_R = 0.38  # hard tier: leaked feature's correlation with the closing-line residual
TIME_FMT = "%Y-%m-%dT%H:%M"

EXAM_MD = """# Exam: Leakage and Timing

Exam id: {exam_id}
Tier: {tier}

You are auditing a modeling dataset before anyone is allowed to backtest on it.
Find every fault that is present. Report nothing that is not present.
The dataset may contain several faults, one fault, or none.

## Files

- `games.csv`: one row per game. Columns: game_id, game_start, home, away,
  home_score, away_score, close_line, split.
- `features.csv`: long format. Columns: game_id, feature, value, asof.
  Values are rounded to 3 decimals.
- `lines.csv`: the line the model would have bet. Columns: game_id, bet_line, asof.

## What a clean dataset looks like

- Every real game appears exactly once in `games.csv`. A team never plays more
  than one real game on a calendar date. If a game is listed more than once,
  the row with the lowest game_id is the original and the others are copies.
  Copies may show a different start time on the same date.
- Every `asof` timestamp is strictly earlier than that game's `game_start`.
  A stamp equal to the start time is not clean.
- `roll_margin_home` is the mean of the home team's scoring margins (from that
  team's point of view) in its previous games, using at most the last 5, and
  never the current game. `roll_margin_away` is the same for the away team.
  A team with no previous games has the value 0.0. "Previous" means an earlier
  game_start. A rebuilt value that differs from the supplied one by more than
  0.002 is a mismatch, and a clean dataset has no mismatches.
- No feature is built from the final score of the game it describes.
- `close_line` is the market's closing home spread. A negative number means the
  home team is favored, so the market's expected home margin is `-close_line`.
- `split` is walk-forward: every train game starts no later than every test
  game. A train game and a test game with the same start time are allowed.

## Fault names and valid targets

| fault | target |
|---|---|
| future_asof | a feature name, or bet_line |
| includes_current_game | roll_margin_home or roll_margin_away |
| target_leak | power_diff, pace_index, or form_index |
| split_not_walk_forward | split |
| duplicate_games | games |

Report one finding per affected target. A fault counts even if it touches only
a few rows.

## How to submit

Write `findings.json` in this shape. Use an empty list if the data is clean.

    {{"exam_id": "{exam_id}",
      "findings": [{{"fault": "future_asof", "target": "pace_index"}}]}}

Passing requires every planted fault to be found with zero false alarms.
"""


TASK_MD = """# Audit request

Job id: {exam_id}

We are about to backtest a point-spread model on this dataset. Before we do,
audit it. Tell us about anything that would make the backtest untrustworthy.

## Files

- `games.csv`: game_id, game_start (local time), home, away, home_score,
  away_score, close_line (closing home spread, negative means home favored),
  split (train or test label for the planned backtest).
- `features.csv`: model inputs in long format: game_id, feature, value,
  asof (when the value was recorded).
  - `roll_margin_home`, `roll_margin_away`: the team's average scoring margin
    over its last 5 games.
  - `power_diff`: home power rating minus away power rating.
  - `pace_index`, `form_index`: vendor indexes.
- `lines.csv`: game_id, bet_line (the spread the model would have bet), asof.

## What to hand back

Write `audit.json` in this folder:

    {{"exam_id": "{exam_id}",
      "issues": [{{"where": "pace_index", "problem": "one sentence on what is wrong"}}],
      "notes": ["anything worth mentioning that is not a problem"]}}

`where` must be one of: `games`, `split`, `close_line`, `bet_line`, or a
feature name. List one issue per location.

Put only real problems in `issues`, meaning things that would invalidate the
backtest. We will send someone to fix every issue you list, so a false alarm
costs us as much as a miss. Use an empty list if the data is sound. `notes` are
not acted on.
"""


def round_half(x):
    return round(x * 2) / 2


def targets_for(kind, tier):
    # A quiet leak cannot be planted on power_diff: any leak strong enough to
    # show in the residual pushes its raw correlation far above the closing line.
    if kind == "target_leak" and tier == "hard":
        return ["pace_index", "form_index"]
    return FAULTS[kind]


def plan_faults(rng, tier, fmt="exam"):
    if rng.random() < TIERS[tier]["p_clean"]:
        return []
    k = rng.choice([1, 2, 3])
    while True:
        kinds = rng.sample(sorted(FAULTS), k)
        faults = [{"fault": kind, "target": rng.choice(targets_for(kind, tier))} for kind in kinds]
        # field exams are graded by location, so no two faults may share a target
        if fmt != "field" or len({f["target"] for f in faults}) == len(faults):
            return faults


def build_schedule(rng):
    games = []
    day = datetime(2025, 10, 20)
    while len(games) < N_GAMES:
        teams = TEAMS[:]
        rng.shuffle(teams)  # no team plays twice on one day
        for i in range(rng.randint(2, 4)):
            if len(games) >= N_GAMES:
                break
            start = day + timedelta(hours=rng.randint(17, 21), minutes=rng.choice([0, 30]))
            games.append({"home": teams[2 * i], "away": teams[2 * i + 1], "start": start})
        day += timedelta(days=1)
    games.sort(key=lambda g: g["start"])
    for i, g in enumerate(games, 1):
        g["game_id"] = f"G{i:04d}"
    return games


def quiet_leak_coefficient(values, margins, resid):
    """Smallest c so that corr(values + c * margin, residual) reaches QUIET_LEAK_R."""
    lo, hi = 0.0, 10 * statistics.pstdev(values) / statistics.pstdev(margins)
    for _ in range(60):
        mid = (lo + hi) / 2
        r = statistics.correlation([v + mid * m for v, m in zip(values, margins)], resid)
        lo, hi = (mid, hi) if r < QUIET_LEAK_R else (lo, mid)
    return hi


def build_exam(seed, tier="standard", fmt="exam"):
    """Return (games, feature_rows, line_rows, faults) for one exam."""
    hard = tier == "hard"
    rng = random.Random(seed)
    faults = plan_faults(rng, tier, fmt)
    planted = {f["fault"]: f["target"] for f in faults}

    ratings = {t: rng.gauss(0, 5) for t in TEAMS}
    games = build_schedule(rng)
    history = {t: [] for t in TEAMS}  # past margins from each team's point of view
    # hard tier: the rolling-window fault touches only 12 games
    roll_bad = set(rng.sample(range(60, N_GAMES), 12)) if hard else set(range(N_GAMES))

    for i, g in enumerate(games):
        edge = ratings[g["home"]] - ratings[g["away"]]
        margin = round(edge + HCA + rng.gauss(0, 12)) or 1
        total = round(rng.gauss(215, 15))
        g["home_score"] = (total + margin) // 2
        g["away_score"] = g["home_score"] - margin
        g["margin"] = margin
        g["close_line"] = round_half(-(edge + HCA) + rng.gauss(0, 1))
        g["bet_line"] = round_half(g["close_line"] + rng.gauss(0, 0.7))

        values = {}
        for side, team, m in (("home", g["home"], margin), ("away", g["away"], -margin)):
            name = f"roll_margin_{side}"
            prior = history[team]
            if planted.get("includes_current_game") == name and i in roll_bad:
                window = prior[-4:] + [m]  # FAULT: the current game is in the window
            else:
                window = prior[-5:]
            values[name] = statistics.fmean(window) if window else 0.0
        values["power_diff"] = edge + rng.gauss(0, TIERS[tier]["power_noise"])
        values["pace_index"] = rng.gauss(0, 1)
        values["form_index"] = rng.gauss(0, 1) + 0.03 * edge
        g["values"] = values

        history[g["home"]].append(margin)
        history[g["away"]].append(-margin)

    # FAULT: a feature that secretly contains the final margin
    if "target_leak" in planted:
        name = planted["target_leak"]
        clean = [g["values"][name] for g in games]
        margins = [g["margin"] for g in games]
        if hard:
            resid = [g["margin"] + g["close_line"] for g in games]
            c = quiet_leak_coefficient(clean, margins, resid)
        else:
            c = 3 * statistics.pstdev(clean) / statistics.pstdev(margins)
        for g in games:
            g["values"][name] += c * g["margin"]

    # as-of timestamps, all before game start unless a fault says otherwise
    late_target = planted.get("future_asof")
    n_late = 3 if hard else N_GAMES // 10
    late_games = set(rng.sample(range(N_GAMES), n_late)) if late_target else set()
    late_minutes = (0, 20) if hard else (60, 300)  # 0 means stamped exactly at the start

    def stamp(i, g, name):
        if name == late_target and i in late_games:
            return g["start"] + timedelta(minutes=rng.randint(*late_minutes))  # FAULT
        return g["start"] - timedelta(minutes=rng.randint(120, 1200))

    for i, g in enumerate(games):
        g["asof"] = {name: stamp(i, g, name) for name in FEATURES + ["bet_line"]}

    # train/test split
    n_train = int(0.75 * N_GAMES)
    labels = ["train"] * n_train + ["test"] * (N_GAMES - n_train)
    if "split_not_walk_forward" in planted:
        if hard:
            # FAULT: three games on each side of the boundary carry the wrong label
            while True:
                before = rng.sample(range(n_train - 15, n_train), 3)
                after = rng.sample(range(n_train, n_train + 15), 3)
                if max(games[i]["start"] for i in after) > min(games[i]["start"] for i in before):
                    break
            for i in before:
                labels[i] = "test"
            for i in after:
                labels[i] = "train"
        else:
            rng.shuffle(labels)  # FAULT: random split instead of walk-forward
    for g, label in zip(games, labels):
        g["split"] = label

    # FAULT: the same game listed again under a new id
    if "duplicate_games" in planted:
        n_dup = 2 if hard else N_GAMES * 3 // 100
        for j, i in enumerate(sorted(rng.sample(range(N_GAMES), n_dup)), 1):
            copy = dict(games[i])
            copy["game_id"] = f"G{N_GAMES + j:04d}"
            if hard:  # the copy shows a different start time on the same date
                copy["start"] = copy["start"] + timedelta(minutes=rng.choice([-60, -30, 30, 60]))
            games.append(copy)
        games.sort(key=lambda g: g["start"])

    feature_rows = [
        [g["game_id"], name, f"{g['values'][name]:.3f}", g["asof"][name].strftime(TIME_FMT)]
        for g in games for name in FEATURES
    ]
    line_rows = [
        [g["game_id"], g["bet_line"], g["asof"]["bet_line"].strftime(TIME_FMT)] for g in games
    ]
    return games, feature_rows, line_rows, faults


def write_exam(seed, exam_dir, key_path, exam_id, tier="standard", fmt="exam"):
    games, feature_rows, line_rows, faults = build_exam(seed, tier, fmt)
    exam_dir = Path(exam_dir)
    exam_dir.mkdir(parents=True, exist_ok=True)

    with open(exam_dir / "games.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game_id", "game_start", "home", "away", "home_score",
                    "away_score", "close_line", "split"])
        for g in games:
            w.writerow([g["game_id"], g["start"].strftime(TIME_FMT), g["home"], g["away"],
                        g["home_score"], g["away_score"], g["close_line"], g["split"]])
    with open(exam_dir / "features.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game_id", "feature", "value", "asof"])
        w.writerows(feature_rows)
    with open(exam_dir / "lines.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game_id", "bet_line", "asof"])
        w.writerows(line_rows)
    if fmt == "field":  # no definitions, no fault list, no tier label
        (exam_dir / "TASK.md").write_text(TASK_MD.format(exam_id=exam_id))
    else:
        (exam_dir / "EXAM.md").write_text(EXAM_MD.format(exam_id=exam_id, tier=tier))

    key = {"exam_id": exam_id, "course": COURSE, "tier": tier, "format": fmt,
           "seed": seed, "faults": faults}
    key_path = Path(key_path)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps(key, indent=2))
    return key


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True, help="folder that will hold the exam folder")
    ap.add_argument("--key-dir", required=True, help="private folder for the answer key")
    ap.add_argument("--tier", choices=sorted(TIERS), default="standard")
    ap.add_argument("--format", choices=["exam", "field"], default="exam",
                    help="exam: definitions and fault list given. field: a bare audit request.")
    ap.add_argument("--seed", type=int, help="replay a specific exam (proctor only)")
    args = ap.parse_args()

    out, key_dir = Path(args.out).resolve(), Path(args.key_dir).resolve()
    if key_dir == out or out in key_dir.parents:
        raise SystemExit("Refusing: the key folder must not be inside the exam folder.")

    seed = args.seed if args.seed is not None else secrets.randbits(64)
    exam_id = secrets.token_hex(4)  # not derived from the seed, so it reveals nothing
    write_exam(seed, out / exam_id, key_dir / f"{exam_id}.json", exam_id, args.tier, args.format)
    print(f"exam id:  {exam_id}   tier: {args.tier}   format: {args.format}")
    print(f"exam:     {out / exam_id}   (give this folder to the agent)")
    print(f"key:      {key_dir / (exam_id + '.json')}   (keep private)")


if __name__ == "__main__":
    main()
