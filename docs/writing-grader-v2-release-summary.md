# Writing grader v2: release summary (draft, 23 Nov 2026)

**Proposal:** release the frozen Writing grader v2 as a **labelled estimate** with the limitations below. It did not
meet every check we set before testing.

## What was tested

- **The grader:** Writing grader v2, frozen on 23 Nov 2026 and unchanged since. It is v1 plus one rule: a Task 1
  answer of 90 words or fewer, or a Task 2 answer of 150 or fewer, gets at most Band 4 for Task Achievement / Task
  Response. Claude Opus 5.5, Claude Code 2.1.322.
- **The test (Batch 2):** 19 real student essays from our school (10 Task 1, 9 Task 2), each marked blind by one
  teacher, never used while building v2. Each essay was graded twice by v2, in separate sessions. Run once only.
- **Also seen:** Batch 1 (19 more student essays, used to design the v2 rule, so not an independent test) and the
  54-essay practice set (Cambridge and school essays).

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
| Agreement vs the teacher's own consistency | — | — | **Not checked yet** (teacher's re-mark pending) |

\* "Too small to judge" for groups under 5 essays was added after the results; it is shown next to the pre-set
verdict, not instead of it. The overall result is "not met" with or without it.

## Strengths

- **Ranks essays like the teacher:** agreement 0.86–0.87 (the line was 0.70).
- **No overall lean:** on average 0.1 of a band above the teacher.
- **Close on most essays:** within half a band of the teacher for 14–15 of 19 essays (74–79%), against 53% for
  always guessing the most common band. One essay of 19 was 1.5 bands off; none further.
- **Stable:** the same overall band in both runs for 16 of 19 essays (84%).
- **Doesn't under-mark very good writing:** 9 examiner model answers all got 7.0 or more (average 8.1).
- **The new length rule works:** very short Task 2 answers got Band 4 for Task Response, as the teacher gave them.

## Limitations

- **Weak essays are marked a little high:** about 0.3 of a band above the teacher at Bands 4.0–5.5 (about 0.5 across
  both batches). It holds when essays are grouped by v2's own band, so it is a real lean.
- **Thin evidence at 6.0–6.5:** only 4 essays across both batches; v2 was on average 0.9 of a band higher there.
  This is a warning sign, not a measured bias.
- **Top essays look low, but mostly because of how they are grouped:** grouped by the teacher's band, v2 is about
  0.7 of a band below at 8.0–9.0; grouped by v2's own band, the gap is about 0.1. When v2 gives 8 or more, the
  teacher agrees on average. v2 gives whole bands per criterion, while the teacher often gives 8.5.
- **One teacher, small sets:** 19 test essays, one teacher, one school. The teacher's own re-mark (about 10 essays)
  is still to come, so we can't yet compare v2 with how consistent a teacher is.
- **Depends on the software version:** results were measured on Claude Code 2.1.322; another version needs a fresh
  check.

## Proposed disclaimer wording

> This band is an automated estimate from an AI marker, not an official IELTS score. It is usually within half a
> band of our teachers' marks, but it can be a band or more out. It tends to mark weaker essays slightly high and
> rarely gives the very top bands. Use it as practice feedback, and ask a teacher for a confirmed band.

## Details

[writing-batch2.md](writing-batch2.md) (Batch 2), [writing-grader-v2.md](writing-grader-v2.md) (what v2 is) and
[writing-batch1.md](writing-batch1.md) (pass mark, Batch 1 and the candidates tried).
