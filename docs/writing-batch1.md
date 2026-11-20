# Writing check set: Batch 1 (frozen Writing grader v1)

A check of the frozen [Writing grader v1](writing-grader-v1.md) on the school's own students' essays. **Not run yet.**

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
