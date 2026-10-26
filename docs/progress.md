Create docs/progress.md with exactly this content, then stop:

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

### Where I left off
- Cambridge 2023 and 2024 Academic: trimmed PDFs are in raw\, not yet processed.
- To confirm: Cambridge 2025 Test 4 Task 2 prints "industry. The" or "industry, The".

### Next session
1. In VS Code's terminal: git pull
2. In Claude Code: read CLAUDE.md and docs/progress.md, then process 2023 and 2024 using the prompt below.
3. Check every new essay read from an image word by word against the pages; check all Task 1 figures.
4. Fix any mistakes in the .txt files, then run: python src\writing\parse_cambridge_samples.py
5. Save a checked copy of the spreadsheet as essays_cambridge_checked.xlsx.
6. Update this log; git add, commit, push.
7. Take the counts for all three books to the Claude chat to decide: pilot baseline, or process more books.

Prompt for step 2:
"Now process cambridge2024_academic and cambridge2023_academic in DATA_DIR\raw, using exactly the same rules as for cambridge2025_academic. Before transcribing each book, check its PDF for possible missing pages: if a question page's '→ p. ___' reference points to a page that isn't in the PDF, list it and ask me before continuing. Some tasks genuinely have no sample answer. When both are done, run the parser and show me: the counts for all three books; which tasks had no sample answer; the EXTRACTED / READ FROM IMAGE list for the new essays; anything you were unsure about."

### Open decisions
- Per-criterion labels: teachers score all four, or taken from examiner comments and checked (decide by end of Phase 1).
- Accuracy target: share of essays within half a band of the examiner.
- Confirm the Cambridge permission covers sending essays to outside AI services (before Phase 2).
- Who holds the test set (later).
- Writing band rounding rule (confirm with teachers).