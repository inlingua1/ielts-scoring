# Project brief: IELTS software (prototype v8 → MVP planning)

## Current stage (updated 23 Oct 2026)
- Moving from PROTOTYPE to MVP planning, following supervisor feedback.
- Prototype v9 (27 Oct 2026) is the reference build: https://claude.ai/artifact/TmPbz1ZJ31a9C7Wk3TwJBJ
  - v9 changes: Writing scores the learner's own answer with live AI (4 criteria, v8 feedback layout, labelled as an unvalidated estimate); the unchanged sample answer keeps its pre-written feedback; 20 words or fewer = Band 1 without AI; quotes and corrections are checked against the learner's text; "Score it again" for consistency checks; mock results use live bands once feedback is opened. This live scorer is a prompt, not the MVP scoring model.
- It is MY artifact (shared as "Anyone with the link"). Read it with the Artifact tool (action "read") before changing it, then update that same artifact. Do NOT rebuild from scratch.
- It declares the "sample" runtime capability for live AI. Check capabilities before changing any live-AI code.
- The MVP needs its own backend (hosted scoring model, real accounts). The artifact cannot host a trained model.
- This brief + the prototype are the source of truth; the build notes are the history. If they conflict, ask me.
- 29 Oct 2026: testing whether Claude can mark Writing accurately with the rubric and examples (no training) before building the app. See "MVP scoring plan".
- FOCUS NOW: Writing, Listening, Reading. Speaking (scoring and review) comes later.

## How to work with me
- I'm the product owner/project lead. I own this project end to end. I have a tech background.
- Ask me questions when something is unclear. DO NOT assume.
- Keep explanations simple and concise. Don't introduce lots of new options at once.
- Agile: features must be justified by evidence, not built just because they were thought of.
- Give critical feedback. Fact-check and research. Don't adopt an idea just because I suggest it.
- Number each new prototype iteration (v8, v9…) and keep a short list of what changed.

## Roles (MVP)
- Product owner (me): prepare and clean data, train and run experiments, set targets, sort out licensing and consent, coordinate teacher reviews, decide when results are ready for my supervisor.
- In-house developer: independent final check. Keeps the held-out test set and re-runs the evaluation; reviews code; checks security and data privacy; hosts the model; connects it to the app.
- Teachers: score essays (including double-marking), review the model's scores and feedback.

## Context
- I work at a language school running IELTS courses: Intensive, Standard/Accelerated, Private Individual (1:1).
- The director wants OUR OWN IELTS software instead of paying for others', covering what NovaIELTS offers PLUS explainable extras that use our teachers' expertise. Future: subscription revenue.
- Prototype stage done: built for my supervisor to judge whether it's worth developing. Now planning the MVP.
- Consultation with teachers/students still to happen, using the prototype.

## NovaIELTS vs our software (IMPORTANT)
- NovaIELTS is a SEPARATE vendor-made platform, used ONLY as a feature reference.
- Our product is NEW and SEPARATE. Never use the NovaIELTS name, its "Nova" tutor name, branding or content.
- Product name shown: "IELTS software prototype".
- All passages, questions, scripts and wording shown in the product are ORIGINAL (no NovaIELTS content, no real Cambridge material shown to users: copyright, and the product will be shared and sold).
- Cambridge material for TRAINING the scoring model: PERMISSION CONFIRMED by owner (23 Oct 2026). Keep a written copy on file; check it covers commercial model training and hosting. Still never shown to users.

## IELTS basics
- Listening (~30 min, 4 parts, 40 qns, audio once), Reading (60 min, 3 passages, 40 qns), Writing (60 min, Task 1 + Task 2; Task 2 counts double), Speaking (11–14 min, 3 parts).
- L/R raw scores convert to bands via tables; W/S scored on 4 criteria. Overall = average of 4, rounded to nearest half band.
- Academic vs General Training: Listening/Speaking same; Reading/Writing differ (GT Task 1 = letter). Life Skills out of scope.

## Users and logins
- Demo login page with Student and Teacher roles, plus "Create an account" (subscription service with independent sign-up). Plan/pricing = placeholder, ONLY on the sign-up page. Nothing is checked or stored. Teacher sign-up asks for optional school/organisation.
- STUDENT sidebar: Dashboard, Practice, Mock tests, Strategy Lessons, Assistant.
- TEACHER sidebar: Class dashboard, Strategy Lessons, Test preview.

## What NovaIELTS has (reference only) and what we learned
- Dashboard with target band + exam date, diagnostic mock, 7-day plan; Practice by section/part; Mock tests in real conditions; review with explanations + audio replay + transcript; detailed Writing/Speaking feedback; essay grading.
- Problems found: two overlapping chat features (AI Tutor + Learning Agent) that confuse users and gave different answers; generic tutor advice; review without the question visible; highlighting/notes only in Mock Writing; notes panel blocks writing; unclear effect of target band/exam date; no definitions or in-context help; typed and spoken Speaking assessed the same; Academic-only; no progress over time; no teacher features.
- Owner confirmed: NovaIELTS shows past Speaking responses as text only (no playback).

## Competitor summary
- Official (IDP, British Council IELTS Ready, Cambridge books): win on authenticity and price.
- Teacher-created (IELTS Liz, IELTS Simon, E2): win on trust and explaining "why".
- AI platforms (PREP, Speechful, TestGlider, HeyHi): mocks, AI scoring, AI tutor, study plans are EXPECTED, not differentiators.
- Our open space: an AI practice platform with our teachers' expertise built in.
- Fact-check: "General Training practice isn't widely available" is too strong (official free GT practice, Cambridge GT books and courses exist). Real gap: several AI platforms are Academic-only (TestGlider states this; NovaIELTS appeared Academic-only). Check in consultation how many of our students take GT.

## MVP scoring plan (NEW, 23 Oct 2026)
- Why: supervisor feedback. Reverses prototype decision 1 (essay grading removed).
- Scope: WRITING FIRST (Task 1 Academic, Task 1 GT, Task 2). Speaking later: Fluency & Coherence, Lexical Resource and Grammar can be scored from a transcript; Pronunciation needs audio (specialist service or own model, decide later) and stays "To validate".
- Rubric: the official band descriptors in the project folder (Writing, updated May 2023; Speaking). Rules the model must follow:
  - A script must fully fit the positive features of a band to get it.
  - Bolded negative features limit the rating.
  - Responses of 20 words or fewer = Band 1; copied rubric is discounted.
  - Task 1 = Task Achievement; Task 2 = Task Response; plus Coherence & Cohesion, Lexical Resource, Grammatical Range & Accuracy.
  - Writing overall: Task 2 counts double.
  - Speaking: rated on average performance across all parts.
- Targets:
  1. Consistency (owner requirement): the same essay gets the same score on repeat runs.
  2. Agreement with teachers: proposed "within half a band most of the time". Exact figure TO CONFIRM. Consistent but wrong is not acceptable.
  3. Band range (decided 27 Oct 2026): the scorer keeps the official 0–9 scale, including the Band 1 and Band 0 rules, but accuracy matters most for bands 4–9, the range expected from our students. The scorecard shows how many essays we have at each band from 4 to 9, so data gaps are visible.
- Reference benchmark: IELTS reports examiner inter-rater reliability of 0.92 (Writing) and 0.90 (Speaking) for 2024–25 (ielts.org test statistics). Different statistic from QWK, so used as a reference only.
- Data available:
  - Cambridge samples: overall band + examiner comment + sample answer. NO per-criterion scores. Permission confirmed.
  - Cambridge essays = MAIN training data (owner decision). Own students' essays with teacher scores = extra data. Consent and anonymisation TO CONFIRM.
  - If any samples are examiner-written model answers rather than candidate scripts, label them separately.
  - Examiner model answers (decided 28 Oct 2026; e.g. Cambridge 2023, "prepared by an examiner as an example of a very good answer"): no band label, never used as training data, kept out of the scorecard. Used as a separate sanity check: every scoring run also scores them and reports their bands in their own section, flagging any with an overall band below 7.0. May later be used as feedback examples.
- Implication: this data can teach the OVERALL band. Per-criterion bands need either (a) teachers adding the 4 criterion scores, or (b) criterion scores drawn from examiner comments and checked by teachers. TO DECIDE.
- Steps:
  1. Define the output (bands per criterion per task, following the rubric rules above).
  2. Clean and organise data: one row per essay (task type, question, essay, scores, comment); remove names.
  3. Count essays per band and task type; flag thin bands.
  4. Two teachers score the same 30–50 essays separately to find the human ceiling.
  5. Split into training / tuning / held-out test. The developer keeps the test set.
  6. Baseline first: large model + rubric + a few examples, no training, run twice on the test set.
  7. Fine-tune a model; keep it only if it beats the baseline on the same test set.
  8. Measure: repeat consistency, share within half a band of teachers, results per criterion, too generous/harsh at any band.
  9. Feedback layer: explains the score in the rubric's wording with evidence from the essay; teachers review a sample before learners see it.
     Feedback must: cover ALL 4 criteria for the task's rubric; be written so learners understand it and know what to do next (band + evidence from essay, what's missing for the next band, 1–2 actions incl. structure/paragraphing/linking under C&C, a rewritten example from their own essay); then suggest a practice question of the same task type/topic.
  10. Pilot; teachers check a share of live scores; corrections become new training data.
- CHANGE OF DIRECTION (29 Oct 2026): first find out whether Claude can already mark accurately enough with the rubric and a few marked examples (no training), before anyone builds the real app. Tested with Claude Code on the owner's subscription; the real app would need the paid API or a hosted model. Colab/Qwen notebooks kept, unused.
  - First result (29 Cambridge train + tune essays, bands 3.5–7.5, 2 runs, Opus 5.5 with 6 examples): within half a band of the examiner 79–83%, exact 28–31%, QWK 0.72–0.76 (always guessing 6.0: 62% within, QWK 0). Same overall band on both runs for 27 of 29. Marks about a third of a band too low on average, most at 6.5–7.5; never more than half a band too high. Model answers all 7.0 or above. Feedback useful but usually too long. Verdict: promising, not proven. Limits: small sample, nothing at 8+, Cambridge samples may be in Claude's training data, overall bands only. Summary: docs/claude-grading-summary.md.
- Small language model: a candidate for SCORING, NOT decided. Evidence: fine-tuned small models have beaten larger untuned models on essay scoring; prompting alone gave only moderate agreement with IELTS examiners. Decide on our own test results.
- Scores are shown as estimates, never as official IELTS scores.

## Decisions built into the prototype (v7, updated in v8)
1. Essay grading: REMOVED in v7 (crowded, cheap category, e.g. Writing9 ~$5.2k MRR/~587 subs; IELTS Ready ties AI writing feedback to its own mocks; a 2025 study found ChatGPT IELTS Task 2 scores differed significantly from human raters; doesn't use our teacher-expertise differentiator). → REVERSED for the MVP (see MVP scoring plan).
2. Reading in-depth flow: ORIGINAL Cambridge-style passage "The Ice King" (623 words), 13 questions (Q1–7 True/False/Not Given, Q8–13 Multiple choice), real-test instructions, 20-minute timing. Each question type links to its own full Strategy Lesson. (Shorter than a real passage, ~700–900 words; not listed as a changed feature in the NovaIELTS comparison.)
3. Side-by-side review with "Show in passage" evidence and ✓/✗ icons. v8: leaving a review for a lesson keeps it exactly as it was (scroll position, selected question, open assistant chat); a "Back to my review" bar sits at the top of the lesson. Practice page shows "Review your answers" for the last Reading and Listening attempt, so learners never redo a section just to review it.
4. Test tools VISIBLE on every test screen (Practice and Mock) in a labelled "Test tools" group: Highlighter toggle, Notes, Text size. Highlighting on Reading passage + questions, Listening questions (+ transcript after submit), Writing task prompt, Speaking questions. Learning aids in a separate dashed group, Practice only. Mock hides learning aids. Highlighter on/off carries across test screens; highlights reset when leaving a test.
5. Help pop-up "What does this mean?": Reading (each question) and Writing (task question, Task 1 Academic/GT and Task 2), Practice only. NOT in Listening or Speaking (short questions; competes with audio; in the real Speaking test learners can ask for repetition and the Part 3 examiner can rephrase; the Assistant covers word meanings). Writing help only rephrases the task, never suggests ideas or structure. Validate in consultation whether learners use it. Dotted-word definitions: Reading only.
6. ONE Assistant (replaces NovaIELTS's two chat features), in ALL practice sections:
   - During practice: strategy for that task, explain any word/phrase, answer questions about the section. NEVER gives or hints at answers. Off in Mock tests.
   - After submitting (Practice and Mock): explains mistakes (Listening via transcript), explains Writing/Speaking feedback scores, plus "Personalised feedback on my answers" using the learner's actual answers.
   - HYBRID AI: pre-written strategy explanations, mistake/score explanations, quizzes and lesson links are fixed; typed questions and Personalised feedback use live AI (viewer allows it on first use; uses the viewer's own Claude usage), falling back to pre-written replies if unavailable. Shows a note that live AI can make mistakes.
   - Assistant page with section tabs; uses latest results or sample results.
7. Strategy Lessons: full lessons for True/False/Not Given, Multiple choice distractors, Listening distractors, Task 2 essay types, Speaking Part 1: extending your answers. Others (e.g. Matching headings, Sentence and summary completion, Form completion, Task 1 overview sentence, Part 2 planning, Part 3 extending answers) are placeholders.
8. Student dashboard: target band + exam date drive a countdown and gap bars; RULE-BASED 7-day plan and "Recommended next" (chosen over AI for explainability and a consistent demo):
   - Weak areas ranked: Reading T/F/NG and MCQ by share missed; Listening by answers missed (and distractors); Writing and Speaking by band gap to target.
   - Before any practice, the sample diagnostic (12 Oct) is used; after each practice, that section's latest result replaces it.
   - Plan: top 3 weak areas get a Strategy Lesson then practice; remaining days fill from biggest band gaps; day 7 = mock. Completed lessons become "Lesson done. Now practise".
   - Every plan item and recommendation shows WHY.
   - Section bands still come from the latest mock/diagnostic.
   - Progress chart; Academic/GT toggle.
9. Class dashboard (teacher): 3 sample classes (IELTS Intensive · Oct 2026; IELTS Standard / Accelerated · Evening; Private Individual 1:1), bands, weak areas linked to lessons.
10. Listening Part 1 built. v8: spelling counts, as in the real test (misspelled = wrong; British and American spellings both accepted). Near-miss spellings are flagged "Spelling: [word]" with an explanation, still scored wrong. Audio uses browser computer-generated voices (quality depends on device). Mock plays once; Practice allows stop/replay; review has "Replay Q1–Q5". Real recordings for MVP.
11. Writing: movable/hideable notes, help pop-up, sample feedback. v8: feedback is PER CRITERION and task-specific (Task 1 Academic, Task 1 GT, Task 2), each with: band, what the writing shows (quoting it), what's holding it back (next band's features), how to reach the next band (incl. structure/paragraphing/linking under C&C), corrections or vocabulary upgrades where relevant, a before/after example from the learner's own text, and "Practise next" questions of the same type and topic. Criteria shown in whole bands; task estimate = average of 4 criteria rounded to nearest half band (rounding rule TO CONFIRM). Sample answers pre-loaded so they match the sample feedback. In the prototype, Writing feedback scores are SAMPLE scores; live AI explains/personalises but does not re-score. MVP replaces these with the trained scoring model.
12. Speaking Part 1 built. Spoken by default; typed as backup, assessed differently: Fluency shown as "Coherence (partial)", Pronunciation "not assessed", result labelled a partial estimate. Pronunciation shown as "To validate" on spoken feedback. Playback of own recording is SIMULATED (real recording for MVP).
13. Mock tests with a reminder line (complete without dictionary/other help). v8: full mock runs Listening (~30 min) → Reading (60 min) → Writing (60 min) back to back with no breaks; time-up auto-submits and moves on; Exit needs a second press. Results page: raw scores for partial L/R, Writing estimate (Task 2 double), Speaking "not taken yet" (same day vs separate session still to decide).
14. One-passage set shows raw score only, no band estimate.
15. Results kept only for the current visit (no accounts stored), so the plan resets on reload.

## Other decisions
- Prototype grader prompt (31 Oct 2026): the band criteria and rating rules are summarised in our own words, never copied from the official descriptors (the build refuses to save if any 6 consecutive words match). The school examples' teachers' explanations are kept in their original wording, including phrases that match the descriptors (owner decision, 31 Oct 2026).
- Grader prompt proto-v3-H (2 Nov 2026): proto-v2 plus one rule that each criterion is judged on its own (experiment H in docs/experiments.md). It replaced proto-v2 as clean\prototype_grader_prompt.json; proto-v2 is kept as prototype_grader_prompt_proto-v2.json.
- Final Writing grader (6 Nov 2026, Jamie; experiments A–J in docs/experiments.md): the H prompt (proto-v3-H), Opus 5.5 at high effort, all 4 school examples per task, a single grading per essay. The app saves each result and returns the same result when identical text is resubmitted. Rejected: cheaper model (less accurate), fewer examples (slightly worse), median of 3 (no accuracy gain, small consistency gain, 3x the cost), and prompt changes and a correction rule for the 6.5–7.0 under-marking (no real change).
- Final test-set result (6 Nov 2026, run once): 10 candidate essays (9 Cambridge, 1 school), 8 of 10 within half a band on both gradings, exact 3–4, QWK 0.67; same 4 bands on both gradings for 8 of 10; the model answer 7.5–8.0. The 7.0 essay was graded 1.5 low, the 4.5 essay 1.0 high. Caveats: only 10 essays, mostly 6.5, so always guessing 6.5 gets 7 of 10; the test set can't on its own show the grader beats guessing. Consistent with the 54-essay practice-set results (Cambridge 81–83% within half a band, guessing 53%, QWK 0.80). Supervisor summary: docs/claude-grading-summary.md.
- Recommended app safeguards (6 Nov 2026): show a band range for middle bands (6.0–7.0 blur together), teacher review for essays graded 6.0 or above, the same result for identical resubmissions. Running cost about $0.08 per essay on Opus 5.5 before prompt caching; the app needs the paid API and a server.
- School essays for grading (3 Nov 2026, Jamie): the files in DATA_DIR\raw\schoolsamples_academic are graded and scored like Cambridge essays (never used as prompt examples). Each has question_id SCHOOL-<file name> (e.g. SCHOOL-T1_band9.0_03), since each essay has its own question, and goes into train / tune / test by that ID. Their bands come from teachers, not examiners.
- TO VALIDATE: pronunciation assessment; whether learners use the help pop-up.
- UNPARKED: teacher scoring. Previously parked as too much teacher time; now needed for training labels, double-marking (30–50 essays) and reviewing model scores.

## Open questions (MVP)
- Per-criterion labels: teachers score the 4 criteria, or extract from examiner comments + teacher check?
- Exact agreement target.
- Student consent and data protection for our own essays.
- How many essays per task type and per band.
- AI-generated essays: NOT used for training (owner agreed). Possible use: test cases only, after a teacher confirms bands.
- Follow-up practice questions: owner has Cambridge papers and practice exam papers. Does the permission cover SHOWING questions (or close adaptations) to users? If not, AI writes ORIGINAL questions of the same type/topic, teacher-checked. Who owns the practice exam papers? TO CONFIRM.
- Writing score rounding: criteria in whole bands (secondary sources; official IELTS says criteria count equally and Task 2 counts double). Task/Writing rounding rule TO CONFIRM with teachers.
- Mock test: Listening → Reading → Writing back to back (no breaks, as in the real test). Speaking straight after vs separate session: owner to weigh.

## Design (built into v7)
- Feel: exam-like yet encouraging and friendly; pastel. Laptop/desktop first. Light AND dark mode.
- Left sidebar navigation. Test screens: sidebar hidden, full-width, plain and minimal like the real computer-delivered test (neutral colours, Arial).
- Fonts: headings Lexend; body Source Sans 3; test screens Arial.
- Pastels for backgrounds/highlights; deep shades for text and buttons. Right/wrong always show ✓/✗ icons as well as colour.
- Palette (Lavender and peach), light / dark:
  - Page #FAF8FD / #17151E; cards #FFFFFF / #211E2B; lines #E7E2F0 / #34304A
  - Main pastel #E8E1F7 (text #3E2F70) / #2E2846 (text #E8E1F7); tint #F3EFFB / #262236; mid lavender #A994DB
  - Buttons #6A55A8 (white text) / #C9BBF0 (text #2A1F55)
  - Encouragement #FDE2CF (text #7A3E12) / #4A2E1C (text #FDE2CF), ★ icon, no border
  - Correct #DFF2E1 (text #1B5E20) / #1E3A22 (text #B7E4BD), ✓
  - Incorrect #FDE3E1 (text #8C1D18, border #C0392B) / #4A1F1D (text #FBC9C4, border #C4554D), ✗
  - Evidence highlight #FFF1C9 (text #5A4300) / #4A3F14 (text #FBE7A6)
  - Body text #2A2733, muted #6B6878 / #ECEAF2, muted #B3AFC0
  - Test screens: background #FFFFFF / #1B1A20; panels #F6F6F8 / #24232A; lines #D9D9DF / #3A3942; text #1F1F24 / #E9E8EE; muted #5E5E68 / #A9A8B3

## Next steps (start here)
1. Resolve the open questions above, starting with per-criterion labels.
2. Prepare the data (steps 1–5 of the MVP scoring plan).
3. Writing grader: final version chosen and run once on the test set (6 Nov 2026, see Other decisions; docs/claude-grading-summary.md). Next: supervisor review of the summary; blind second marking of the school essays; our own students' essays double-marked by teachers on all four criteria; more essays at bands 4.0–4.5 and 8–9.
4. For prototype changes: read the v8 artifact, ask me what to change, update the same artifact, then list what changed (v9).
