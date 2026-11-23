# Writing check set: Batch 2 (frozen Writing grader v2)

The independent test of the frozen [Writing grader v2](writing-grader-v2.md), run once on 23 Nov 2026, against the
pass mark set on 20 Nov 2026 before any results were seen ([writing-batch1.md](writing-batch1.md), commit 124e838).
v2's one change (a minimum-length rule for TA/TR) was designed on Batch 1, so Batch 2 is the first set it hasn't
seen.

## Which checks were set before testing

The pass mark, word for word as committed in 124e838:

> Pass mark, set 20 Nov 2026 before any results were seen. The grader passes if, across all test essays: quadratic
> weighted kappa with the teacher's overall bands is at least 0.70; agreement is no more than 0.10 below the
> teacher's own consistency (blind re-mark of about 10 essays, instead of a second marker); standardised mean
> difference is no more than 0.15, overall and within each band group (4.0–5.5, 6.0–6.5, 7.0–7.5, 8.0–9.0). Based on
> Williamson, Xi and Breyer (ETS, 2012); the one-teacher substitute and the band groups are our adaptations. Share
> within half a band is reported, not a pass line (reference: 53% for guessing the most common band, 80% for v1 on
> Cambridge). Batch 1 is small, so a borderline result goes on to Batch 2 rather than triggering changes.

- **Set before testing (124e838):** QWK ≥ 0.70; SMD ≤ 0.15 overall and in each of the four band groups;
  agreement no more than 0.10 below the teacher's own consistency. Share within half a band reported only.
- **Decided on 20 Nov 2026, after Batch 1 was graded but before its results were seen:** the teacher's overall band
  is the "Teacher overall" column; groups are by the teacher's band; each group's difference is divided by the
  whole-set spread.
- **Added on 23 Nov 2026, after the Batch 1 and Batch 2 results:** a group with fewer than 5 essays is also marked
  "too small to judge", next to its pre-set verdict. It changes no verdict here.

## What it is

- **19 real students' essays**, the rest of the 38 in `DATA_DIR/student_essays/teacher_marks.xlsx`: 10 Task 1
  (questions T1-Q1.3, Q1.4, Q1.6, Q1.7) and 9 Task 2 (T2-Q2.1, Q2.3, Q2.4, Q2.5). As in Batch 1, a few essays per
  question at different bands, each marked blind by a teacher; a separate check set outside the train / tune / test
  rule.
- **Files checked first:** all present; no bands, marks or names (one pasted "5.5" in an essay was found and removed
  by the owner); word counts match the teacher's sheet exactly. The Task 1 chart descriptions were cut to facts only,
  as for Batch 1, and every figure checked by the owner against the charts (the Greenwood Park map description gained
  the larger car park and fewer trees, which the first version left out).

## How it was run

`src/writing/batch1_grade.py --batch 2 --frozen writing_grader_v2 --model-answers --claude-code 2.1.322`:
frozen v2 (checked unchanged before and after), each essay graded twice in isolated sessions exactly as for Batch 1,
Task 1 with the `_chart_facts.txt` descriptions, v1's word-count method, no access to the teacher's marks; the 9
train + tune examiner model answers graded too (CLAUDE.md). Claude Code 2.1.322 (the run stops on any other
version). 56 of 56 sessions gave bands (one had unreadable feedback; its bands were kept). Compared with
`src/writing/batch2_report.py`. Raw results and the full report, with the per-essay table:
`DATA_DIR/results/batch2/batch2_v2_20261123-1037` (`.xlsx`, `_sessions.jsonl`, `_report.md`).

## Results (19 essays)

| | Run 1 | Run 2 | Pass line |
|---|---|---|---|
| QWK, overall band | 0.86 | 0.87 | ≥ 0.70: met |
| SMD, overall (average difference in bands) | +0.06 (+0.08) | +0.08 (+0.11) | ≤ 0.15: met |
| SMD, 4.0–5.5 (6 essays) | +0.25 (+0.33) | +0.25 (+0.33) | not met |
| SMD, 6.0–6.5 (2 essays) | +0.93 (+1.25) | +0.93 (+1.25) | not met; **too small to judge** (2 essays) |
| SMD, 7.0–7.5 (5 essays) | +0.15 (+0.20) | +0.22 (+0.30) | met in run 1, not in run 2 |
| SMD, 8.0–9.0 (6 essays) | −0.50 (−0.67) | −0.50 (−0.67) | not met |
| Within half a band | 74% (14 of 19) | 79% (15 of 19) | reported only |
| Off by 1.5 bands or more | 1 | 1 | reported only |
| TA/TR / CC / LR / GRA within 1 band | 84 / 89 / 95 / 89% | 95 / 95 / 100 / 84% | reported only |

- Same overall band in both runs: 84% (16 of 19).
- **Pass mark: not met** (band-group SMD in both runs), and still not met with the 6.0–6.5 group left out as too
  small to judge. The teacher-consistency line is not evaluated: by the owner's decision there was no blind re-mark,
  and the teacher's consistency is assumed.
- The numbers in brackets are the plain average difference in bands (v2 minus teacher). SMD divides it by the
  whole-set spread (pooled SD 1.34 bands).
- The overall picture is good: QWK 0.86–0.87 and an overall SMD under 0.1. The misses are in the band groups:
  - **6.0–6.5:** only 2 essays, both marked 1 to 1.5 bands high (one Task 1 essay 1.5 bands high in both runs, the
    only essay off by 1.5 or more).
  - **8.0–9.0:** v2 is about 0.65 of a band low on average (teacher 8.5, v2 7.8); 4 of the 6 essays are 0.5–1 band
    low.
  - **4.0–5.5:** v2 is about 0.3 of a band high (teacher 5.0, v2 5.3), smaller than v1 on Batch 1 (+0.7).
- Grouped by v2's own band (descriptive only), the weak end stays at +0.25 and the top end almost disappears (−0.09 /
  −0.07), as on Batch 1: v2 still marks weak essays a little high, while the top-end gap is mostly the grouping
  effect plus whole-band grading against the teacher's 8.5s.
- Length rule: the three Task 2 essays at 150 words or fewer got TA/TR 4 in both runs (teacher 4–4.5).
- Model answer check: none below 7.0 (lowest 7.0, average 8.08).

## Batch 1 + Batch 2 combined for v2 (38 essays)

Batch 1 is the set the v2 fix was designed on (run `batch1_v2-candidate-A2_20261120-1602`), so this is not an
independent figure.

| | Run 1 | Run 2 |
|---|---|---|
| QWK, overall band | 0.89 | 0.88 |
| SMD, 4.0–5.5 (12) / 6.0–6.5 (4, too small to judge) / 7.0–7.5 (10) / 8.0–9.0 (12) | +0.36 / +0.68 / +0.16 / −0.39 | +0.36 / +0.68 / +0.12 / −0.42 |
| Average difference in bands, same groups | +0.46 / +0.88 / +0.20 / −0.50 | +0.46 / +0.88 / +0.15 / −0.54 |
| SMD overall (average difference in bands) | +0.10 (+0.13) | +0.08 (+0.11) |
| Within half a band | 82% (31 of 38) | 82% (31 of 38) |
| Off by 1.5 bands or more | 1 | 1 |

Same overall band in both runs: 82% (31 of 38). Grouped by v2's own band: 4.0–5.5 +0.31 / +0.31, 8.0–9.0 −0.19 /
−0.11.

## Follow-up (23 Nov 2026, saved results only)

Full tables: `DATA_DIR/results/batch2/batch2_v2_20261123-1037_followup.md`.

- **Around 6.0–6.5 (all 38 essays):** 4 essays are at 6.0–6.5 by the teacher's band (2 per batch); v2 is on
  average 0.9 of a band higher (0.5 to 1.5) and puts 3 of them at 7.0–7.5. By v2's band, 3–4 essays are at 6.0–6.5
  and the teacher is on average 0.4–0.7 of a band lower. In 6 of the 7 essays involved, v2's CC, LR and GRA are
  about half a band to a band above the teacher's. With 4 essays, this is a sign to watch, not a measured bias.
- **The essay off by 1.5 bands (Task 1, teacher 6.0, v2 7.5 in both runs):** its word count is 154 in the file,
  the sheet and both counting methods, so the count is not a data issue. The teacher's note calls the word count
  too low at about 150, which is above the 150-word minimum; v2 says nothing about length. v2 is also higher on
  all four criteria, so length explains at most part of the gap. v2 took marks off for details "the diagram does
  not show", such as a furnace. The owner checked: the chart description is correct and the diagram doesn't show a
  furnace; the students inferred it. v2 limited Task Achievement for content not in the visual, as the band
  descriptors allow, and the teacher didn't. This is a **difference in judgement, not a data error**.

## What next

Not decided here. Batch 2 was the one run of frozen v2; any change from here becomes Writing grader v3 and needs a
new independent set to test it on.
