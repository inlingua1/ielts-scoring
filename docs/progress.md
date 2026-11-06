# Progress log

## 26 Oct 2026: session 1

### Done
**Phase 0 (setup): complete**
- Installed Git, Python 3.12, the VS Code Python extension and Claude Code.
- Private GitHub repository inlingua1/ielts-scoring; local copy at C:\code\ielts-scoring.
- Virtual environment (.venv), requirements.txt (UTF-8), CLAUDE.md, docs/project-brief.md, docs/build-phases.md.
- .env sets DATA_DIR to the school OneDrive folder ielts-data (private: only Jamie has access).
- ielts-data contains: raw\ (trimmed Writing PDFs, one folder per book), examples\ (format examples), reference\ (band descriptors), clean\ (spreadsheet output).

**Phase 1 (data): started**
- src/writing/parse_cambridge_samples.py turns each book's answers .txt + questions .txt into clean\essays_cambridge.xlsx.
- Cambridge 2025 Academic processed: 5 essays (Task 1: 5.5, 6.0; Task 2: 6.5, 7.0, 7.0). Test 3 Task 1, Test 3 Task 2 and Test 4 Task 1 have no sample answer (confirmed against the book). All 5 essays were read from images.
- Jamie checked both .txt files against the pages: they match. Task 1 figures checked (parts add up to totals).

## 27 Oct 2026: session 2

### Done
- Cambridge 2024 Academic processed: 8 candidate essays (Task 1: 5.0, 6.5, 6.5, 6.5; Task 2: 6.0, 6.0, 6.0, 7.0). Every task has a sample. All read from images.
- Cambridge 2023 Academic processed: 2 candidate essays (Task 1: 6.0, 5.5) and 6 examiner-written model answers (no band, labelled MODEL_ANSWER). All read from images.
- Each book's .txt files now sit in its own folder next to its PDF (e.g. raw\cambridge2024_academic\). The parser reads subfolders.
- Parser now recognises examiner model answers ("This model has been prepared by an examiner" / "Here are comments from another examiner:").
- Rules agreed: crossed-out words are left out of the essay; examiner example overviews written as "for example: ..." stay in the comment; chart figures without labels are read from the axis and marked approximate.

- Phase 2 pilot scorer written (src/writing/baseline_scorer.py, shared scorecard and split in src/shared/). Not run yet: needs ANTHROPIC_API_KEY in .env. The API no longer accepts temperature, so consistency relies on a fixed model and effort level, measured over 2 runs.
- Prototype v9 published (same link). Changes: (1) Writing scores the learner's own answer with live AI on the four criteria, in the v8 feedback layout; (2) the unchanged sample answer keeps its pre-written feedback; (3) 20 words or fewer = Band 1 without AI; (4) quotes and corrections are checked against the learner's text before they show; (5) "Score it again" to test consistency; (6) mock results use the live bands once the feedback is opened. Labelled as an estimate, not checked against examiners.
- Kaggle ruled out (one account per person; a personal account can't be used for school data). Open-model pilot moved to Google Colab's free tier: notebooks/baseline_open_model_colab.ipynb runs Qwen2.5-7B-Instruct in 4-bit on one T4 GPU, with inputs uploaded through Colab's file picker (not Google Drive) and results downloaded at the end. Same rubric prompts, answer checks and output format, so score_open_model_results.py works unchanged. The Kaggle notebook is kept.
- 27 Oct 2026, pilot run: ran end to end on Colab with Qwen2.5-7B-Instruct (4-bit). 12 of 12 scored (the first run failed 10 of 12 because the model answered with an unnamed list; fixed by starting the answer with the first JSON key). Consistency 100%. 83% within half a band, but close to the constant-guess reference (always guessing 6.0 gives 67% within half a band and 33% exact; the model gets 25% exact, QWK 0.45). Scores are squeezed to the middle: 7 of 12 essays got 7/6/6/6 -> 6.5; weaker essays score too high, 7.0 essays too low. Biggest miss: C2024A-Test2-Task2 (examiner 6.0, model 7.5).
- Scorecard now shows a reference line next to every result (always guessing the most common examiner band) and the number of essays at each band from 4 to 9.
- Decided: keep the official 0–9 scale (including the Band 1 and Band 0 rules), but accuracy matters most for bands 4–9. Added to the project brief and CLAUDE.md.
- Checked: results\*.json files hold only settings and totals (no essay text, essay IDs or essay-by-essay bands), so they don't need to be ignored; the essay-level .jsonl files are already ignored. Nothing in results\ has been committed.

**Counts after three books:** 15 scored candidate essays (8 Task 1, 7 Task 2), all between Band 5.0 and 7.0, plus 6 model answers.

### Where I left off
- 2023 and 2024 essays not yet checked word by word against the pages.
- To confirm: Cambridge 2025 Test 4 Task 2 prints "industry. The" or "industry, The".
- More books are available (back to 2001), not yet in raw\.

## 28 Oct 2026: session 3

### Done
- Jamie checked the Cambridge 2024 .txt against the pages: correct. Spreadsheet rebuilt (no text changes) and saved as clean\essays_cambridge_checked.xlsx with the 8 C2024A essays marked text_checked and paragraphs_checked.
- OCR flags tightened: decades like "70s" are no longer flagged ("Modern" was fixed on 27 Oct). 0 essays flagged now.
- New way of checking: Claude no longer asks for word-by-word checks; it lists only the words or figures it is unsure of, and Jamie checks those.
- Cambridge 2023 also marked as checked in essays_cambridge_checked.xlsx.
- Decided: examiner model answers get no band, are never training data and stay out of the scorecard. Every scoring run now also scores them in a separate "model answer check" and flags any below 7.0 (src/shared/model_answer_check.py, used by baseline_scorer.py and score_open_model_results.py). export_scoring_input.py also writes scoring_input_train_model_answers.jsonl (5 train model answers; 1 more is in tune, none in test); the Colab notebook asks for it as a third upload and scores it too.

### Next session
0. Next priority: process more books, aiming for a wider band range (now only 5.0–7.0; nothing at 4.0–4.5 or 7.5–9.0).
1. In VS Code's terminal: git pull
2. ~~Check the 2023 and 2024 essays word by word~~ 2023 and 2024 done (28 Oct), both marked in essays_cambridge_checked.xlsx. New books: check only the flagged items.
3. Fix any mistakes in the .txt files, then run: python src\writing\parse_cambridge_samples.py
4. Save a checked copy of the spreadsheet as essays_cambridge_checked.xlsx.
5. Add more books to raw\ (one folder per book, trimmed to the Writing questions and Sample Writing answers).

### Open decisions
- Per-criterion labels: teachers score all four, or taken from examiner comments and checked (decide by end of Phase 1).
- Accuracy target: share of essays within half a band of the examiner.
- ~~Confirm the Cambridge permission covers sending essays to outside AI services (before Phase 2).~~ Confirmed by Jamie, 27 Oct 2026.
- ~~What to do with examiner model answers (no band).~~ Decided 28 Oct 2026: separate check only (see project brief).
- Who holds the test set (later).
- Writing band rounding rule (confirm with teachers).

## 28 Oct 2026: session 4

### Done
- New book pipeline (no hand transcription; Claude never quotes book text in chat): src/writing/extract_book_text.py reads each page's text, or OCRs scanned pages with Tesseract, into raw\<book>_extracted.txt; src/writing/build_book_txt.py turns that into the parser's two .txt files plus a to-fix list (line numbers only).
- Proofreading method: Claude compares the OCR text with the page images and reports only differences (page, line, OCR word -> page word). It never corrects the candidate's own spelling, grammar or punctuation, and removes crossed-out words.
- Test on Cambridge 2024 (not fully blind: Claude had seen difference counts earlier): 75 of 75 OCR errors fixed, 0 candidate errors changed, all 8 essays identical to Jamie's checked copy.
- Blind test on Cambridge 2020 (C2020A-Test3-Task2 and C2020A-Test4-Task1, Jamie's hand check opened only after Claude's list was saved): 13 real errors (9 words, 4 false paragraph breaks). Claude found 13 of 13; the hand check found 5 of the 9 words. Neither changed a candidate's error. Decision: the validated method is used for the remaining books.
- Decided: crossed-out words in a candidate's essay are removed; struck-through words in examiner comments are kept, marked as [struck: word] (added to CLAUDE.md).
- Cambridge 2020 Academic added: 8 candidate essays (bands 6.0-7.0), VISUAL sections filled and checked, OCR corrections applied (31 numbers and "I"s first, then 31 essay words and 4 examiner-comment fixes from proofreading) and 5 false paragraph breaks removed. 0 parse problems, 0 OCR flags. All 8 marked checked (Jamie 28 Oct 2026) in essays_cambridge_checked.xlsx.

**Counts after four books:** 23 candidate essays (12 Task 1, 11 Task 2), all between Band 5.0 and 7.0, 18 of them checked, plus 6 model answers.

### Next session
0. Next priority unchanged: more books, aiming for bands 4.0-4.5 and 7.5-9.0. Cambridge 2025 (5 essays) is not yet marked checked.
1. For each new book (one folder in raw\ with its trimmed PDF):
   python src\writing\extract_book_text.py <book>
   python src\writing\build_book_txt.py <book>
2. Claude fills the VISUAL sections and proofreads the essays against the page images; Jamie checks only the to-fix list.
3. python src\writing\parse_cambridge_samples.py, then mark the book in essays_cambridge_checked.xlsx.
4. Delete raw\<book>_extracted.txt when the book is done.

## 28 Oct 2026: session 5

### Done
- Cambridge 2021, 2022 and 2015 Academic processed and checked with the validated method (extract, build, Claude proofreads against the page images, Jamie checks the corrections list, the chart drafts and one spot-check essay per book). No missing pages in any book. All 24 essays marked checked (Jamie 28 Oct 2026) in essays_cambridge_checked.xlsx; VISUAL sections filled (estimated values marked approximate). 0 parse problems, 0 OCR flags; no Task 1 VISUAL section is empty in any book.
  - 2021: 8 candidate essays (bands 4.0-7.0), 33 OCR corrections, 3 false paragraph breaks removed.
  - 2022: 8 candidate essays (bands 5.5-7.5). Real text layer, so no word errors; the paragraph breaks and a website watermark were fixed in the tools.
  - 2015: 4 candidate essays (bands 3.5, 4.5, 5.5, 6.5) and 4 model answers with no examiner comment. 137 OCR corrections (82 in the Band 3.5 essay, which is in a handwriting font), comment/essay boundaries fixed in 3 essays, website footers removed.
  - Where Jamie's hand edits differed from the page image (10 words in 2015, e.g. typing slips in examiner comments), the page wording was used. Jamie's other edits were kept.
- Tool changes: paragraph-gap threshold 1.45 -> 1.3 (extract_book_text.py); the builder drops website footers and watermarks, handles the older layout where the examiner comment comes before the essay, and allows model answers with no comment; the parser now requires an examiner comment only for candidate essays.

**Coverage after seven books:** 43 candidate essays (22 Task 1, 21 Task 2), 38 checked, plus 10 model answers. Bands: 4.0: 1, 4.5: 2, 5.0: 2, 5.5: 5, 6.0: 12, 6.5: 11, 7.0: 7, 7.5: 2, 8.0-9.0: 0. One essay is below the 4-9 range (C2015A-Test2-Task2, Band 3.5); it stays in the data (full 0-9 scale).

### Next session
1. Process the remaining books the same way: Cambridge 2016, 2017, 2019, 2008 and 2018 (PDFs to be added to raw\).
2. After those: re-split the data (by question_id) and run the Colab pilot again.
3. Cambridge 2025 (5 essays) is still not marked checked.

## 29 Oct 2026: session 6

### Change of direction
Before anyone builds the real app, test whether Claude can already mark like an IELTS examiner when given the band descriptors and a few marked examples: no training. The run uses Claude Code on Jamie's subscription (claude -p). The Colab/Qwen notebooks stay in the repo, unused.

### Done
- Cambridge 2025 (5 essays) marked checked in essays_cambridge_checked.xlsx as "Jamie 26 Oct 2026" (the date Jamie checked the .txt files, session 1). All 53 rows are now checked.
- Split checked: every essay gets its set from its question_id (src/shared/split.py), so nothing needed assigning. Candidate essays: train 29 (14 Task 1, 15 Task 2), tune 6 (2, 4), test 8 (not opened). Model answers: train 8, tune 1, test 1.
- Examples chosen (train only, bands 5.0-7.0, Jamie 29 Oct 2026): Task 1 C2024A-Test4-Task1 (5.0), C2022A-Test1-Task1 (6.0), C2024A-Test3-Task1 (6.5); Task 2 C2015A-Test4-Task2 (5.5), C2020A-Test2-Task2 (6.0), C2025A-Test2-Task2 (7.0). Each example goes in the prompt with its essay, band and the examiner's comment (labelled as the examiner's explanation of the band). They are not graded.
- src/writing/claude_cli_grader.py: grades each essay in its own fresh claude -p session, started in an empty temp folder outside the project. Settings: model claude-opus-5-5, effort high, no tools, --safe-mode (no CLAUDE.md, memory, skills, hooks or plugins), no MCP, session not saved, Claude/Anthropic environment variables removed. A session gets only the rubric + examples (system prompt) and the essay's task type, question, VISUAL notes and text: no essay ID, band or comment. A probe session confirmed no tools, files or project context. The only extra context Claude Code adds is the account email and basic environment details (temp folder, Windows, date). Bands missing or wrong = failed; feedback not 2-3 sentences = warning only. Can resume after a usage limit. Prompts saved to clean\claude_grading_prompts\ (version cli-v1).
- baseline_scorer.system_prompt() has an optional feedback line (off by default: the original prompts are unchanged).
- Run 29 Oct 2026 (claude_grading_20261029-1317.xlsx in clean\): 29 candidate essays (23 train, 6 tune) + 9 model answers, x 2 runs = 76 sessions in about 5 minutes, 0 failed, 65 feedback warnings (usually 4-6 sentences). API-equivalent cost $2.16 (subscription usage, not charged).
- src/writing/compare_claude_grading.py opens the examiner bands only after grading. Results (run 1 | run 2):
  - Exact 9 | 8; within half a band 23 (79%) | 24 (83%); off by 1 band or more 6 | 5 (largest 1.5, all too low).
  - Average difference -0.33 | -0.31 (too harsh), most at 7.0 (-0.8 | -0.6), 6.5 (-0.7) and 7.5 (-0.5).
  - QWK 0.72 | 0.76. Reference (always 6.0): within half a band 62%, exact 31%, QWK 0.
  - Consistency: same 4 bands 76%; same overall band 27 of 29 (others differ by 0.5 and 1.0).
  - Qwen pilot for comparison (12 train essays, no examples): within 83%, exact 25%, QWK 0.45, consistency 100%. Claude on the 9 of those essays not used as examples: within 78%, exact 11%, QWK 0.12 (too few essays to judge).
  - Model answer check: 0 of 9 below 7.0 (lowest 7.0, average 8.0).
  - Biggest differences for teacher review: C2022A-Test2-Task1 (examiner 7.5, Claude 6.0 | 6.0), C2025A-Test1-Task2 (6.5, 5.0 | 5.0), C2020A-Test1-Task1 (6.0, 5.0 | 5.0).
- Summary for the supervisor: docs/claude-grading-summary.md.

### Next session
1. Teachers look at the 3 biggest differences and a sample of Claude's feedback.
2. Fix the under-marking at 6.5-7.5 (e.g. add a 7.0+ Task 1 example; train has none, so this may need a new book) and the feedback length. Re-check on the tune set only, under a new prompt version.
3. Plan the own-student test: consent, two teachers marking the same essays on all four criteria.
4. Process Cambridge 2010 and 2013 (already in raw\, not yet parsed) and the other remaining books, aiming for bands 8+ and below 5.
5. Price the API option for the real app (this test ran at about 3 US cents per marking at API prices).

## 30 Oct 2026: session 7

### Done
- Example essays are now a setting: `claude_cli_grader.py --examples school | cambridge | none` (required). The school's own marked essays replace the 6 Cambridge examples; the Cambridge set is kept only for comparison, and "none" is rubric only. Prompt version cli-v2 (the example set is saved with each run). With school or none, the 6 Cambridge essays are graded again (35 candidate essays instead of 29).
- Saved grading prompts deleted (DATA_DIR\clean\claude_grading_prompts\, they held Cambridge essay text). The grader no longer saves prompts for --examples cambridge.
- DATA_DIR\examples_school\ created with _TEMPLATE.txt and _INSTRUCTIONS.txt. Target: 4 per task at about bands 4, 5.5, 7 and 8. Check with `python src/writing/school_examples.py`; the grader won't use the school set until every file passes.
- School examples added: 8 student essays used with consent. Task 1 at bands 4.5, 5.5, 7.0 and 8.0; Task 2 at bands 4.0, 5.5, 7.0 and 8.0. All pass the check.
- The example format was simplified. Each file now has only TASK_TYPE, OVERALL_BAND and SOURCE plus the four sections. MARKED_BY and the optional criterion bands (TR_TA, CC, LR, GRA) were removed. The grader prompt now says each example has one overall band, so the prompt version is now cli-v3.
- New script src/writing/compare_claude_runs.py. It compares two grading runs side by side on the essays graded in both, shows the 6 former Cambridge examples separately, and gives the model-answer check for each run.

### 30 Oct 2026: school examples compared with Cambridge examples
- Run claude_grading_20261030-1426.xlsx (--examples school, cli-v3):
  - 35 candidate essays and 9 model answers, 2 runs each: 88 sessions, 0 failed.
  - 75 feedback warnings (longer than 2-3 sentences).
  - API-equivalent cost $2.39.
- Compared with the 29 Oct run (Cambridge examples, cli-v1) on the same 29 essays, results/claude_cli_compare_20261030-1434.json. Each cell shows run 1 | run 2:

  | | 29 Oct (Cambridge) | 30 Oct (school) |
  |---|---|---|
  | Exact match | 9 \| 8 | 8 \| 11 |
  | Within 0.5 band | 23 \| 24 (79% \| 83%) | 22 \| 22 (76%) |
  | 1 band or more off | 6 \| 5 | 7 \| 7 |
  | Average difference | -0.33 \| -0.31 | -0.31 \| -0.34 |
  | Bias at 6.5 and above (12 essays) | -0.71 \| -0.62 | -0.71 \| -0.75 |
  | QWK | 0.72 \| 0.76 | 0.73 \| 0.71 |
  | Consistency (same 4 bands) | 22 of 29 (76%) | 20 of 29 (69%) |

- The 6 former Cambridge examples were graded for the first time:
  - 5 of 6 within half a band in each run, average difference -0.08.
  - The one big miss: C2025A-Test2-Task2, examiner 7.0, Claude 6.0 in both runs.
  - Same bands on both runs: 3 of 6.
- Model-answer check: 0 of 9 below 7.0 in either run (lowest 7.0, average 8.0).
- **Conclusion:**
  - The school examples perform about the same as the Cambridge examples. Every difference is 1-2 essays, within run-to-run variation.
  - Under-marking at 6.5 and above (about -0.7) persists whichever examples are used.

### Next session
1. Fix the under-marking at 6.5 and above. Changing the examples didn't help, so look at how the prompt applies the descriptors at bands 7 and above. Re-check on the tune set only, under a new prompt version.
2. Fix the feedback length (most feedback is 4-7 sentences, not 2-3).
3. Redo Cambridge 2010 and 2013 (the data was deleted by accident).


## 31 Oct 2026: session 8 (prototype grader prompt, rebuilt on the other computer)

### Done
- The 30 Oct prototype-prompt work had not been pushed, so it was rebuilt here. prototype_grader_prompt.json had synced via OneDrive (proto-v1, 30 Oct 15:03). It is kept as clean\prototype_grader_prompt_proto-v1.json. A grading run of proto-v1 also synced (claude_grading_20261030-1509, same 38 essays); it was not used, because the file has been rebuilt.
- New script src/writing/build_prototype_prompt.py writes clean\prototype_grader_prompt.json (proto-v2) for Task 1 Academic and Task 2:
  - rating rules, and the four criteria at bands 9-1 in our own words (Band 0 as a rule for all four)
  - the 8 school examples, the essay message template, and the output format (four whole bands, plus shows / holds_back / next_band per criterion)
- Copy check: the file isn't saved if any 6 consecutive words of our own text match the descriptors (compared letters and digits only). The first draft had 27 (T1) and 36 (T2) matching runs; all were reworded, and the saved file has 0.
- The teachers' explanations in the school examples contain 19 (T1) and 45 (T2) matching runs. Decision (Jamie, 31 Oct 2026): keep them in their original wording (recorded in project-brief.md).
- Coverage check (docs/prototype-prompt-coverage.md): every requirement per criterion and band, yes / partly / missing. First pass: 3 partly covered (TA 7 and TA 6: "developed" as well as "illustrated"; Band 0: "absent"). All fixed, so every requirement is now covered; the General Training-only items are n/a. Every bolded feature is marked [LIMIT].
- claude_cli_grader.py has two new options:
  - `--examples prototype` uses the saved file exactly (system prompts, message template, output format). Missing feedback parts are a warning; bad bands = failed.
  - `--without-former-examples` grades the same 29 essays as the 29 Oct run.
- compare_claude_runs.py now compares any number of runs.
- Run claude_grading_20261031-0900.xlsx (proto-v2, `--without-former-examples --workers 2`): 29 candidate essays + 9 model answers x 2 = 76 sessions in about 13 minutes, 0 failed, 0 feedback warnings, API-equivalent $3.87.
- Three-way comparison on the same 29 essays (results/claude_cli_compare_20261031-0913.json). Each cell shows run 1 | run 2:

  | | 29 Oct (Cambridge examples) | 30 Oct (school examples) | 31 Oct (prototype prompt) |
  |---|---|---|---|
  | Exact match | 9 \| 8 | 8 \| 11 | 9 \| 8 |
  | Within 0.5 band | 23 \| 24 | 22 \| 22 | 24 \| 21 |
  | 1 band or more off | 6 \| 5 | 7 \| 7 | 5 \| 8 |
  | Average difference | -0.33 \| -0.31 | -0.31 \| -0.34 | -0.24 \| -0.19 |
  | Bias at 6.5+ (12 essays) | -0.71 \| -0.62 | -0.71 \| -0.75 | -0.58 \| -0.58 |
  | QWK | 0.72 \| 0.76 | 0.73 \| 0.71 | 0.79 \| 0.77 |
  | Consistency (same 4 bands) | 22 of 29 | 20 of 29 | 22 of 29 |

- Model-answer check: 0 of 9 below 7.0 in all three runs (prototype: lowest 7.0, average 7.97).
- **Conclusion:**
  - The prototype prompt (our own wording, school examples, feedback per criterion) grades at least as well as the full official descriptors. It has slightly less under-marking (-0.2 overall, -0.58 at 6.5+) and the highest QWK.
  - The differences are 1-3 essays, within run-to-run variation, so this shows the summary loses nothing, not that it is better.
  - Under-marking at 6.5+ is still there.

### Next session
1. Push (this session's commit is local only).
2. Under-marking at 6.5 and above: look at how bands 7+ are applied; re-check on tune only, under a new prompt version.
3. Put proto-v2 into the prototype artifact (read the live artifact first, then update the same one).
4. Redo Cambridge 2010 and 2013.


## 31 Oct 2026: session 9 (grader experiments, A: baseline)

### Done
- Experiment log started: docs/experiments.md (rules, order, one row per variant).
- **Order changed (Jamie, 31 Oct 2026):** A, then C (evidence before score), G (one grading per criterion), B, D, E, F, to target the flat scoring first.
- claude_cli_grader.py:
  - `--message-format` sends the prompt as the shared prototype page (v10) does: instructions at the start of the user message, a closing "reply with only the JSON" line, no enforced output format. The JSON is taken from the first "{" to the last "}".
  - `--prompt-file` for named variant files; the original prototype_grader_prompt.json is never changed.
  - Failed sessions now keep the raw answer text.
- compare_claude_runs.py works on one run too, and adds cost per grading, essays per examiner band, and "half-band essays graded flat".
- **Flat scoring check on the 31 Oct proto-v2 run:**
  - The grader gave all four criteria the same band on 15 and 14 of 29 essays.
  - It graded 8 and 7 of the 13 half-band essays flat. All of these lost at least a half band, and 5 of them are 6.5 essays.
  - Where an examiner comment names a clearly weaker or stronger criterion (14 essays), the grader showed it on 5, partly on 3, and not on 6. A weaker Task Response was usually caught; weaker grammar mostly wasn't.
- **Experiment A:** run claude_grading_20261031-1250, 88 sessions.
  - It stopped once at the 5-hour usage limit and was resumed. 85 ok, 3 failed (no readable JSON), $6.90 API-equivalent.
  - It matches the 31 Oct proto-v2 result within run-to-run variation. See docs/experiments.md.

### Next session
1. Jamie decides on A, then C (evidence before score).


## 2 Nov 2026: session 10 (grader experiments C and H)

### Done
- **C (evidence before score): rejected (Jamie, 2 Nov 2026).** There was no real change: the bands were as flat as A's, and it cost about 40% more.
- **H (one extra rule: judge each criterion on its own):**
  - Built with `build_prototype_prompt.py --variant H-separate` and run as claude_grading_20261102-0945.
  - Flat scoring went down clearly (all four bands the same on 6 and 10 essays, against 16 and 14 in A). Accuracy is unchanged, and so is the cost. Details are in docs/experiments.md.
  - Awaiting Jamie's decision.
- **The failed answers (4 in H, 3 in A) all have wrongly nested braces in the JSON.** The bands at the start were readable each time. The prototype page would show the learner an error in about 1 grading in 25.
- build_prototype_prompt.py builds named variants (`--variant`) as separate files, and refuses to overwrite prototype_grader_prompt.json.

- **H accepted as the new baseline (Jamie, 2 Nov 2026).** It is saved as clean\prototype_grader_prompt.json (proto-v3-H; same prompts as the tested H file, sha f83ce63c9f61 / c7526b3ebe63). proto-v2 is kept as clean\prototype_grader_prompt_proto-v2.json.
- **Grader:** when the JSON can't be read but the four bands at its start are complete, the bands are kept and the feedback is recorded as missing ("recovered"). This was tested on H's 4 failed answers: all 4 recovered. compare_claude_runs.py counts recovered answers per run.

- **Prototype v12 published (2 Nov 2026):**
  - Academic Task 1 and Task 2 now use proto-v3-H (the H baseline).
  - If an answer's JSON can't be read, the page retries once.
  - If the retry fails too, the page keeps the four bands, with a note that the detailed feedback is missing.

### Next session
1. D (clearer top-band guidance), built on H. Jamie will say when: usage is low. G is skipped for now.


## 2 Nov 2026: session 11 (Tesseract path, school samples, six more Cambridge books)

### Done
- TESSERACT_CMD added to .env (Tesseract 5.4.0, English); extract_book_text.py finds it.
- School samples (DATA_DIR\raw\schoolsamples_academic, 8 essays): all now SOURCE: STUDENT_WITH_CONSENT (5 changed from TEACHER_WRITTEN, Jamie: the students gave consent). Jamie had already set the paragraph breaks; the lines inside each paragraph were still wrapped. Wrapped lines joined (words checked identical), and T1_band9.0_03 split into its 3 paragraphs (Jamie). T1_band4.0_01 and T1_band7.0_01 are one paragraph as the students wrote them. Paragraphs: 1, 1, 3, 5, 3, 4, 4, 3. Still to check: "dropg" (T1_band9.0_03), "oome" (T2_band9.0_03), and T1_band9.0_03's essay says more women buy pop while its VISUAL says more men.
- Cambridge 2008, 2010, 2013, 2016, 2017 and 2019 Academic (trimmed PDFs, only the essays in each selected.txt): extracted (26 scanned pages, all OCR), built, and proofread by Claude against the page images (validated method). Each book's changes are listed in raw\<book>\<book>_corrections.md for Jamie, with uncertain items flagged. 2017 uses the book's own test numbers (Tests 5-8).
  - 13 candidate essays: 2008: 5.5, 7.5, 5.0; 2010: 5.5; 2013: 7.0; 2016: 5.5, 5.0, 7.0; 2017: 5.0, 5.0, 7.5, 5.0; 2019: 5.5.
  - Most of these essays are in a handwriting-style font, so OCR errors were many (e.g. 308 in 2017). No candidate errors changed.
  - Lesson: a proofreading agent was stopped by the API content filter while writing out long book text. Fix: small word-pair edits and line-number moves only, never retyping long passages.
- parse_cambridge_samples.py: 66 rows (56 candidate, 10 model answers), 0 parse problems, 1 OCR flag (C2016A-Test2-Task2 "3R", which is the candidate's real text).
- Jamie checked: 2019 "human's mind." (as corrected), 2013 VISUAL (15 huts after, none before; total added to the VISUAL), the 4 new VISUALs, and 2017 Test 7 Task 2 against the page (no changes).
- The 13 new essays marked checked ("Jamie 2 Nov 2026") in essays_cambridge_checked.xlsx (now 66 rows). The 53 existing rows were confirmed identical to the new parse, check marks included. The six raw\<book>_extracted.txt files were deleted.

**Coverage after 13 books:** 56 candidate essays (26 Task 1, 30 Task 2). Bands: 3.5: 1, 4.0: 1, 4.5: 2, 5.0: 7, 5.5: 9, 6.0: 12, 6.5: 11, 7.0: 9, 7.5: 4, 8.0-9.0: 0.

### Next session
1. ~~Jamie: look at the flagged items in the 2008, 2010 and 2016 corrections lists.~~ Done 3 Nov 2026: Jamie checked all of them, no changes (noted in each corrections file). The C2016A-Test2-Task2 "3R" OCR flag is genuine and will still show on parser runs.
2. Jamie: school samples "dropg", "oome" and the pop-music figures in T1_band9.0_03.
3. Still no essays at band 8-9: more books or other sources needed.
4. D (clearer top-band guidance), built on H, when usage is low.


## 3 Nov 2026: session 12 (flag checks closed, skip list for checked words)

### Done
- Jamie checked every flagged item in the 2008, 2010 and 2016 corrections lists: no changes (noted at the top of each list's "For Jamie" section).
- School samples: the wrapped lines were already joined in session 11 (all paragraphs one line each; T1_band9.0_03 has 3 paragraphs, T1_band4.0_01 and T1_band7.0_01 one each). Jamie fixed "dropg" in T1_band9.0_03. Pop-music figures in T1_band9.0_03: Jamie says the VISUAL is correct, so the essay's "slightly more women than men buy pop" is the student's own error and is kept.
- parse_cambridge_samples.py: new CHECKED_WORDS skip list. A word a person has checked against the book is no longer flagged for that essay. First entry: "3R" in C2016A-Test2-Task2.
- Parser re-run: 66 rows (56 candidate, 10 model answers), 0 parse problems, 0 OCR flags.
- Compared with essays_cambridge_checked.xlsx. Differences, all expected: the "3R" flag gone; C2013A-Test1-Task1 VISUAL now has the hut total Jamie added; 2008 essay_raw line breaks (Jamie joined wrapped lines in the .txt; essay_text identical). The checked file was rebuilt from the new parse with all check marks kept (66 rows; the 13 new essays keep "Jamie 2 Nov 2026"). The _extracted.txt files were already deleted in session 11.

### Next session
1. ~~"oome" in T2_band9.0_03.~~ Done 3 Nov 2026: changed to "simply some encouraging words" (Jamie).
2. Still no essays at band 8-9: more books or other sources needed.
3. D (clearer top-band guidance), built on H, when usage is low.


## 4 Nov 2026: session 13 (H on the full set, school essays graded)

### Done
- School essays can now be graded and scored (decision in docs/project-brief.md, 3 Nov 2026):
  - school_examples.py `graded_samples()` reads DATA_DIR\raw\schoolsamples_academic, question_id SCHOOL-<file name>, and drops the test set as soon as the files are read.
  - claude_cli_grader.py `--with-school` grades them with the Cambridge essays (never as prompt examples).
  - compare_claude_runs.py prints the shared scorecard per run for all, Cambridge and school essays, plus how many band 9 essays were graded 8 or above.
- **H run on the full set (claude_grading_20261103-1015), recorded as the new baseline (Jamie, 4 Nov 2026).** 54 candidate essays (47 Cambridge, 7 school) plus 9 model answers, graded twice. Details in docs/experiments.md; comparison in results/claude_cli_compare_20261103-1035.json.
  - Cambridge (47): 81% and 83% within half a band, QWK 0.80 and 0.81, average -0.17. Still under-marks at the top (7.0 essays -0.69).
  - **School essays (7): graded 1.5–2.5 bands below the teacher bands** (0 of 7 within half a band; band 9.0 essays -2.4 and -2.3, band 7.0 essays -1.5).
  - Model answers: 0 of 9 below 7.0 (average 8.17). 0 failed, 1 recovered. Cost $10.10.

### Next session
1. **Awaiting a blind second marking of the 7 school essays before using them to tune anything.**
2. Still no Cambridge essays at band 8-9: more books or other sources needed.
3. ~~D (clearer top-band guidance), built on H.~~ Done 4 Nov 2026: rejected (see below).

### Later on 4 Nov 2026: experiment D
- **D (clearer top-band guidance): rejected, no real change (Jamie, 4 Nov 2026).**
  - build_prototype_prompt.py `--variant D-top`: one extra rule after H's, saying what bands 7 and 8 still allow. Run claude_grading_20261104-0935 on the full set; comparison in results/claude_cli_compare_20261104-0955.json.
  - Every accuracy measure is within run-to-run variation of H; under-marking at 6.5–7.5 unchanged; school essays unchanged; consistency worse (32 of 54, H 37). Cost $10.05, the same as H.
  - The grader seems to miss band 7's positive features rather than over-penalise small errors.
- **I (check the next band up): rejected, no real change (Jamie, 4 Nov 2026).**
  - build_prototype_prompt.py `--variant I-next-up`: one extra rule after H's: for each criterion, check the positive features of the band above and award it if the response meets them all. Copy check passed. Run claude_grading_20261104-1022 on the full set (stopped at the 5-hour usage limit after 39 of 126 gradings, resumed after the reset); comparison in results/claude_cli_compare_20261104-1443.json.
  - Every accuracy measure is within run-to-run variation of H; bands rose only slightly, mostly on 6.0 essays; 7.0 essays still about 0.6–0.7 low; school essays unchanged; consistency worse (33 of 54, H 37). Cost $13.48 (H $10.10), probably raised by the stop and resume.
  - **D and I both failed to move the 6.5–7.0 under-marking through prompt changes.** H stays the baseline.
- **Calibration (a correction rule after grading): rejected, the grader doesn't separate 6.0–7.0 essays, so no correction rule helps (Jamie, 4 Nov 2026).**
  - No new gradings: new script src/writing/calibration_analysis.py on the H full-set run, Cambridge essays only (38 train, 9 tune); results/calibration_20261104-1455.json. Confusion table and averages in docs/experiments.md.
  - The grader gives examiner 6.0, 6.5 and 7.0 essays nearly the same overall band (averages 6.16, 6.04, 6.31). It separates well at 3.5–5.5 and fairly at 7.5.
  - Best rule on train (add 0.5 when the grader gives 5.0 or above): train within half a band +1 to +2 essays, but exact -2 to -3 and bias -0.19 -> +0.28; tune worse on every measure (within 8 -> 7, exact 4 -> 2, QWK 0.84 -> 0.76).
- Subagents now default to Sonnet (C:\Users\JamieToo\.claude\settings.json, user level, not in the repo); proofreading subagents are always started on Opus, since the proofreading method was validated with Opus.
- **J (contrast examples): rejected, no real change: contrast examples didn't help the grader separate 6.0 from 7.0 on vocabulary or grammar (Jamie, 4 Nov 2026).**
  - build_prototype_prompt.py `--variant J-contrast`: the school examples replaced by a 6.0/7.0 pair of Cambridge train essays per task, each with our own explanation of what separates them on LR and GRA. Everything else identical to H (checked). For testing only. Copy checks passed (descriptors and examiner comments).
  - claude_cli_grader.py leaves out essays a prompt file lists in `example_essay_ids`. compare_claude_runs.py: `--same-essays` (scorecards on the essays graded in every run) and a table of LR and GRA bands for the 6.5–7.5 essays (printed only).
  - Run claude_grading_20261104-2246 (50 candidate essays + 9 model answers), compared with H on the same 50 essays: results/claude_cli_compare_20261104-2306.json. Every measure within run-to-run variation of H; LR and GRA unchanged on 15 of the 18 essays at 6.5–7.5; school essays unchanged. 0 failed, 3 recovered, $8.64.
  - The temporary scratchpad file undermarked.txt (essay extracts) was deleted.
- **Summary: D, I, calibration and J all failed to fix the 6.0–7.0 separation. H stays the baseline and the planned final version** (docs/experiments.md).

### Next session
1. ~~E (cheaper model): H with Sonnet 5.5 instead of Opus 5.5, everything else identical (Jamie, 4 Nov 2026).~~ Done 5 Nov 2026: rejected (see session 14).
2. Awaiting a blind second marking of the 7 school essays before using them to tune anything.
3. Still no Cambridge essays at band 8-9: more books or other sources needed.


## 5 Nov 2026: session 14 (experiment E, cheaper model)

### Done
- **E (Sonnet 5.5 instead of Opus 5.5): rejected: Sonnet 5.5 is clearly less accurate (Cambridge within half a band 74% vs 81–83%, QWK 0.68 vs 0.80), with larger under-marking at 6.5–7.5 and one model answer below 7.0; about half the cost (Jamie, 5 Nov 2026). The final grader stays on Opus 5.5.**
  - build_prototype_prompt.py `--variant E-sonnet`: the proto-v3-H prompts unchanged (same sha), model claude-sonnet-5-5, effort high. claude_cli_grader.py now uses the model named in the prompt file (Opus 5.5 or Sonnet 5.5). (Committed as 16cef21, whose title says "Experiment J" by mistake.)
  - Run claude_grading_20261105-1225 on the full set (54 candidate essays + 9 model answers), compared with H: results/claude_cli_compare_20261105-1242.json. 0 failed, 1 recovered, $5.20 (H $10.10).
  - Sonnet marks lower almost everywhere (Cambridge average -0.45, H -0.17; 7.0 essays -1.1, H -0.85). LR and GRA on the 6.5–7.5 essays went down on 15 of 20 and up on none; the 6.0–7.0 essays are still bunched together. Consistency 33 of 54 (H 37). Model answers average 7.50 (H 8.17); C2023A-Test4-Task1 graded 6.5 once.

- **F (fewer examples): rejected: 2 examples per task are slightly worse on most measures and saved nothing; the final grader keeps all 4 school examples (Jamie, 5 Nov 2026).**
  - build_prototype_prompt.py `--variant F-two`: only the 5.5 and 8.0 school examples per task (FEWER_EXAMPLE_BANDS), word for word as in H; everything else identical (checked).
  - Run claude_grading_20261105-1250 on the full set (stopped at the 5-hour usage limit after 102 of 126 gradings, resumed after the 17:20 reset), compared with H: results/claude_cli_compare_20261105-1821.json. 0 failed, 3 recovered, $10.68 (H $10.10), raised by the stop and resume.
  - Within half a band 37 / 36 of 54 (H 38 / 39), Cambridge 79% / 77% (H 81% / 83%), QWK 0.67 / 0.64 (H 0.70 / 0.72); bands slightly lower; 7.0 essays unchanged; consistency 35 of 54 (H 37).

### Next session
1. ~~B (median of 3) from H's gradings~~ Done 6 Nov 2026 (session 15).
2. Awaiting a blind second marking of the 7 school essays before using them to tune anything.
3. Still no Cambridge essays at band 8-9: more books or other sources needed.

## 6 Nov 2026: session 15 (experiment B, final Writing grader)

### Done
- **B (median of 3): rejected: median of 3 gives no accuracy gain and only a small consistency gain (about 2 essays) at 3x the cost (Jamie, 6 Nov 2026).**
  - 2 new runs with exactly the H setup: claude_grading_20261105-2033 (stopped at the 5-hour usage limit after 104 of 126 gradings, resumed after the reset; $11.95) and claude_grading_20261106-0931 ($8.43). With H's run, 6 gradings per essay.
  - New `src/writing/median_of_3.py`: two medians of 3 (criterion by criterion, one grading from each run), compared with H's single gradings; refuses run files whose setup differs. Results in results/median_of_3_20261106-0952.json.
  - Cambridge within half a band 81% / 85% (H 81% / 83%), QWK 0.80 / 0.83 (H 0.80 / 0.81). Same overall band: medians 47 of 54, H's pair 50, any 2 single gradings 45.3 on average. $0.244 per essay against $0.081.
- **Final Writing grader recorded (Jamie, 6 Nov 2026)** in docs/experiments.md and docs/project-brief.md: H prompt (proto-v3-H), Opus 5.5 at high effort, all 4 school examples per task, a single grading; the app saves results and returns the same result when identical text is resubmitted.
- Test-set check prepared (nothing graded): the test-set essays listed by ID, source and PDF page, with the ones Jamie still needs to check by hand against the page. Found from the IDs and check columns only; the PDF pages from the to-fix lists and from OCR'd heading lines (no essay text read).

### Next session
1. ~~Jamie: check the listed test-set essays against the page, then the final run on the test set (once).~~ Done 6 Nov 2026 (see below).
2. Awaiting a blind second marking of the 7 school essays.
3. Still no Cambridge essays at band 8-9.

### Later on 6 Nov 2026: the final test-set run
- claude_cli_grader.py `--test-set`: the one final run of the chosen grader; grades the test-set essays and model answers only (train and tune dropped instead). school_examples.py `graded_samples()` takes the sets to keep.
- New `src/writing/test_set_check.py`: scores the `--test-set` run (shared scorecard for all, Cambridge and school essays, plus the model answer check); refuses a run that isn't the final grader or holds any train or tune essay. Writes totals only.
- **Final test-set result (run claude_grading_20261106-1423, results/test_set_check_20261106-1428.json):** 10 candidate essays (9 Cambridge, 1 school) + 1 model answer, graded twice.
  - Within half a band 8 of 10 on both gradings, exact 4 and 3, QWK 0.67, average -0.15 / -0.10. Same 4 bands on both gradings 8 of 10. Model answer 7.5 / 8.0 (not flagged). 0 failed. Cost $1.97.
  - The 7.0 essay was graded 1.5 low and the 4.5 essay 1.0 high; the five 6.5 essays were all within half a band.
  - **Caveats:** only 10 essays, mostly 6.5: always guessing 6.5 already gets 7 of 10 within half a band, so this set can't on its own show the grader beats guessing. Consistent with the 54-essay results (Cambridge 81–83% within half a band, guessing 53%).
- docs/claude-grading-summary.md rewritten as the plain-English summary for Jamie's supervisor.

### Next session
1. Share docs/claude-grading-summary.md with the supervisor.
2. Awaiting a blind second marking of the 7 school essays (school band 9s graded about 2 bands lower).
3. Still no Cambridge essays at band 8-9, and very few at 4.0-4.5.
