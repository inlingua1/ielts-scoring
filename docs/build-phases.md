# IELTS Scoring Model: Build Phases

Oct 26, 2026 · @staffclaude

## Purpose and scope

This document sets out the seven phases needed to build a scoring model that gives consistent, accurate IELTS Writing bands per criterion, then Speaking later. Each phase has its tasks, its output, its test and a gate: the next phase starts only when the gate is met.

- **Scope now:** Writing Task 1 Academic, Task 1 General Training and Task 2, scored on the four official criteria in the band descriptors (updated May 2023).
- **Scope later:** Speaking (Fluency & Coherence, Lexical Resource and Grammatical Range & Accuracy from a transcript; Pronunciation needs audio).
- **Out of scope:** Listening and Reading marking (fixed answer keys, handled by rules) and the 7-day study plan (rule-based).
- **Tools:** VS Code with the Claude Code extension, Git and the private GitHub repository `ielts-scoring` (local copy at `C:\code\ielts-scoring`), Python, and a cloud GPU for training.
- **Output shown to learners:** an estimate, never an official IELTS score.

## Targets and testing rules

Every scoring phase (2 to 5) is measured with the same scorecard, produced by one shared evaluation script in `src/shared/`, so results can be compared directly.

**Targets**

1. **Consistency (fixed):** the same essay gets the same bands on repeat runs.
2. **Accuracy (to confirm):** share of essays within half a band of the examiner. Proposed range 70% to 90%; set after teacher double-marking shows what is realistic.

**Scorecard**

| Measure | What it shows |
| --- | --- |
| Consistency | Share of essays scored identically on two runs |
| Within half a band | Share within 0.5 of the examiner (the accuracy target) |
| Exact match | Share scored exactly as the examiner |
| QWK | Standard 0–1 agreement measure, comparable with published studies |
| Average bias | Whether scores run too high or too low overall |
| Per band | Accuracy at each band level (edges are usually weakest) |
| Per criterion | Which criterion is weakest (once criterion labels exist) |

Reference only: IELTS reports examiner inter-rater reliability of 0.92 for Writing (2024–25, [ielts.org](https://ielts.org/researchers/our-research/test-statistics)). It is a different statistic from QWK.

**Testing rules**

- Improve using the **tuning** set; the **test** set is scored once, at Phase 5, by the developer.
- Report the number of essays next to every result. With 30 test essays, one essay moves a result by more than 3 percentage points.
- Read the essays the model gets most wrong, with a teacher, to find patterns.

## Roles

The product owner builds and trains; the developer checks independently and deploys; teachers provide and review scores.

| Role | Responsible for |
| --- | --- |
| Product owner | Data preparation, baseline, improvements, training experiments, targets, licensing and consent, coordinating teachers, deciding when results go to the supervisor |
| In-house developer | Keeps the held-out test set and runs the final evaluation; reviews code and pull requests; checks security and data privacy; hosts the model; connects it to the app |
| Teachers | Double-marking (30–50 essays), per-criterion labels if chosen, reviewing model scores and feedback |

## Phase 0: Setup

Goal: a working project where Python runs, Claude Code knows the project rules, and nothing private can reach GitHub. Estimated time: half a day.

**Done already**

- [x] Git installed and configured
- [x] Private GitHub repository `ielts-scoring` created and linked
- [x] Folders: `src/writing`, `src/speaking`, `src/shared`, `notebooks`, `results`
- [x] `.gitignore` (data, spreadsheets, audio, `.env`, models) and `README.md` pushed

**To do**

- [x] Install Python 3.11 or 3.12, ticking "Add Python to PATH"
- [x] Install the VS Code Python extension (Microsoft)
- [x] Create a virtual environment: `python -m venv .venv`, activate with `.venv\Scripts\Activate.ps1`, add `.venv/` to `.gitignore`
- [x] Create `requirements.txt` listing the project's libraries
- [x] Write `CLAUDE.md`: project rules Claude Code reads every session (rubric rules, never commit data, split by question, targets)
- [x] Store API keys in `.env` only
- [ ] Invite the developer as a collaborator on GitHub
- [x] Set up the data folder outside the repository (school OneDrive or SharePoint, access limited to owner and developer)

**Test:** a small script runs and prints the Python version; `git status` shows no data files.

**Gate to Phase 1:** environment works; developer has access; data folder exists.

## Phase 1: Data

Goal: a clean, checked dataset split into training, tuning and test sets. This phase decides the ceiling for every later phase. Estimated time: days to weeks, depending on whether the essays are digital, scanned or on paper.

**Dataset columns (one row per essay)**

| Column | Example |
| --- | --- |
| `essay_id` | W2-0001 |
| `task_type` | T1\_ACADEMIC, T1\_GT or T2 |
| `question_id` | Q-T2-014 (same question = same ID) |
| `question_text` | The task prompt |
| `essay_text` | The answer, exactly as written, errors kept |
| `word_count` | Calculated by script |
| `overall_band` | Examiner's band |
| `tr_ta`, `cc`, `lr`, `gra` | Criterion bands, if labelled |
| `examiner_comment` | Text of the comment |
| `script_type` | CANDIDATE or MODEL\_ANSWER |
| `source` | CAMBRIDGE or STUDENT |
| `label_source` | EXAMINER, TEACHER or DERIVED |

**Tasks**

1. Extract essays to text. Digital PDFs: script. Scanned pages: OCR script, then check.
2. Spot-check at least 10% against the originals, character by character. OCR must not correct students' errors.
3. Label examiner-written model answers separately from candidate scripts.
4. Run the check script: duplicates, missing bands, essays of 20 words or fewer, mismatched task types.
5. Count essays per task type and per band; flag thin bands.
6. Teacher double-marking: two teachers score the same 30–50 essays separately. Their agreement sets a realistic accuracy target.
7. Decide per-criterion labels (see Open decisions).
8. Split by question: about 70% training, 15% tuning, 15% test. All essays answering one question go in the same set. The developer keeps the test set.

**Prompt for Claude Code:** "Write a script that loads the essay spreadsheet from the data folder, checks it for problems, prints counts per task type and band, and splits it by question into train, tune and test files."

**Test:** check script reports no errors; spot-checked essays match the originals; no question appears in more than one set.

**Gate to Phase 2:** counts known; test set handed to the developer; permission confirmed for sending essays to an external API.

## Phase 2: Baseline

Goal: measure how well a large model scores essays with the rubric alone, with no training. Every later option must beat this. Estimated time: 2–4 days once data is ready.

**How it works:** the model receives the task-specific band descriptors, a few example essays with their bands, and the new essay, and returns the four criterion bands in a fixed JSON format, such as `{"TR":6,"CC":6,"LR":5,"GRA":6}`.

**Rules the prompt must enforce**

- A script must fully fit the positive features of a band to get it.
- Bolded negative features limit the rating.
- 20 words or fewer = Band 1; copied rubric is discounted.
- Task 1 is scored on Task Achievement; Task 2 on Task Response.
- Criteria are whole bands; Writing overall weights Task 2 double.

**Tasks**

1. Start with a pilot of about 20 training essays to check the pipeline.
2. Run the scorer on the tuning set twice, with randomness off (temperature 0) and a fixed model version.
3. Optionally compare two providers (for example Claude and one other).
4. Produce the full scorecard and save it to `results/`.

**Prompt for Claude Code:** "Write a baseline scorer that sends each essay with the rubric to the API at temperature 0, saves the four bands as JSON, runs twice, and reports the scorecard."

**Test:** the scorecard, with the number of essays scored.

**Gate to Phase 3:** baseline numbers recorded. There is no pass mark; these are the numbers to beat.

## Phase 3: Improve without training

Goal: close as much of the gap as possible before any training. If these steps reach the targets, Phase 4 may not be needed. Estimated time: 1–2 weeks.

Try one technique at a time and re-score the tuning set after each, keeping only what helps.

| Technique | What it does | Cost |
| --- | --- | --- |
| Score each criterion separately | One call per criterion, using only that criterion's descriptor | 4× calls |
| Anchor essays | Fixed example essays at each band in every prompt | Longer prompts |
| Evidence before score | Model quotes the essay and names the descriptor feature, then gives the band | Longer replies; evidence reused for feedback |
| Several runs, take the median | Smooths out odd results | 3–5× calls |
| Calibration | A small correction learned from the tuning set fixes systematic bias (for example always half a band low) | Very low |

**Test:** scorecard on the tuning set after each change, compared with the baseline.

**Gate to Phase 4:** if the targets are met, skip to Phase 5. If not, record which criteria and bands still fall short; that tells Phase 4 what to fix.

## Phase 4: Training

Goal: train models on the scored essays and keep one only if it beats the best result from Phases 2–3 on the tuning set. Estimated time: 2–4 weeks. Below about 100 essays per task type, fine-tuning is risky; consider more data first.

**Options**

| Option | What it is | Strengths | Weaknesses |
| --- | --- | --- | --- |
| A. Encoder fine-tune | A model that reads text and outputs scores (DeBERTa, ModernBERT and similar) | Identical output every time; cheap; fast | Writes no feedback; older encoders cut off long essays (about 512 tokens) |
| B. Small language model with LoRA | An open model (Qwen, Llama, Gemma, Phi or Mistral families) trained to output the bands | Can explain its score; version under your control | More setup; randomness must be switched off |
| C. Managed fine-tuning | A provider trains its own model on your uploaded data | Least technical work | Data goes to the provider; dependence on them |
| D. Feature-based model | Statistics on measured features: length, error rate, vocabulary range, linkers | Very explainable | Weak alone; useful as an extra signal |
| E. Combination | Combines A, B or D with the calibrated baseline | Often the most accurate | More parts to maintain |

Recommended: try A and B on the same data; consider E if both are close.

**Where training runs**

| Option | Cost | Note |
| --- | --- | --- |
| Google Colab | Free tier; paid for better GPUs | Easiest start; data stored by Google |
| Kaggle Notebooks | Free weekly GPU hours | Data stored by Kaggle |
| Rented GPU (RunPod, Lambda and similar) | Pay per hour | Cheap for short runs |
| Azure ML, AWS or Google Cloud | Pay per use | Best if the school already has a contract |

**Workflow:** Claude Code writes the training script in the repository; push to GitHub; the GPU machine pulls and runs it; results return to `results/`.

**Prompt for Claude Code:** "Write a training script that fine-tunes \[model\] with LoRA on train.jsonl to output four criterion bands as JSON, evaluates on tune.jsonl, and saves the scorecard."

**Test:** scorecard on the tuning set, including consistency on two runs.

**Gate to Phase 5:** one candidate chosen (trained or not), with its full scorecard.

## Phase 5: Compare and final check

Goal: an honest, independent result for the supervisor. Estimated time: about 1 week.

1. Put every option's tuning-set scorecard side by side: baseline, calibrated baseline, Phase 3 best, encoder, small model, combination.
2. Choose the simplest option that meets the targets.
3. The developer runs the chosen option once on the held-out test set, from a clean copy of the repository, and checks the code.
4. Teachers read the 10 essays with the largest errors and note any pattern.
5. Write a one-page results summary: scorecard, number of essays, known weaknesses, recommendation.

**Test:** test-set scorecard produced by the developer.

**Gate to Phase 6:** targets met on the test set, and the supervisor approves. If not, return to Phase 1 (more or better data) or Phase 3.

## Phase 6: Feedback layer and deployment

Goal: learners receive the bands with per-criterion feedback in the format designed in prototype v8. Estimated time: 3–6 weeks, mostly developer work.

**Feedback, for each criterion**

- The band, and what the writing shows, quoting it
- What is holding it back: the next band's features it lacks
- One or two actions to reach the next band (for Coherence & Cohesion: structure, paragraphing, linking)
- A before/after rewrite of a sentence from the learner's own text
- A practice question of the same task type and topic

The scorer produces the bands; a larger model writes the feedback from the bands, the descriptors and the essay.

**Tasks**

1. Build the feedback generator; check quotes match the essay exactly.
2. Teachers review a sample of 30 or more against a checklist: matches the score, quotes correctly, clear next steps, learner-friendly.
3. Developer hosts the scorer, connects it to the app, and adds logging.
4. Pilot with a small group of students; teachers check a share of live scores.
5. Teacher corrections become new training data.

**Test:** teacher checklist pass rate; live-score spot checks.

**Gate to launch:** teachers approve the feedback; pilot results meet the targets.

## Later: Speaking

Speaking follows the same seven phases once Writing is live, reusing the shared evaluation code in `src/shared/`. It differs in three ways.

| Criterion | Input needed | Approach |
| --- | --- | --- |
| Lexical Resource | Transcript | Same methods as Writing |
| Grammatical Range & Accuracy | Transcript | Same methods as Writing |
| Fluency & Coherence | Transcript plus timing (pauses, speed, repetition) | Transcript scoring plus audio features |
| Pronunciation | Audio | Specialist service or own model; decide after testing |

- **Data:** recordings with examiner or teacher scores; consent needed for every student recording; audio never committed to Git.
- **Rubric rule:** candidates are rated on average performance across all parts of the test.
- **Extra step:** speech-to-text accuracy must be checked, because transcription errors look like grammar or vocabulary errors.

## Open decisions and risks

**Decisions needed**

- [ ] **Per-criterion labels (before Phase 1 ends):** teachers score the four criteria, or criterion scores are drawn from examiner comments and checked by teachers. Cambridge data has overall bands only.
- [ ] **Accuracy target (before Phase 2):** share of essays within half a band of the examiner.
- [ ] **Data processing permission (before Phase 2):** confirm the Cambridge permission covers sending essays to external APIs and cloud GPUs.
- [ ] **Student consent (before using own students' essays).**
- [ ] **Writing rounding rule:** confirm with teachers how task and Writing bands are rounded.

**Risks**

| Risk | Effect | Mitigation |
| --- | --- | --- |
| Too few essays, especially at high and low bands | Model memorises rather than learns | Count early; add own students' essays; rely on baseline plus calibration |
| Same question in training and test sets | Results look better than reality | Split by question |
| OCR or typing errors in essays | Model learns from text the student never wrote | Spot-check against originals |
| Model answers mixed with candidate scripts | Skews the top bands | Label `script_type` |
| Public datasets with unclear licence or score origin | Legal risk; copies another scorer | Use only to practise the pipeline, never to train |
| Provider updates a hosted model | Scores drift | Fix the model version; re-run the scorecard after any change |
| Repeated testing on the test set | Over-optimistic result | Developer runs it once |
