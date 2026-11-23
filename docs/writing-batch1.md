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

**Small groups (a reading added on 23 Nov 2026, after the Batch 1 and Batch 2 results; not part of the pass mark above).** A band group with fewer than 5 essays is also marked "too small to judge", next to its pre-set verdict, which still stands. In Batch 1 and Batch 2 this is the 6.0–6.5 group (2 essays each; 4 combined), so every "6.0–6.5 (2)" row in this file is too small to judge. It changes no verdict: the 4.0–5.5 and 8.0–9.0 groups (6 essays each) miss the line in every run with or without it.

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
| SMD, 6.0–6.5 (2 essays) | +0.40 | +0.41 | not met; too small to judge (2 essays) |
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

## Diagnosis (20 Nov 2026)

Batch 1 is now the practice set for v2. Why v1 marks weak essays high and strong essays low was checked from the
saved results only (no grading, no change to v1 or its prompts), with `src/writing/batch1_diagnose.py`. The full
report is `DATA_DIR/results/batch1/batch1_20261120-1420_diagnosis.md`.

Causes, strongest evidence first:

1. **Length.** v1's prompt has no minimum-length rule, only "20 words or fewer = Band 1". 12 of 19 essays are under
   the minimum, and v1's feedback says so, but it doesn't lower the band for it: the five essays at about 60% of
   the minimum or less got TA/TR 5 from v1 in both runs; the teacher gave four of them 4.0. v1 also takes a band
   off two strong essays for small shortfalls (3 and 43 words) that the teacher ignores. TA/TR is the criterion
   furthest off: +0.83 at 4.0-5.5, -0.92 at 8.0-9.0.
2. **Benefit of the doubt for weak essays.** At 4.0-5.5 v1 is higher on every criterion (TA/TR +0.83, CC +0.58,
   LR +0.58, GRA +0.42). Grouped by v1's own band, the gap stays (+0.67 at 4.0-5.5), so it is a real upward bias.
3. **Task 1 strictness at the top** (2 essays): v1 finds no wrong or missing figures, but takes a band off for
   listing data instead of selecting and comparing key features.
4. **Half bands:** whole-band grading adds a fixed half-band error on the teacher's half marks (31 of 76), but
   doesn't explain the direction of the pattern.
5. **Examples:** not a cause at the weak end (two examples per task at 4.0-5.5); none above 8.0.
6. **Playing safe at the top:** not supported. Grouped by v1's band, the top-end gap disappears (-0.04), so the
   "strong essays low" result is mostly a grouping effect.

Proposed first fixes for v2 (not built): a minimum-length rule for TA/TR (a cap for responses far under the
minimum, to be confirmed with the teachers; no penalty for a small shortfall), and a downward check before giving
Band 5 or 6 on any criterion. Any change makes v2, to be tested on Batch 2.

## v2-candidate-A: minimum-length rule (20 Nov 2026)

Fix 1 of the diagnosis, built as a copy of frozen v1 with only these additions (`src/writing/make_v2_candidate.py`;
v1 checked unchanged before and after). The rule was decided by the owner and the teacher **after seeing Batch 1**,
so Batch 1 can't show how well it works on new essays: that is for Batch 2.

- In both prompts, after the 20-words rule: the minimum is 150 words (Task 1) / 250 (Task 2); at 60% of the minimum
  or less (90 / 150 words or fewer) TA/TR is no higher than 4, also listed as a [LIMIT] under TA/TR Band 4; below
  the minimum but above 60%, the shortfall alone is never a reason to lower the band; length affects TA/TR only.
- Nothing else changed (model, effort, examples, message templates, output format are v1's; the official band 3
  lines on LR and GRA that mention very short scripts were kept).

Graded twice on Batch 1 (practice set) exactly as v1 (`batch1_grade.py --prompt-file`), compared with
`batch1_side_by_side.py`. Full report: `DATA_DIR/results/batch1/batch1_20261120-1420_vs_v2-candidate-A_20261120-1528.md`.

| | v1 run 1 | v1 run 2 | Candidate A run 1 | Candidate A run 2 |
|---|---|---|---|---|
| QWK, overall band | 0.87 | 0.85 | 0.89 | 0.89 |
| SMD, overall | +0.13 | +0.15 | +0.19 | +0.16 |
| SMD, 4.0–5.5 (6) | +0.54 | +0.61 | +0.52 | +0.46 |
| SMD, 6.0–6.5 (2) | +0.40 | +0.41 | +0.39 | +0.59 |
| SMD, 7.0–7.5 (5) | +0.00 | +0.08 | +0.16 | +0.08 |
| SMD, 8.0–9.0 (6) | −0.27 | −0.34 | −0.20 | −0.20 |
| Within half a band | 74% | 68% | 79% | 79% |
| Off by 1.5 bands or more | 0 | 0 | 0 | 0 |
| TA/TR within 1 band | 89% | 89% | 95% | 95% |
| CC / LR / GRA within 1 band | 100 / 95 / 89% | 100 / 89 / 95% | 100 / 89 / 84% | 100 / 89 / 95% |

- Same overall band in both runs: v1 84% (16 of 19), candidate A 74% (14 of 19).
- TA/TR difference (grader − teacher), mean of both runs: 4.0–5.5 +0.83 → +0.08; 6.0–6.5 +0.50 → +0.75;
  7.0–7.5 −0.10 → +0.10; 8.0–9.0 −0.92 → −0.67.
- The rule works as written: all 5 essays at 60% of the minimum or less got TA/TR 4 in both runs (v1: 5). The
  teacher gave four of them 4.0 and one 5.0. The essay 3 words short is no longer marked down for length (TA 6 → 7,
  teacher 7.5; its feedback no longer mentions length).
- But the weak essays' overall band barely moves (capped essays −0.15 on average): one criterion moves the
  4-criterion mean by only 0.25, and their CC, LR and GRA stay high (fix 2). Essays a little short now get a higher
  TA/TR (+0.29), including two Task 1 essays the teacher gave 5.0.
- **Pass mark: still not met** (band-group SMD in both runs; overall SMD +0.19 / +0.16 is now over 0.15 as well).

## v2-candidate-A2: narrower "no penalty" band (20 Nov 2026)

A copy of candidate A with only the length rule in HOW TO RATE changed (owner's decision, after seeing candidate A
on Batch 1). Built with `make_v2_candidate.py --candidate A2`; v1 checked unchanged.

- Unchanged from A: the minimum (150 / 250), the [LIMIT] at 60% of the minimum or less (TA/TR no higher than 4),
  and "length affects TA/TR only" (the official LR and GRA Band 3 lines kept).
- Changed: "the shortfall alone is never a reason to lower TA/TR" now covers only a shortfall within 10% of the
  minimum (Task 1: 135–149 words, Task 2: 225–249). Between 60% and 90% there is no length line, so TA/TR is
  judged from the band criteria as in v1.

Graded twice on Batch 1 exactly as before; full report:
`DATA_DIR/results/batch1/batch1_20261120-1420_vs_v2-candidate-A_20261120-1528_and_v2-candidate-A2_20261120-1602.md`.

| | v1 run 1 | v1 run 2 | A run 1 | A run 2 | A2 run 1 | A2 run 2 |
|---|---|---|---|---|---|---|
| QWK, overall band | 0.87 | 0.85 | 0.89 | 0.89 | 0.91 | 0.89 |
| SMD, overall | +0.13 | +0.15 | +0.19 | +0.16 | +0.15 (0.146) | +0.08 |
| SMD, 4.0–5.5 (6) | +0.54 | +0.61 | +0.52 | +0.46 | +0.46 | +0.46 |
| SMD, 6.0–6.5 (2) | +0.40 | +0.41 | +0.39 | +0.59 | +0.40 | +0.40 |
| SMD, 7.0–7.5 (5) | +0.00 | +0.08 | +0.16 | +0.08 | +0.16 | +0.00 |
| SMD, 8.0–9.0 (6) | −0.27 | −0.34 | −0.20 | −0.20 | −0.26 | −0.33 |
| Within half a band | 74% | 68% | 79% | 79% | 89% | 84% |
| Off by 1.5 bands or more | 0 | 0 | 0 | 0 | 0 | 0 |
| TA/TR within 1 band | 89% | 89% | 95% | 95% | 100% | 100% |
| CC / LR / GRA within 1 band | 100 / 95 / 89% | 100 / 89 / 95% | 100 / 89 / 84% | 100 / 89 / 95% | 100 / 89 / 100% | 100 / 89 / 95% |

- Same overall band in both runs: v1 84% (16 of 19), A 74% (14), A2 79% (15).
- TA/TR difference (grader − teacher), mean of both runs: 4.0–5.5 +0.83 / +0.08 / +0.00 (v1 / A / A2);
  6.0–6.5 +0.50 / +0.75 / +0.50; 7.0–7.5 −0.10 / +0.10 / +0.00; 8.0–9.0 −0.92 / −0.67 / −0.75.
- Under-length essays: the 5 at 60% or less get TA/TR 4 in both runs, as with A. The essay 3 words short keeps A's
  fix (TA 7, teacher 7.5; no length comment). The two Task 1 essays at 83–89% (teacher 5.0) are back to v1's TA 6
  (A had raised one run of each to 7). One Task 2 essay at 76% got TA/TR 5 in one run (teacher 6, v1 6).
- A2 is closer to the teacher than v1 and A on most measures, but the **pass mark is still not met**: the weak and
  6.0–6.5 groups stay at about +0.4 to +0.5, and 8.0–9.0 at about −0.3. The length rule has done what it can; the
  remaining weak-end gap is on CC, LR and GRA (fix 2 of the diagnosis).

## v2-candidate-B: band-below check for CC, LR and GRA (20 Nov 2026)

A copy of candidate A2 with one rule added to HOW TO RATE in both prompts, straight after v1's "Award a band only
when ..." rule (fix 2 of the diagnosis; `make_v2_candidate.py --candidate B`; v1 checked unchanged):

> Coherence and Cohesion, Lexical Resource and Grammatical Range and Accuracy only (not Task Achievement / Task
> Response): before giving Band 5 or Band 6 on one of these criteria, read that criterion's features for the band
> below. If the response fits the band below at least as well, give the lower band. A response must fully fit the
> positive features of a band to get it.

Graded twice, exactly as before, on Batch 1 (B only; A2 already done) and on the original practice set (A2 and B:
54 essays, 47 Cambridge and 7 school, train + tune only, plus the 9 examiner model answers for the model answer
check; not the test set, not Batch 2). The two sets are reported separately, never pooled. Claude Code 2.1.322
(v1's practice-set run 20261103-1015 used 2.1.314).

**Decision rule, set by the owner before the results:** B replaces A2 only if (1) the Batch 1 4.0–5.5 gap shrinks,
(2) on both sets QWK / within half a band and consistency stay about the same as A2, and (3) on both sets essays
at 7.0+ don't drop on average. Otherwise A2 is the choice.

### Batch 1 (19 essays, teacher's bands)

Full report: `DATA_DIR/results/batch1/batch1_20261120-1420_vs_v2-candidate-A2_20261120-1602_and_v2-candidate-B_20261120-1628.md`.

| | v1 run 1 | v1 run 2 | A2 run 1 | A2 run 2 | B run 1 | B run 2 |
|---|---|---|---|---|---|---|
| QWK, overall band | 0.87 | 0.85 | 0.91 | 0.89 | 0.93 | 0.89 |
| SMD, overall | +0.13 | +0.15 | +0.15 | +0.08 | +0.08 | +0.02 |
| SMD, 4.0–5.5 (6) | +0.54 | +0.61 | +0.46 | +0.46 | +0.32 | +0.33 |
| SMD, 6.0–6.5 (2) | +0.40 | +0.41 | +0.40 | +0.40 | +0.39 | +0.39 |
| SMD, 7.0–7.5 (5) | +0.00 | +0.08 | +0.16 | +0.00 | +0.08 | +0.00 |
| SMD, 8.0–9.0 (6) | −0.27 | −0.34 | −0.26 | −0.33 | −0.26 | −0.39 |
| Within half a band | 74% | 68% | 89% | 84% | 95% | 79% |
| Off by 1.5 bands or more | 0 | 0 | 0 | 0 | 0 | 0 |
| TA/TR / CC / LR / GRA within 1 band | 89/100/95/89% | 89/100/89/95% | 100/100/89/100% | 100/100/89/95% | 95/100/89/95% | 84/100/95/95% |

- Same overall band in both runs: v1 84% (16 of 19), A2 79% (15), B 74% (14).
- Difference (grader − teacher) at 4.0–5.5, v1 / A2 / B: TA/TR +0.83 / +0.00 / +0.00; CC +0.58 / +0.75 / +0.75;
  LR +0.58 / +0.83 / +0.42; GRA +0.42 / +0.50 / +0.25. B lowers LR and GRA for weak essays, not CC.
- Grouped by the grader's own band, the 4.0–5.5 SMD is +0.54 / +0.55 (v1), +0.40 / +0.40 (A2), +0.23 / +0.24 (B).
- Essays at 7.0+ (11): average A2 7.61, B 7.57 (−0.05; teacher 7.77). B marks 3 of them lower than A2 (each by
  half a band in one or both runs).

### Original practice set (54 essays, examiner's or teacher's bands)

Full report: `DATA_DIR/results/practice_20261103-1015_vs_20261120-1635_vs_20261120-1644.md`.

| | v1 run 1 | v1 run 2 | A2 run 1 | A2 run 2 | B run 1 | B run 2 |
|---|---|---|---|---|---|---|
| QWK, overall band | 0.70 | 0.72 | 0.68 | 0.68 | 0.66 | 0.73 |
| Within half a band | 70% | 72% | 70% | 72% | 69% | 70% |
| Average difference | −0.43 | −0.43 | −0.40 | −0.42 | −0.41 | −0.41 |
| Off by 1.5 bands or more | 6 | 6 | 6 | 6 | 8 | 6 |

- Same overall band in both runs: v1 93% (50 of 54), A2 81% (44), B 76% (41).
- Average difference per examiner band group, v1 / A2 / B: 4.0–5.5 (17) −0.01 / −0.01 / +0.00; 6.0–6.5 (17)
  −0.06 / −0.06 / −0.10; 7.0–7.5 (14) −0.75 / −0.70 / −0.71; 8.0–9.0 (5) −2.35 / −2.30 / −2.15.
- Essays at 7.0+ (19): average A2 6.51, B 6.54 (+0.03; examiner 7.63). B marks 2 of them lower than A2.
- Model answer check: no answer below 7.0 for any grader (averages 8.17 / 8.19 / 8.00).

### Decision: A2

1. Batch 1 4.0–5.5 gap shrinks: **yes** (SMD +0.46 → +0.32 / +0.33).
2. QWK / within half a band about the same: yes on both sets. Consistency: **lower on both** (Batch 1 79% → 74%,
   practice set 81% → 76%).
3. Essays at 7.0+ don't drop on average: practice set yes (+0.03), **Batch 1 no** (−0.05).

B misses rule 3 on Batch 1 and is less consistent on both sets, so **A2 stays the choice**. The misses are small
(−0.05 is about two half-band drops across 22 gradings), but the rule was set before the results and is applied as
written.

Note for later: both candidates are less consistent than v1 on the practice set (v1 93%, A2 81%, B 76% same overall
band in both runs). Part of this may be the newer Claude Code version rather than the prompts; it is worth checking
before v2 is frozen.

## Consistency check: frozen v1 on the current Claude Code (20–23 Nov 2026)

Before freezing anything, frozen v1 graded the original practice set again (54 essays plus the 9 model answers,
twice, exactly as before; not the test set, not Batch 2), on Claude Code 2.1.322: the same version as A2 and B. Run
20261120-1747 (stopped by the usage limit, resumed 23 Nov on the same version). Full report:
`DATA_DIR/results/practice_20261103-1015_vs_20261105-2033_vs_20261106-0931_vs_20261120-1747_vs_20261120-1635_vs_20261120-1644.md`.

| Run | Prompt | Claude Code | Same overall band in both runs | Within half a band (run 1, 2) | QWK (run 1, 2) | Average difference (run 1, 2) |
|---|---|---|---|---|---|---|
| v1, 3 Nov | v1 | 2.1.314 | 93% (50 of 54) | 70%, 72% | 0.70, 0.72 | −0.43, −0.43 |
| v1, 5 Nov | v1 | 2.1.317 | 87% (47) | 70%, 78% | 0.73, 0.73 | −0.43, −0.39 |
| v1, 6 Nov | v1 | 2.1.318 | 83% (45) | 70%, 70% | 0.71, 0.71 | −0.38, −0.39 |
| v1, today | v1 | 2.1.322 | 83% (45) | 69%, 74% | 0.68, 0.72 | −0.43, −0.40 |
| A2 | v2-candidate-A2 | 2.1.322 | 81% (44) | 70%, 72% | 0.68, 0.68 | −0.40, −0.42 |
| B | v2-candidate-B | 2.1.322 | 76% (41) | 69%, 70% | 0.66, 0.73 | −0.41, −0.41 |

**The drop in consistency follows the version (or run-to-run chance), not A2's prompt.** v1 itself went from 93% to
87% to 83% over its runs, and on today's version it is 83%. A2 on the same version is 81%, one essay fewer than v1.
B is 76%, four essays fewer than v1 on the same version, so part of B's drop may be its added rule. Accuracy is the
same for all six runs (within half a band 69–78%, QWK 0.66–0.73, average difference −0.38 to −0.43).

Caveat: each figure comes from one run of two gradings, and only one run per version, so version and chance can't
be fully told apart; the 93% of 3 Nov may have been a good run as much as an older version. Comparisons between
graders should be made on the same Claude Code version, as A2, B and v1 today are. v2 is not frozen yet.
