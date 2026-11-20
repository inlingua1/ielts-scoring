# Writing check set: Batch 1 (frozen Writing grader v1)

A check of the frozen [Writing grader v1](writing-grader-v1.md) on the school's own students' essays. Run once,
20 Nov 2026 (results below).

## What it is

- **Real students' essays.** Many students answered the same questions; a few per question were picked at
  different bands, and each was marked blind by a teacher.
- **38 essays** are listed in `DATA_DIR/student_essays/teacher_marks.xlsx` (8 Task 1 and 8 Task 2 questions).
  **Batch 1 is the 19 of them** that have text files so far: 9 Task 1 essays (questions T1-Q1.1, Q1.2, Q1.5,
  Q1.8) and 10 Task 2 essays (T2-Q2.2, Q2.6, Q2.7, Q2.8).
- **A separate check set**, outside the train / tune / test rule by question ID (`src/shared/split.py`). The 38
  essays are not added to any of those sets, so no Batch 1 essay is held back, even where its question ID would
  hash into the test set (T1-Q1.2 does).
- **A test of frozen v1, not tuning.** Nothing in v1 (prompt, examples, model, settings, word-count method) is
  changed because of these essays, so reading the files before the run changes nothing.

## Pass mark

Pass mark, set 20 Nov 2026 before any results were seen. The grader passes if, across all test essays: quadratic
weighted kappa with the teacher's overall bands is at least 0.70; agreement is no more than 0.10 below the
teacher's own consistency (blind re-mark of about 10 essays, instead of a second marker); standardised mean
difference is no more than 0.15, overall and within each band group (4.0–5.5, 6.0–6.5, 7.0–7.5, 8.0–9.0). Based on
Williamson, Xi and Breyer (ETS, 2012); the one-teacher substitute and the band groups are our adaptations. Share
within half a band is reported, not a pass line (reference: 53% for guessing the most common band, 80% for v1 on
Cambridge). Batch 1 is small, so a borderline result goes on to Batch 2 rather than triggering changes.

How the pass mark is measured (decided 20 Nov 2026, after grading but before any results were seen):

- "The teacher's overall band" is the "Teacher overall" column of teacher_marks.xlsx.
- SMD = (v1 mean − teacher mean) / pooled SD, with pooled SD = √((SD v1² + SD teacher²) / 2) over the whole batch.
  Each band group's difference is divided by the same whole-batch SD (a group's own spread is too small with 2–6
  essays).
- Band groups are by the teacher's overall band; an essay below 4.0 would be shown on its own.

## Results (run 20 Nov 2026)

`src/writing/batch1_grade.py` graded the 19 essays twice with frozen v1 (check_frozen_grader: unchanged), each in
its own isolated session: 38 of 38 sessions gave bands (one had unreadable feedback; its bands were kept, as v1
does). Claude Code 2.1.322 (v1's validation runs used 2.1.314–2.1.318). `src/writing/batch1_compare.py` compared
them with the teacher's marks. Raw results and the per-essay table are in `DATA_DIR/results/batch1/`.

| | Run 1 | Run 2 | Pass line |
|---|---|---|---|
| QWK, overall band | 0.87 | 0.85 | ≥ 0.70: met |
| SMD, overall | +0.13 | +0.15 (0.151) | ≤ 0.15: met in run 1, just missed in run 2 |
| SMD, 4.0–5.5 (6 essays) | +0.54 | +0.61 | not met |
| SMD, 6.0–6.5 (2 essays) | +0.40 | +0.41 | not met |
| SMD, 7.0–7.5 (5 essays) | +0.00 | +0.08 | met |
| SMD, 8.0–9.0 (6 essays) | −0.27 | −0.34 | not met |
| Within half a band | 74% (14 of 19) | 68% (13 of 19) | reported only |
| Off by 1.5 bands or more | 0 | 0 | reported only |
| Each criterion within 1 band | 89–100% | 89–100% | reported only |

- Same overall band in both runs: 84% (16 of 19).
- **Pass mark: not met** on the band-group SMD line in both runs; the teacher-consistency line isn't checked yet
  (needs the teacher's blind re-mark).
- Pattern: v1 marks the weaker essays higher than the teacher (on average +0.7 of a band at 4.0–5.5) and the
  strongest lower (−0.3 to −0.4 at 8.0–9.0). No essay is more than 1 band off. The groups are small (2–6 essays);
  whether this counts as borderline (go on to Batch 2, no changes) is still to be decided.

## Files

In `DATA_DIR/student_essays/` (never in the repository):

- `essays/<essay id>.txt`: the essay exactly as written (e.g. `T1-1A`; the number is the question, the letter the
  student);
- `questions/<question id>.txt`: the question (e.g. `T1-Q1.1` for essays `T1-1A`, `T1-1B`);
- `questions/<question id>_chart.txt`: the original Task 1 chart description (kept, not used for grading);
- `questions/<question id>_chart_facts.txt`: the facts-only version the grader uses (below);
- `teacher_marks.xlsx`: the teacher's marks and word counts (read only after grading, for the scorecard).

## Check before the run (20 Nov 2026)

- All 19 essays and their 8 questions are present and not empty; each Task 1 question has a chart description.
- No file contains a band, a mark or a student name.
- **Word counts:** all 19 match the teacher's sheet exactly, counted the teacher's way (words separated by
  spaces). For grading, v1's own count is kept unchanged (it splits numbers with commas, so "20,000" counts as 2
  words): it differs from the teacher's count by 9 to 12 words on four Task 1 essays with many figures.
- **Chart descriptions:** the originals added a summary of the main trends, highest and lowest values and
  picture-like comparisons, which v1's descriptions never had (Cambridge notes and school VISUAL sections list
  only the chart type, labels and values). Telling the grader the overview could change Task Achievement scores,
  so facts-only versions were written: chart type, title, axes or labels, units, every value, and "approximate"
  where values are read off. Every figure is checked by hand against the charts before the run.
