# Project: IELTS scoring model (MVP)

## Goal
Score IELTS Writing (later Speaking) on the four official criteria, consistently and accurately.
Targets: same essay -> same bands on repeat runs; share within half a band of the examiner (target TO CONFIRM).

## Data rules (never break)
- Essay data lives OUTSIDE this repository, in the folder named by DATA_DIR in .env. Never copy data into the repo.
- Never commit data, spreadsheets, audio, .env or model files.
- Split by question_id: all essays for one question go in the same set (train/tune/test).
- Never read or use the test set. The developer holds it and runs it once at the end.
- Keep essay text exactly as written, errors included. Never correct it.
- Struck-through text: crossed-out words in a candidate's essay are removed. In examiner comments, struck-through words are kept, marked as [struck: word].

## Rubric rules (official band descriptors, Writing May 2023)
- Task 1 = Task Achievement; Task 2 = Task Response; plus Coherence & Cohesion, Lexical Resource, Grammatical Range & Accuracy.
- Criteria are whole bands 0-9. A script must fully fit a band's positive features to get it.
- Keep the full 0-9 scale (including the Band 1 and Band 0 rules), but accuracy matters most for bands 4-9, our students' range.
- Bolded negative features cap the rating. 20 words or fewer = Band 1. Copied rubric is discounted.
- Writing overall: Task 2 counts double. Speaking: average performance across all parts.
- Output format: {"TR_TA": int, "CC": int, "LR": int, "GRA": int}

## Scoring runs
- Temperature 0, fixed model version, saved in the results file.
- Every scoring run reports the scorecard: consistency, within half a band, exact match, QWK, average bias, per band, per criterion, and the number of essays (including how many at each band from 4 to 9).
- Examiner model answers (script_type MODEL_ANSWER): no band, never training data, never in the scorecard. Every scoring run also scores them in a separate "model answer check" section and flags any overall band below 7.0. May later be used as feedback examples.
- Shared evaluation code lives in src/shared/.

## Working with me
- I have a tech background but am new to ML. Explain changes simply and briefly.
- Ask before installing new packages or changing the folder structure.
- Python scripts go in src/writing, src/speaking or src/shared; results go in results/.

## Where to find context
- docs/project-brief.md: the product, decisions made, open questions and the MVP scoring plan. Read it at the start of new work.
- docs/build-phases.md: the seven build phases, their tasks, tests and gates.
- Band descriptors (the official rubric): DATA_DIR/reference/ (Writing updated May 2023; Speaking). Use these as the source of truth for scoring rules.
- Format examples for transcribed Cambridge samples: DATA_DIR/examples/.
