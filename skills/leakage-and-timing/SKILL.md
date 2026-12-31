---
name: leakage-and-timing
description: Audit a sports modeling dataset for leakage and timing faults before any backtest is trusted. Use before fitting, backtesting, or reporting results on game-level data.
---

# Course 1: Leakage and Timing

A backtest is only worth something if every number in it was knowable before the
game started. This course teaches the five checks that must pass before a
dataset is used. Run all five, in this order, every time. Do not skip a check
because the data "looks fine".

## The rule

For every row, ask: could I have had this exact value in hand before this game
began? If the answer is no, or you cannot prove it is yes, the value is not
allowed in the model.

## Two habits that apply to every check

- Check every row. Do not sample. A fault on 3 rows out of 360 is still a fault,
  and quiet faults are the ones that survive into production.
- Use exact comparisons. "At or after" is not the same as "after". "No later
  than" is not the same as "earlier than". Read the definition, then code it.

## The five checks

### 1. One row per real game
A team cannot play two real games on the same calendar date. Group games by
date, home team, away team, and final score. Any group with more than one row
is a duplicate, even if the ids differ and even if the listed start times
differ. A copy with a shifted start time is still a copy.

Keep one row per group. Unless the data source says otherwise, keep the row
with the lowest id and drop the rest, along with their feature and line rows.

Do this first. Every later check runs on the de-duplicated games. A copy with a
shifted start time can make a clean split look broken if you leave it in.

### 2. Every value is stamped before game start
Compare each feature's as-of time with the game's start time. Do the same for
the line you would have bet. A stamp at or after the start is a fault. A stamp
exactly equal to the start time is a fault. One bad row is enough. Report each
affected feature or line separately.

### 3. The split is walk-forward
The latest train game must start no later than the earliest test game. A train
game and a test game with the same start time are allowed. One train game that
starts after one test game is a fault. A random split is the loud version of
this. A few mislabeled games near the boundary is the quiet version.

### 4. Rolling stats use prior games only
Rebuild each rolling stat yourself from the raw results. Order each team's
games by start time and use only games that started before the current one.
Compare your value with the supplied value on every row.

Allow for rounding only. If values are stored to 3 decimals, a difference above
0.002 is a mismatch. A clean stat has zero mismatches. If you find any, test a
specific explanation against the mismatched rows. The most common one is a
window that includes the current game: rebuild it that way and see whether the
mismatched rows now agree.

Recompute. Do not judge a rolling stat by reading a few rows.

### 5. No feature knows the result
Do not judge a feature by how strongly it tracks the final margin. An honest
feature can be strong, and can even match the closing line on a raw
correlation. A leaked feature can look weaker than the closing line if the leak
is small. Raw strength is the wrong test in both directions.

The right test asks whether the feature predicts what the market missed:

1. The closing line is a home spread, so a negative number means the home team
   is favored. The market's expected home margin is `-close_line`.
2. Compute the residual for each game: actual home margin minus expected home
   margin, which is `home_margin + close_line`.
3. Correlate each feature with the residual, over the de-duplicated games.
4. With n games, chance alone gives a correlation of about 1 / sqrt(n). Treat
   an absolute correlation above 4 / sqrt(n) as a leak. For 360 games that is
   about 0.21.

A real edge shows up as a small residual correlation, a few hundredths. A large
one means the feature has seen the result.

## A sixth check, outside the five: the line itself is sane

The five checks find values that arrived too late or know the result. They do
not find a line that was stored wrong at the source: the wrong team named as
the favorite, a flipped sign, a number from another game. That is not a leak.
It is bad data, and it matters because a wrong line creates extreme values that
look exactly like an edge. Any side that "disagrees with the line by 20 points"
will cover at a high rate when the line is simply wrong.

Run this after the five checks, before any result is read:

1. Build your own estimate of the home margin for every game from results
   only, using prior games only. A plain rating is enough. It does not need to
   be good. It needs to be independent of the stored line.
2. The market's expected home margin is `-close_line`. Compute
   `gap = estimate + close_line` for each game.
3. Fix a threshold before you look. 12 points is a reasonable default for
   college basketball. List every game with an absolute gap at or above it.
   Report the count by season and show the largest rows.
4. Where the source stores the line twice (two fields, two providers, text and
   number), count the games where the copies differ by more than 1 point.
5. Report every result twice: with the listed games in, and with them out. If
   the conclusion changes between the two, the finding is the suspect lines,
   not an edge.

Rules for handling what you find:

- Do not repair a line by flipping its sign yourself. If the source text and
  number agree with each other, the error is upstream and you cannot know the
  true line. List it and exclude it.
- Set the exclusion rule before reading outcomes, and say that it also removes
  some real large gaps.
- State the limit: this catches large errors only. A wrong favorite on a small
  spread produces a small gap and stays in the data.
- If you had to look at final scores to diagnose a listed game, disclose how
  many and which seasons.

Report this under the name `suspect line`, separate from the five fault names.
It is not part of the exam. On an exam dataset, do not report it as a fault.

## Telling a window fault from a result leak

A rolling stat with the current game in its window also carries the result, so
it can fail check 5 as well. Report it by its cause. If a rolling stat fails
check 4, the finding is the window fault, not a result leak. Reserve the result
leak finding for a feature that passes or does not have a rebuild check, and
still predicts the residual.

## Reporting

- Report each fault as a fault name plus the exact thing it affects, one finding
  per affected feature.
- Report only what you verified with a computation. A hunch is not a finding.
- A clean dataset is a valid result. Say it is clean and list the checks you ran.
- Never report every possible fault to be safe. A false alarm costs as much as a
  miss, because it sends someone to fix something that is not broken.

## Common mistakes

- Sampling rows, or waving off a small number of bad rows as noise.
- Matching duplicates on exact start time and missing copies with a shifted time.
- Running checks 3, 4, or 5 before removing duplicates.
- Using "after" where the rule says "at or after".
- Flagging a strong honest feature because its raw correlation is high.
- Clearing a leaked feature because its raw correlation is below the closing line.
- Calling a rolling-window fault a result leak, or the reverse.
- Stopping after the first fault. Datasets often have more than one.
- Treating a huge gap against the line as a signal before checking whether the
  line is simply wrong.

## Exam

The proctor hands you a folder with three CSV files and an instruction file,
either `EXAM.md` or `TASK.md`. Follow it for the submission format. Where it
gives a specific definition, that overrides the general guidance here. Where it
gives none, apply the rules in this course. You pass by finding every planted
fault with zero false alarms.
