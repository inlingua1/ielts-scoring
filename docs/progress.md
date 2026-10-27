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
- Kaggle ruled out (one account per person; a personal account can't be used for school data). Open-model pilot moved to Google Colab's free tier: notebooks/baseline_open_model_colab.ipynb runs Qwen2.5-7B-Instruct in 4-bit on one T4 GPU, with inputs uploaded through Colab's file picker (not Google Drive) and results downloaded at the end. Same rubric prompts, answer checks and output format, so score_open_model_results.py works unchanged. The Kaggle notebook is kept. Not run yet.

**Counts after three books:** 15 scored candidate essays (8 Task 1, 7 Task 2), all between Band 5.0 and 7.0, plus 6 model answers.

### Where I left off
- 2023 and 2024 essays not yet checked word by word against the pages.
- To confirm: Cambridge 2025 Test 4 Task 2 prints "industry. The" or "industry, The".
- More books are available (back to 2001), not yet in raw\.

### Next session
1. In VS Code's terminal: git pull
2. Check the 2023 and 2024 essays word by word against the pages; check all Task 1 figures.
3. Fix any mistakes in the .txt files, then run: python src\writing\parse_cambridge_samples.py
4. Save a checked copy of the spreadsheet as essays_cambridge_checked.xlsx.
5. Add more books to raw\ (one folder per book, trimmed to the Writing questions and Sample Writing answers).

### Open decisions
- Per-criterion labels: teachers score all four, or taken from examiner comments and checked (decide by end of Phase 1).
- Accuracy target: share of essays within half a band of the examiner.
- ~~Confirm the Cambridge permission covers sending essays to outside AI services (before Phase 2).~~ Confirmed by Jamie, 27 Oct 2026.
- What to do with examiner model answers (no band): keep out of training and testing, or use as high-band examples in the prompt.
- Who holds the test set (later).
- Writing band rounding rule (confirm with teachers).
