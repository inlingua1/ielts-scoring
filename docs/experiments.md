# Grader experiments

One change at a time, on the same essays, to see what improves the grader. Started 31 Oct 2026.

## Rules
- **Baseline:** the prototype grader exactly as the shared prototype page (v10) uses it:
  - `prototype_grader_prompt.json` (proto-v2), Opus 5.5 at high effort, the school examples;
  - the instructions sent as the opening part of the user message (`--message-format`).
- `prototype_grader_prompt.json` is never changed. A prompt change is a separate, named variant file in DATA_DIR/clean, used with `--prompt-file`.
- **Graded set:** all train and tune essays, never the test set: 35 candidate essays plus 9 model answers. Each is graded twice.
- **Kept only if real:** a change counts as real only if it beats the baseline on both runs by more than the run-to-run difference (about 3 essays).
- **Builds on wins:** if a change is kept, later experiments build on it as the new baseline.
- **Measures for every run:**
  - exact match, within 0.5, 1 band or more off;
  - average difference, bias at 6.5+, QWK;
  - half-band essays graded flat;
  - consistency, model-answer check, cost.
- **"Half-band essays graded flat":** essays the examiner gave x.5, which needs criterion bands that differ, but where all four of the grader's criterion bands are the same. Added 31 Oct 2026, after the 31 Oct proto-v2 run graded 8 and 7 of 13 such essays flat.
- **Commands:**
  - Grading: `src/writing/claude_cli_grader.py`.
  - Comparison: `src/writing/compare_claude_runs.py`.

## Order
1. **A. Baseline:** in message format, to confirm it matches the 31 Oct proto-v2 result.
2. **C. Evidence before score:** for each criterion, the grader first notes the strengths and errors it sees against the band description, then gives the band. Aimed at the flat scoring and the under-marking at 6.5+.
3. **G. One grading per criterion:** a separate grading for each criterion, so one overall impression can't set all four bands. Aimed at the flat scoring.
4. **B. Median of 3:** grade 3 times and take the median of each criterion band. Aimed at consistency.
5. **D. Clearer top-band guidance:** in our own words, what bands 7 and 8 still allow (occasional errors, some inaccuracies). Aimed at the under-marking.
6. **E. Cheaper model:** the same prompt on Sonnet 5.5.
7. **F. Fewer examples:** 2 per task instead of 4.

The order was changed on 31 Oct 2026 (Jamie) to target the flat scoring first.

Added 2 Nov 2026 (Jamie), after C was rejected: **H. Judge each criterion on its own:** one extra rating rule, in our own words. It says each criterion is judged wholly on its own, uneven profiles are normal, the four bands are not equal by default, and vocabulary and grammar are rated apart from the overall impression. Built on A.

**Baseline from 2 Nov 2026: H.**
- H was kept and saved as the new `prototype_grader_prompt.json` (proto-v3-H). The old file is kept as `prototype_grader_prompt_proto-v2.json`.
- G is skipped for now.
- From 2 Nov 2026, the grader recovers the four bands when the JSON can't be read but the bands at its start are complete. The feedback is then recorded as missing, and the comparison table counts recovered answers separately.

**Baseline from 3 Nov 2026: H on the full set** (run claude_grading_20261103-1015, compared in results/claude_cli_compare_20261103-1035.json).
- Same prompt as the H baseline (proto-v3-H), now on all 63 train + tune scripts: 47 Cambridge candidate essays (after the 6 more books), 7 school essays (`--with-school`) and 9 model answers. Later experiments are compared with this run, not with the 29-essay H run.
- **School essays: graded 1.5–2.5 bands below the teacher bands.** Awaiting a blind second marking of the 7 school essays before using them to tune anything.
- D (clearer top-band guidance), I (check the next band up) and J (contrast examples) were all rejected on 4 Nov 2026. None of these prompt changes moved the under-marking of 6.5–7.0 essays. H stays the baseline (see "Summary: the 6.0–7.0 separation" below the log).
- A correction rule applied to the bands after grading was also rejected on 4 Nov 2026 (see "Calibration analysis" below the log): the grader doesn't separate 6.0–7.0 essays.

Added 4 Nov 2026 (Jamie), after D was rejected: **I. Check the next band up:** one extra rating rule, in our own words. For each criterion, before giving a band, the grader checks the positive features of the next band up and awards that band if the response meets them all. Built on H. Aimed at the under-marking at 6.5+, since D suggested the grader misses band 7's positive features rather than over-penalising errors.

Added 4 Nov 2026 (Jamie), after I and the calibration analysis were rejected: **J. Contrast examples:** the school examples are replaced by one pair per task of Cambridge train essays at examiner bands 6.0 and 7.0, each with an explanation in our own words of what separates them on Lexical Resource and Grammatical Range and Accuracy (range credited first, then the errors Band 7 still allows). Everything else as H. For testing only (Cambridge text never goes into the prototype page); the 4 example essays are left out of grading. Aimed at the missing 6.0–7.0 separation.

## Log

| Variant | What changed | Date | Run 1 | Run 2 | Decision | Why |
|---|---|---|---|---|---|---|
| A. Baseline (message format) | Instructions sent at the start of the user message, as the page does; no enforced output format. Run claude_grading_20261031-1250 | 31 Oct 2026 | 32 essays: exact 10, within 0.5 27, 1+ off 5, avg -0.19, bias 6.5+ -0.54 (n=13), QWK 0.76, half-band flat 7 of 13, cost $5.22 | exact 10, within 0.5 25, 1+ off 7, avg -0.17, bias 6.5+ -0.58, QWK 0.71, half-band flat 7 of 13, cost $1.68 | Accepted as baseline (Jamie, 31 Oct 2026) | Matches 31 Oct proto-v2 on the same 27 essays: every measure within run-to-run variation. Consistency 22 of 32; model answers 0 of 9 below 7.0 (lowest 7.0, average 8.06). 3 of 88 answers had no readable JSON (1 in 30 learners would see an error in the app). Total cost $6.90 (run 1 includes the stop at the usage limit and resume). |
| C. Evidence before score | Variant file prototype_grader_prompt_C-evidence.json (proto-v2-C-evidence): only WHAT TO RETURN changed; per criterion the grader first writes "strengths" and "errors" (with quotes and the band they fit), then the bands. Run claude_grading_20261031-1359 | 31 Oct 2026 | Same 32 essays as A: exact 10, within 0.5 25, 1+ off 7, avg -0.12, bias 6.5+ -0.50 (n=13), QWK 0.72, half-band flat 6 of 13, cost $6.59 | exact 12, within 0.5 27, 1+ off 5, avg -0.11, bias 6.5+ -0.46, QWK 0.79, half-band flat 5 of 13, cost $3.06 | Rejected (Jamie, 2 Nov 2026) | No measure beats A by more than about 3 essays on both runs. Run 1 is no better than A, and run 2 is better by 2 essays at most. Under-marking at 6.5+ is about 0.1 smaller; half-band flat 6 and 5 against 7 and 7; all-four-same 16 and 14 of 35, as in A. Consistency 22 of 32 (A 22). Model answers 0 of 9 below 7.0 (lowest 7.0, average 8.17). 0 of 88 failed (A: 3). Cost $9.65, about 40% more than A. |
| H. Judge each criterion on its own | Variant file prototype_grader_prompt_H-separate.json (proto-v2-H-separate): one extra rating rule after "Judge each criterion separately". Run claude_grading_20261102-0945 | 2 Nov 2026 | Same 29 essays as A: exact 10, within 0.5 24, 1+ off 5, avg -0.10, bias 6.5+ -0.46 (n=12), QWK 0.78, half-band flat 2 of 11, cost $5.42 | exact 10, within 0.5 22, 1+ off 7, avg -0.10, bias 6.5+ -0.46, QWK 0.76, half-band flat 4 of 11, cost $1.88 | Accepted as new baseline (Jamie, 2 Nov 2026) | Flat scoring clearly reduced: all four bands the same on 6 and 10 essays (A: 16 and 14), half-band flat 2 and 4 of 11 (A: 6 and 6). Accuracy is unchanged: within 0.5 and exact are within 1 essay of A, and bias at 6.5+ is about 0.05 smaller. Same overall band on both runs: 26 of 32 (A: 26); same 4 bands on both runs: 16 of 29 (A: 21), as uneven profiles vary more. Model answers 0 of 9 below 7.0 (average 8.06). 4 of 88 failed: wrongly nested braces in the JSON (the bands at the start were readable); a format problem, as in A, not caused by H. Cost $7.30, the same as A. |
| H on the full set (new baseline) | No prompt change (proto-v3-H). Graded set widened to all train + tune essays: 47 Cambridge + 7 school candidate essays (`--with-school`) + 9 model answers. Run claude_grading_20261103-1015 | 3 Nov 2026 | 54 essays: exact 18, within 0.5 38, 1+ off 16, avg -0.43, bias 6.5+ -1.02 (n=25), QWK 0.70, half-band flat 7, cost $7.59. Cambridge only (47): exact 18, within 0.5 38, avg -0.17, QWK 0.80. School only (7): within 0.5 0, avg -2.14 | exact 18, within 0.5 39, 1+ off 15, avg -0.43, bias 6.5+ -0.98, QWK 0.72, half-band flat 7, cost $2.51. Cambridge: exact 18, within 0.5 39, avg -0.18, QWK 0.81. School: within 0.5 0, avg -2.07 | Recorded as the new baseline (Jamie, 4 Nov 2026) | On Cambridge essays H holds up on the wider set (about 81–83% within half a band; constant-guess reference 53%). Under-marking at the top remains: Cambridge 7.0 essays average -0.69. School essays were graded 1.5–2.5 bands below the teacher bands (7.0 essays -1.5; 9.0 essays -2.4 and -2.3; none of the 5 band 9 essays graded 8 or above). Awaiting a blind second marking of the 7 school essays before using them to tune anything. Consistency 37 of 54 (Cambridge 32 of 47, school 5 of 7). Model answers 0 of 9 below 7.0 (lowest 7.0, average 8.17). 0 failed, 1 recovered. Total cost $10.10. |
| D. Clearer top-band guidance | Variant file prototype_grader_prompt_D-top.json (proto-v3-H-D-top): one extra rating rule after H's, saying what bands 7 and 8 still allow (a few grammar mistakes, some imprecise word choices, a few spelling slips, small lapses in organisation; at Band 8 occasional, random slips) and to go lower only when errors are frequent, patterned or get in the reader's way. Built on H. Run claude_grading_20261104-0935 | 4 Nov 2026 | Same 54 essays as the H full-set baseline: exact 17, within 0.5 39, 1+ off 15, avg -0.44, bias 6.5+ -0.96 (n=25), QWK 0.69, half-band flat 7 of 20, cost $7.62. Cambridge (47): exact 17, within 0.5 39, avg -0.19, QWK 0.81. School (7): within 0.5 0, avg -2.07 | exact 14, within 0.5 40, 1+ off 14, avg -0.44, bias 6.5+ -1.02, QWK 0.68, half-band flat 9 of 20, cost $2.43. Cambridge: exact 14, within 0.5 40, avg -0.20, QWK 0.80. School: within 0.5 0, avg -2.07 | Rejected, no real change (Jamie, 4 Nov 2026) | Every accuracy measure is within run-to-run variation of H: within 0.5 is 1 essay better on each run, exact 1 and 4 worse. Under-marking at the top unchanged (Cambridge 6.5: -0.50 and -0.67; 7.0: -0.62 and -0.69; 7.5: -0.38). School essays unchanged (0 of 7 within 0.5; band 9 essays -2.3; none graded 8 or above). Consistency worse: 32 of 54 (H 37). Model answers 0 of 9 below 7.0 (lowest 7.0, average 8.0). 0 failed, 3 recovered. Total cost $10.05, the same as H. The grader seems to miss band 7's positive features rather than over-penalise small errors, so a rule about tolerating errors does not reach the problem. |
| I. Check the next band up | Variant file prototype_grader_prompt_I-next-up.json (proto-v3-H-I-next-up): one extra rating rule after H's: for each criterion, before settling on a band, check the positive features of the band above one at a time and award it if the response shows them all (and no [LIMIT] holds it lower), then check the next band in the same way. Built on H. Copy check passed. Run claude_grading_20261104-1022 (stopped at the 5-hour usage limit after 39 gradings, resumed after the reset) | 4 Nov 2026 | Same 54 essays as the H full-set baseline: exact 16, within 0.5 39, 1+ off 15, avg -0.40, bias 6.5+ -0.98 (n=25), QWK 0.66, half-band flat 9 of 20, cost $7.71. Cambridge (47): exact 16, within 0.5 39, avg -0.15, QWK 0.78. School (7): within 0.5 0, avg -2.07 | exact 18, within 0.5 37, 1+ off 17, avg -0.35, bias 6.5+ -0.90, QWK 0.68, half-band flat 8 of 20, cost $5.76. Cambridge: exact 18, within 0.5 37, avg -0.11, QWK 0.79. School: within 0.5 0, avg -2.00 | Rejected, no real change (Jamie, 4 Nov 2026) | Every accuracy measure is within run-to-run variation of H: within 0.5 is 1 better and 2 worse, exact 2 worse and equal, QWK slightly lower. Bands rose only slightly (avg up 0.03–0.08), mostly on 6.0 essays (run 2: 55% within 0.5, +0.27), not on the target: Cambridge 7.0 essays -0.69 and -0.56 (H -0.69), 6.5 -0.42. School essays unchanged (0 of 7 within 0.5; none of the 5 band 9 essays graded 8 or above). Consistency worse: 33 of 54 (H 37). Model answers 0 of 9 below 7.0 (lowest 7.0, average 8.11). 0 failed, 2 recovered. Total cost $13.48 (H $10.10), probably raised by the stop and resume. **D and I both failed to move the 6.5–7.0 under-marking through prompt changes.** |
| Calibration (correction rule after grading) | No new gradings: the H full-set run (claude_grading_20261103-1015), Cambridge essays only (38 train, 9 tune). Tried "add 0.5 or 1.0 when the grader's overall is X or above" (X = 5.0 to 8.0) and "add 0.5 to every essay", chosen on train only. `src/writing/calibration_analysis.py`, results/calibration_20261104-1455.json | 4 Nov 2026 | Best on train: add 0.5 when grader >= 5.0. Train: within 0.5 30 -> 32, exact 14 -> 12, QWK 0.76 -> 0.76, bias -0.18 -> +0.29. Tune: within 0.5 8 -> 7, exact 4 -> 2, QWK 0.84 -> 0.76, bias -0.11 -> +0.39 | Train: within 0.5 31 -> 32, exact 14 -> 11, QWK 0.81 -> 0.81, bias -0.20 -> +0.26. Tune: as run 1 | Rejected (Jamie, 4 Nov 2026): the grader doesn't separate 6.0–7.0 essays, so no correction rule helps | The grader gives examiner 6.0, 6.5 and 7.0 essays nearly the same overall band (averages 6.16, 6.04, 6.31), so a rule that lifts the 7.0 essays lifts the 6.0 essays too (already +0.16). Every rule only trades exact matches for within 0.5 and turns under-marking into over-marking. Gains on train are 1–2 essays (below the run-to-run difference of about 3); on tune the rule is worse on every measure. The grader separates well at 3.5–5.5 and fairly at 7.5. |
| J. Contrast examples | Variant file prototype_grader_prompt_J-contrast.json (proto-v3-H-J-contrast): the school examples replaced by a 6.0/7.0 pair per task (Task 1: C2025A-Test2-Task1 and C2013A-Test1-Task1; Task 2: C2024A-Test4-Task2 and C2025A-Test4-Task2), Cambridge train essays, each with our own LR/GRA explanation. Rules, band criteria, output format and template identical to H (checked). Copy checks passed (descriptors and examiner comments). The essays H graded flat 6 were kept in the graded set. Run claude_grading_20261104-2246; compared with H on the same 50 essays (`--same-essays`), results/claude_cli_compare_20261104-2306.json | 4 Nov 2026 | Same 50 essays (H's 54 minus the 4 examples): exact 15, within 0.5 34, 1+ off 16, avg -0.43, bias 6.5+ -1.00 (n=23), QWK 0.70, half-band flat 9 of 20, cost $6.27. Cambridge (43): exact 35%, within 0.5 79%, avg -0.19, QWK 0.78. School (7): within 0.5 0, avg -1.93. H on the same 50: exact 16, within 0.5 34, QWK 0.70, Cambridge within 0.5 79%, QWK 0.80 | exact 13, within 0.5 33, 1+ off 17, avg -0.45, bias 6.5+ -1.02, QWK 0.68, half-band flat 8 of 20, cost $2.38. Cambridge: exact 30%, within 0.5 77%, avg -0.19, QWK 0.79. School: within 0.5 0, avg -2.07. H on the same 50: exact 16, within 0.5 35, QWK 0.72, Cambridge within 0.5 81%, QWK 0.81 | Rejected, no real change (Jamie, 4 Nov 2026): contrast examples didn't help the grader separate 6.0 from 7.0 on vocabulary or grammar | Every accuracy measure is within run-to-run variation of H (within 0.5 equal and 2 worse, exact 1 and 3 worse). Per band unchanged: 6.0 +0.17 (H +0.22 / +0.17); 6.5 -0.50 (H -0.50 / -0.42); 7.0 -0.88 / -1.00 (H -0.94). LR and GRA on the 18 essays at 6.5–7.5: the same bands as H on 15 of 18; average LR 6.25 (H 6.22), GRA 6.19 (H 6.08); the examiner 7.0 essays H graded 6/6 (C2016A-Test4-Task1, C2020A-Test1-Task2, C2025A-Test2-Task2) still 6/6; C2022A-Test4-Task1 (7.5) rose to 8.0 / 8.5. School essays unchanged (none of the 5 band 9 essays graded 8 or above). Consistency 35 of 50 (H 33 of 50). Model answers 0 of 9 below 7.0 (lowest 7.0, average 8.03). 0 failed, 3 recovered. Total cost $8.64. |

## Summary: the 6.0–7.0 separation (4 Nov 2026)

D (clearer top-band guidance), I (check the next band up), the calibration rule and J (contrast examples) all failed to fix the 6.0–7.0 separation. Two told the grader what Band 7 allows or needs, one corrected the bands after grading, and one showed it worked 6.0/7.0 pairs. None moved the grader's bands for 6.5–7.0 essays beyond run-to-run variation. **H stays the baseline and the planned final version.**

## Calibration analysis (4 Nov 2026)

H full-set run (claude_grading_20261103-1015), 47 Cambridge candidate essays. Re-run with
`python src/writing/calibration_analysis.py "<DATA_DIR>/clean/claude_grading_20261103-1015.xlsx"`.

**Grader overall band (rows) against examiner band (columns), run 1, cells = essays.** Run 2 differs by at most 1 essay per cell.

| Grader \ Examiner | 3.5 | 4.0 | 4.5 | 5.0 | 5.5 | 6.0 | 6.5 | 7.0 | 7.5 | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| 4.0 | 1 | 1 | | | | | | | | 2 |
| 5.0 | | | 1 | 6 | 4 | 1 | | | | 12 |
| 5.5 | | | | 1 | 2 | | 1 | | | 4 |
| 6.0 | | | | | 2 | 6 | 4 | 4 | | 16 |
| 6.5 | | | | | | 2 | 1 | 3 | 1 | 7 |
| 7.0 | | | | | | 2 | | 1 | 2 | 5 |
| 7.5 | | | | | | | | | 1 | 1 |
| Total | 1 | 1 | 1 | 7 | 8 | 11 | 6 | 8 | 4 | 47 |

**Average grader band per examiner band (both runs):**

| Examiner | 3.5 | 4.0 | 4.5 | 5.0 | 5.5 | 6.0 | 6.5 | 7.0 | 7.5 |
|---|---|---|---|---|---|---|---|---|---|
| Grader average | 4.00 | 4.00 | 5.00 | 5.04 | 5.38 | 6.16 | 6.04 | 6.31 | 7.00 |
| Gradings | 2 | 2 | 2 | 14 | 16 | 22 | 12 | 16 | 8 |

**Conclusion:** the problem is not a uniform offset but missing separation between 6.0, 6.5 and 7.0 essays. A grader 6.0 means examiner 5.5, 6.0, 6.5 or 7.0 (4, 12, 7 and 8 of 31 gradings); a grader 6.5 splits almost evenly between examiner 6.0 and 7.0. A correction rule can't recover a difference the grader doesn't see.
