# Writing grader v2: release summary (draft, 23 Nov 2026)

**Proposal:** release the frozen Writing grader v2 as a **labelled estimate** with the limitations below. It did not
meet every check we set before testing.

## What was tested

- **The grader:** Writing grader v2, frozen on 23 Nov 2026 and unchanged since. It is v1 plus one rule: a Task 1
  answer of 90 words or fewer, or a Task 2 answer of 150 or fewer, gets at most Band 4 for Task Achievement / Task
  Response. An answer within 10% of the minimum is not marked down for length. Claude Opus 5.5, Claude Code
  2.1.322.
- **The test (Batch 2):** 19 real student essays from our school (10 Task 1, 9 Task 2), each marked blind by one
  teacher, never used while building v2. Each essay was graded twice by v2, in separate sessions. Run once only.
- **Also seen:** Batch 1 (19 more student essays, used to design the v2 rule, so not an independent test) and the
  54-essay practice set (Cambridge and school essays).

## What was tried

v1 failed the Batch 1 checks (weak essays about +0.7 band). A diagnosis found no minimum-length rule; adding one
gave v2. A second rule for the other criteria was tried and rejected because it made marking less consistent (it
also slightly lowered strong essays).

## Checks set before testing, and the result

Set on 20 Nov 2026, before any results (commit 124e838): agreement (QWK) at least 0.70; average difference
(standardised) no more than 0.15, overall and within each band group; agreement no more than 0.10 below the
teacher's own consistency.

| Check (Batch 2, 19 essays) | Run 1 | Run 2 | Result |
|---|---|---|---|
| Agreement with the teacher (QWK ≥ 0.70) | 0.86 | 0.87 | **Met** |
| Overall average difference (SMD ≤ 0.15) | +0.1 band (SMD 0.06) | +0.1 band (SMD 0.08) | **Met** |
| Band 4.0–5.5 (6 essays) | +0.3 band (SMD 0.25) | +0.3 band (SMD 0.25) | **Not met** |
| Band 6.0–6.5 (2 essays) | +1.25 bands (SMD 0.93) | +1.25 bands (SMD 0.93) | **Not met; too small to judge** (2 essays)* |
| Band 7.0–7.5 (5 essays) | +0.2 band (SMD 0.15) | +0.3 band (SMD 0.22) | **Met in one run, not the other** |
| Band 8.0–9.0 (6 essays) | −0.7 band (SMD −0.50) | −0.7 band (SMD −0.50) | **Not met** |
| Agreement vs the teacher's own consistency | — | — | **Not evaluated: teacher consistency assumed**† |

\* "Too small to judge" for groups under 5 essays was added after the results; it is shown next to the pre-set
verdict, not instead of it. The overall result is "not met" with or without it.

† The pass mark planned a blind re-mark of about 10 essays by the teacher, to measure how consistent the teacher is.
By the owner's decision it was not done, so this check was not evaluated and the teacher's marks are taken as
consistent.

## What to expect, by the teacher's band (all 38 essays, both batches)

Plain bands, v2 minus the teacher, average of both runs. Batch 1 is the set the v2 rule was designed on, so the
"all 38" figures are not fully independent; the Batch 2 figures are.

| Teacher's band | Essays (all 38) | Typical difference | Batch 2 (19) | All 38 | Notes |
|---|---|---|---|---|---|
| 4.0–5.5 | 12 | often +0.3 to +0.5 | +0.33 (6 essays) | +0.46 | 9 of 12 marked higher, none lower |
| 6.0–6.5 | 4 | about +0.9 | +1.25 (2 essays) | +0.88 | all 4 marked higher (+0.5 to +1.5), 3 of them at 7.0–7.5; small sample |
| 7.0–7.5 | 10 | about +0.2 | +0.20 / +0.30 (5 essays) | +0.20 / +0.15 | about right |
| 8.0–9.0 | 12 | about −0.5 | −0.67 (6 essays) | −0.50 / −0.54 | mostly the grouping effect: grouped by v2's own band the gap is about −0.1 (Batch 2) to −0.1 / −0.25 (all 38) |

Where two numbers are shown, they are run 1 / run 2.

## Strengths

- **Ranks essays like the teacher:** agreement 0.86–0.87 (the line was 0.70).
- **No overall lean:** on average 0.1 of a band above the teacher.
- **Close on most essays:** within half a band of the teacher for 14–15 of 19 essays (74–79%), against 53% for
  always guessing the most common band. One essay of 19 was 1.5 bands off; none further.
- **Stable:** the same overall band in both runs for 16 of 19 essays (84%).
- **Recognises very good writing:** 9 examiner model answers all got 7.0 or more.
- **The new length rule works:** very short Task 2 answers got Band 4 for Task Response, as the teacher gave them.

## Limitations

- **Measured through Claude Code, not the app (the most important gap):** All figures were measured through Claude
  Code, not the app. Once the app is built, the test essays must be re-run through it; if its marks differ, they need
  re-testing.
- **Same essay, same score:** The original target (same essay, same score every time) is not met: a fresh marking
  gives a different band about 1 time in 5. The app will save each result so that an identical resubmission gets the
same band (a requirement for the developer; in the prototype it lasts only for one visit). (Batch
  2: 3 of 19 essays got a different band on the second marking; both batches: 7 of 38.)
- **Weak essays are marked a little high:** about 0.3 of a band above the teacher at Bands 4.0–5.5 (about 0.5 across
  both batches). It holds when essays are grouped by v2's own band, so it is a real lean.
- **Too high around 6.0–6.5:** only 4 essays across both batches, but all 4 were marked higher, on average 0.9 of a
  band (up to 1.5), and 3 of them were placed at 7.0–7.5. The sample is too small to measure the size reliably, so
  the disclaimer warns about it directly.
- **A difference in judgement, not a data error (one Task 1 process essay, teacher 6.0, v2 7.5):** the chart
  description is correct. The diagram doesn't show a furnace; the students inferred it. v2 limited Task Achievement
  for content not in the visual, as the band descriptors allow; the teacher didn't. v2 was also higher on the other
  three criteria.
- **Top essays look low, but mostly because of how they are grouped:** grouped by the teacher's band, v2 is about
  0.7 of a band below at 8.0–9.0; grouped by v2's own band, the gap is about 0.1. When v2 gives 8 or more, the
  teacher agrees on average. v2 gives whole bands per criterion, while the teacher often gives 8.5.
- **One teacher, small sets:** 19 test essays, one teacher, one school. There was no teacher re-mark (owner's
  decision), so we can't compare v2 with how consistent a teacher is; the teacher's marks are taken as the
  reference.
- **Depends on the software version:** results were measured on Claude Code 2.1.322; another version needs a fresh
  check.

## Proposed disclaimer wording

> This band is an automated estimate from an AI marker, not an official IELTS score. It is usually within half a
> band of our teachers' marks, but it can be a band or more out. Around band 6.0–6.5, it tends to mark too high,
> sometimes by a full band. It also marks weaker essays slightly high and rarely gives the very top bands. Use it
> as practice feedback, and ask a teacher for a confirmed band, especially before booking your test.

## Recommendation and cost

Recommendation: release as a labelled estimate with the disclaimer and saved results. Optional: teacher review when
v2 gives 6.0–7.5. That's where it overmarks; most essays the teacher put at 6.0–6.5 were marked 7.0–7.5 by v2.
Cost: about US$0.08 per essay.

The cost is per marking, as reported by Claude Code (US$0.082–0.083 across v2's runs). The app will call the API
directly, so its cost should be checked once it is built.

## Details

[writing-batch2.md](writing-batch2.md) (Batch 2), [writing-grader-v2.md](writing-grader-v2.md) (what v2 is) and
[writing-batch1.md](writing-batch1.md) (pass mark, Batch 1 and the candidates tried).
