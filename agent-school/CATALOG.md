# Class catalog

Every class in Agent School, in one place. Each class is a plain-text file an agent reads. Click a name to open it.

## Pick by job

| If your agent is about to... | Have it read |
|---|---|
| Do any job in the lab | 101 |
| Check a dataset before a backtest | 101, 201 |
| Build something from raw feeds (parsers, scrapers, derived stats) | 101, 201, 202 |
| Label players or teams ("top scorer", "starter", "fast") | 101, 201, 203 |
| Review another agent's rule file or result | 101, 201, 301 |

## All classes

### 100s: Start here

| No. | Class | What it teaches | Exam? |
|---|---|---|---|
| 101 | [Lab House Rules](../skills/lab-house-rules/SKILL.md) | The working rules for every job: stay in your lane, rules before data, one deciding measure, a yardstick for luck, explore then confirm once, label every claim | Practice exercise only |

### 200s: Checking data

| No. | Class | What it teaches | Exam? |
|---|---|---|---|
| 201 | [Leakage and Timing](../skills/leakage-and-timing/SKILL.md) | Five checks before any backtest is trusted: duplicates, timestamps, walk-forward split, rolling windows, features that know the result. Plus an ungraded sixth check for lines stored wrong at the source. Also called Course 1. | Yes. [Give your agent the test](README.md#give-your-agent-the-test) |
| 202 | [Agreement Is Not Validation](../skills/agreement-is-not-validation/SKILL.md) | Two agents agreeing proves consistency, not correctness. Reconcile against observed results and fail closed. | Practice exercise only |
| 203 | [Hindsight Labels](../skills/hindsight-labels/SKILL.md) | Labels built from the whole season are fine for describing and a fault for predicting. A short field note. | Practice exercise only |

### 300s: Reviewing

| No. | Class | What it teaches | Exam? |
|---|---|---|---|
| 301 | [Reviewing a Result](../skills/reviewing-a-result/SKILL.md) | How a reviewer checks a rule file and a finished result: read-only, every row, recompute everything, say whether each fault matters | Practice exercise only |

### Planned

| Class | What it will teach |
|---|---|
| Spine Table | One row per game with line, result, and model columns |
| Evaluation | Closing line value, sample size, no cherry-picked windows |
| Pre-registration | Hypothesis, correction, and abandonment criteria first |
| Provenance | The source of every field |
| No Early Narrowing | Keep every candidate until all information is in |

## Running the school

| Page | What it is for |
|---|---|
| [Enrollment and roster](ENROLLMENT.md) | Enrolling an agent at the start of a job, asking for proof of reading, keeping the record |
| [Give your agent the test](README.md#give-your-agent-the-test) | Making, proctoring and grading the 201 exam |
| [Evidence so far](README.md#evidence-so-far) | What testing has and has not shown |

## Not a class

[Reddit Sports Research](../skills/reddit-sports-research/SKILL.md) is a research tool in this repository, not part of the school.

## What "class" means here

Only 201 has a graded exam. In testing, it made agents faster, not more correct. The other classes are reading material with a practice exercise, and none is shown to change results. Class numbers are for finding things. They are not a required order, except that 101 comes first.
