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
- G is skipped for now. D (clearer top-band guidance) is next, built on H. It isn't set up yet.
- From 2 Nov 2026, the grader recovers the four bands when the JSON can't be read but the bands at its start are complete. The feedback is then recorded as missing, and the comparison table counts recovered answers separately.

## Log

| Variant | What changed | Date | Run 1 | Run 2 | Decision | Why |
|---|---|---|---|---|---|---|
| A. Baseline (message format) | Instructions sent at the start of the user message, as the page does; no enforced output format. Run claude_grading_20261031-1250 | 31 Oct 2026 | 32 essays: exact 10, within 0.5 27, 1+ off 5, avg -0.19, bias 6.5+ -0.54 (n=13), QWK 0.76, half-band flat 7 of 13, cost $5.22 | exact 10, within 0.5 25, 1+ off 7, avg -0.17, bias 6.5+ -0.58, QWK 0.71, half-band flat 7 of 13, cost $1.68 | Accepted as baseline (Jamie, 31 Oct 2026) | Matches 31 Oct proto-v2 on the same 27 essays: every measure within run-to-run variation. Consistency 22 of 32; model answers 0 of 9 below 7.0 (lowest 7.0, average 8.06). 3 of 88 answers had no readable JSON (1 in 30 learners would see an error in the app). Total cost $6.90 (run 1 includes the stop at the usage limit and resume). |
| C. Evidence before score | Variant file prototype_grader_prompt_C-evidence.json (proto-v2-C-evidence): only WHAT TO RETURN changed; per criterion the grader first writes "strengths" and "errors" (with quotes and the band they fit), then the bands. Run claude_grading_20261031-1359 | 31 Oct 2026 | Same 32 essays as A: exact 10, within 0.5 25, 1+ off 7, avg -0.12, bias 6.5+ -0.50 (n=13), QWK 0.72, half-band flat 6 of 13, cost $6.59 | exact 12, within 0.5 27, 1+ off 5, avg -0.11, bias 6.5+ -0.46, QWK 0.79, half-band flat 5 of 13, cost $3.06 | Rejected (Jamie, 2 Nov 2026) | No measure beats A by more than about 3 essays on both runs. Run 1 is no better than A, and run 2 is better by 2 essays at most. Under-marking at 6.5+ is about 0.1 smaller; half-band flat 6 and 5 against 7 and 7; all-four-same 16 and 14 of 35, as in A. Consistency 22 of 32 (A 22). Model answers 0 of 9 below 7.0 (lowest 7.0, average 8.17). 0 of 88 failed (A: 3). Cost $9.65, about 40% more than A. |
| H. Judge each criterion on its own | Variant file prototype_grader_prompt_H-separate.json (proto-v2-H-separate): one extra rating rule after "Judge each criterion separately". Run claude_grading_20261102-0945 | 2 Nov 2026 | Same 29 essays as A: exact 10, within 0.5 24, 1+ off 5, avg -0.10, bias 6.5+ -0.46 (n=12), QWK 0.78, half-band flat 2 of 11, cost $5.42 | exact 10, within 0.5 22, 1+ off 7, avg -0.10, bias 6.5+ -0.46, QWK 0.76, half-band flat 4 of 11, cost $1.88 | Accepted as new baseline (Jamie, 2 Nov 2026) | Flat scoring clearly reduced: all four bands the same on 6 and 10 essays (A: 16 and 14), half-band flat 2 and 4 of 11 (A: 6 and 6). Accuracy is unchanged: within 0.5 and exact are within 1 essay of A, and bias at 6.5+ is about 0.05 smaller. Same overall band on both runs: 26 of 32 (A: 26); same 4 bands on both runs: 16 of 29 (A: 21), as uneven profiles vary more. Model answers 0 of 9 below 7.0 (average 8.06). 4 of 88 failed: wrongly nested braces in the JSON (the bands at the start were readable); a format problem, as in A, not caused by H. Cost $7.30, the same as A. |
