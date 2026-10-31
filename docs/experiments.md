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

## Log

| Variant | What changed | Date | Run 1 | Run 2 | Decision | Why |
|---|---|---|---|---|---|---|
| A. Baseline (message format) | Instructions sent at the start of the user message, as the page does; no enforced output format. Run claude_grading_20261031-1250 | 31 Oct 2026 | 32 essays: exact 10, within 0.5 27, 1+ off 5, avg -0.19, bias 6.5+ -0.54 (n=13), QWK 0.76, half-band flat 7 of 13, cost $5.22 | exact 10, within 0.5 25, 1+ off 7, avg -0.17, bias 6.5+ -0.58, QWK 0.71, half-band flat 7 of 13, cost $1.68 | Baseline: Jamie to confirm | Matches 31 Oct proto-v2 on the same 27 essays: every measure within run-to-run variation. Consistency 22 of 32; model answers 0 of 9 below 7.0 (lowest 7.0, average 8.06). 3 of 88 answers had no readable JSON (1 in 30 learners would see an error in the app). Total cost $6.90 (run 1 includes the stop at the usage limit and resume). |
