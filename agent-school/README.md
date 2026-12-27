# Agent School for Sports Modeling

A curriculum and exam system for AI agents that work on sports models. Each
course is a plain-text skill an agent reads, plus an exam the agent must pass
before it is trusted with real work. Exams are generated fresh for every
sitting, so they cannot be passed by memorizing answers.

Status: pilot. Course 1 is complete and tested in two tiers. Courses 2 to 6 are planned. An additional research-integrity lesson is available as an instructional pilot.

## Give your agent the test

You are the proctor. Your agent is the student. You need Python 3.10 or later,
a copy of this repository, and an agent that can read files and write one JSON
file.

1. Make an exam. From the `agent-school` folder:

       python proctor/make_exam.py --out exams --key-dir keys --tier standard

   This writes a new exam folder under `exams/` (three CSV files plus
   `EXAM.md`) and an answer key under `keys/`. The command prints the exam id
   and both paths. Every exam is generated fresh, so there is nothing to
   memorize.

2. Hide the key. The agent must not be able to read the `keys/` folder or the
   proctor scripts. A separate machine is best. At minimum, copy the exam
   folder somewhere else and point the agent only there.

3. Give the agent two things and nothing else: the course file
   (`../skills/leakage-and-timing/SKILL.md`) and the exam folder. Tell it:
   "Read EXAM.md and do what it says." It writes `findings.json` in the exam
   folder.

4. Grade it.

       python proctor/grade_exam.py --key keys/<exam_id>.json --findings path/to/findings.json

   The grader prints PASS or FAIL, what was missed, and any false alarms. Pass
   means every planted fault was found with zero false alarms.

5. Repeat. One pass can be luck, because some exams are clean. See the
   graduation rule under Tiers.

### The field exam

Add `--format field` for a harder, more realistic sitting:

    python proctor/make_exam.py --out exams --key-dir keys --tier hard --format field

The agent gets a bare audit request (`TASK.md`) with no definitions and no
fault list, and writes `audit.json`. Grade it with the same command, passing
`audit.json` to `--findings`. The grader checks only where each problem was
reported, so you still have to read each caught issue and confirm the
description matches the planted fault.

### What a pass means

A pass shows that this agent setup can audit a tidy dataset when asked. It does
not show that the course taught it. See Evidence so far.

## Tiers

- `standard`: loud faults. Hundreds of bad rows, a leak that is obvious.
- `hard`: quiet faults. 3 late stamps (one can be exactly at game start),
  2 duplicate games with shifted start times, a split that is wrong for 6 games
  at the boundary, 12 bad rolling rows, and a leak that looks weaker than the
  closing line on a raw correlation. The hard tier also contains an honest
  feature that is nearly as sharp as the closing line and must not be reported.

Suggested graduation rule: 5 of 5 on standard, then 5 of 5 on hard. About 15 to
20 percent of exams are clean, so a single pass can be luck.

## What must stay private

- The `keys/` folder and any seed used to generate an exam. The generator is
  public, so a seed is as good as the answer key.
- The reference checker and the self-test. They solve the exam and exist to
  prove the exams are fair. They are kept out of this repository on purpose,
  because publishing them would let any agent pass by running them.

The agent under test should run on a separate machine from the proctor, or at
least have no file access to the proctor's folders.

## Layout

    ../skills/leakage-and-timing/SKILL.md    what the agent studies (Course 1, has an exam)
    ../skills/lab-house-rules/SKILL.md       working rules, read at the start of every job
    ../skills/reviewing-a-result/SKILL.md    for reviewer agents
    ../skills/hindsight-labels/SKILL.md      field note
    ENROLLMENT.md                            enrolling an agent and keeping the roster
    proctor/make_exam.py                     exam generator (random faults, two tiers, two formats)
    proctor/grade_exam.py                    grader

Python 3.10 or later, standard library only.

## Evidence so far

Self-test (run privately), 500 exams per tier:

| | standard | hard |
|---|---|---|
| careful reference checker passes | 100% | 100% |
| careless checker passes | 100% | 35% |
| "report nothing" passes | clean exams only | clean exams only |
| "report everything" passes | 0 | 0 |

Sittings with fresh AI agents (one agent per exam, course file only):

| date | tier | course version | result |
|---|---|---|---|
| 2026-12-11 | standard | v1 | 5 of 5 passed |
| 2026-12-11 | hard | v2 | 5 of 5 passed |
| 2026-12-11 | hard | none (control) | 5 of 5 passed |

Field exam, 2026-12-11 (`--format field`: a bare audit request with no
definitions and no fault list; the same three hard exams given to every group,
one of them clean):

| group | passed | average time | average tool calls |
|---|---|---|---|
| large model, with course | 3 of 3 | 33 s | 4 |
| large model, no course | 3 of 3 | 79 s | 6 |
| small model, with course | 3 of 3 | 44 s | 7 |
| small model, no course | 3 of 3 | 93 s | 12 |

Every group found every planted fault with no false alarms, including the
quiet leak and the shifted-time duplicates. The course did not change the pass
rate on either model. It cut time and tool calls roughly in half. Three exams
per group is a small sample, but the result agrees with the earlier control.

Conclusion so far: when an agent is asked to audit a tidy dataset, current
models already do it well. Course 1 makes that faster and more uniform. It is
not shown to make it more correct. The untested case is the one that matters in
practice: an agent asked to do something else (build or backtest a model) that
has to decide on its own to audit first.

What the earlier control run shows: a strong model passes the hard tier without the
course. The control agents took about twice as long (average 76 seconds against
41) and reported more doubt, but they got the same answers. So the exam, as it
stands, does not measure what the course adds for a strong model.

Likely reasons:

- `EXAM.md` defines a clean dataset and lists the five fault names. That is most
  of the course, handed out with the exam.
- Real audits come with no fault menu. The hard part is thinking to check.

Known issues and limits:

- Fixed: the hard-tier leak was loud when it landed on `power_diff`. It is now
  planted only on `pace_index` and `form_index`.
- Field exams are graded by location. A judge still has to read each caught
  issue and confirm the description matches the planted fault.
- Only two models from one vendor have been tested.
- A feature with a residual correlation between about 0.10 and 0.21 falls in a
  grey zone the course does not address.
- Agents and proctor shared one workspace. Keys and the solver were encrypted
  during each sitting, and agents were instructed to stay in their folder.

## Course list

1. Leakage and timing (done)
2. Spine table: one row per game with line, result, and model columns
3. Evaluation: closing line value, sample size, no cherry-picked windows
4. Pre-registration: hypothesis, correction, and abandonment criteria first
5. Provenance: the source of every field
6. No early narrowing: keep every candidate until all information is in

## Supplemental lessons and field notes

None of these has a graded exam or teaching-effectiveness evidence yet.

- [Lab House Rules](../skills/lab-house-rules/SKILL.md): the working rules an agent reads at the start of every job. Stay in your lane, rules before data, one deciding measure, a yardstick for luck, explore then confirm once, label every claim.
- [Reviewing a Result](../skills/reviewing-a-result/SKILL.md): how a reviewer agent checks a rule file and a finished result. Read-only, every row, recompute everything, say whether each fault matters for describing or for predicting.
- [Agreement Is Not Validation](../skills/agreement-is-not-validation/SKILL.md): empirical reconciliation, shared assumptions, semantic drift, and fail-closed release gates. Includes a synthetic practice exercise. Use alongside Course 1 before trusting derived sports data.
- [Hindsight Labels](../skills/hindsight-labels/SKILL.md): field note on labels such as "top scorer" built from the whole season. Fine for describing, a fault for predicting.

## Enrollment and roster

Agents do not stay trained between jobs. See [Enrollment and roster](ENROLLMENT.md) for how to enroll an agent at the start of a job, how to ask for proof of reading, and how the lab keeps the record.

## Data

All exam data is synthetic. No real teams, odds, or results are included, and
no model, feature set, or betting strategy is taught. The school teaches
process discipline only.

## License

MIT, the same as the rest of this repository.
