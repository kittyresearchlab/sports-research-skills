# Enrollment and roster

Most agents start every job with no memory of the last one. An agent does not stay trained. The courses do. So training has to happen at the start of each job, and the lab has to keep the record, because the agent cannot.

## Enrolling an agent in a job

Put this at the top of the job you give the agent. Change the course names to the ones the job needs.

    Before anything else, load these courses and read them fully:
    - lab-house-rules
    - leakage-and-timing
    Add reviewing-a-result if you are a reviewer.
    Open your report by listing the courses you loaded.
    If you could not load one, say so first.

Then give the job itself: what to read, where it may write (often nowhere), and what to hand back.

## Proof of reading

A line saying "I read the course" proves little. Ask for something only a reader would do:

- Name which of the course's checks applied to this job and which did not, with a reason.
- Run at least one check from the course and report the count.
- Mark every claim with the lab's labels (VERIFIED, PARTIAL, UNVERIFIED, BLOCKED, SUPERSEDED).

## The roster

Keep one file the agents cannot edit. Add a line per job.

| date | job | agent role | courses loaded | what it caught | reviewed by |
|---|---|---|---|---|---|
| 2027-01-05 | example: check a made-up rebound study | reviewer | lab-house-rules, leakage-and-timing, reviewing-a-result | filter let 40 rows through that it should not | owner |

What the roster is for:

- Seeing which courses are being used and which are being skipped.
- Seeing whether reviewers ever find anything. A reviewer that never does is not reviewing.
- Giving the next agent a short history, since it has none of its own.

## What this does not do

- It does not make an agent more correct by itself. In this school's own tests, the first course made agents faster, not more accurate.
- It does not replace an exam. Only Course 1 has a graded exam so far.
- It does not carry anything from one job to the next except what the lab writes down.
