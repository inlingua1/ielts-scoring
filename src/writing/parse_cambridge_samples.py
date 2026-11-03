"""
Phase 1: turn extracted Cambridge "Sample Writing answers" text into a spreadsheet,
one row per essay.

Input:  two .txt files per book in DATA_DIR/raw/ or a subfolder of it (e.g. raw/cambridge18_academic/):
          cambridge18_academic.txt            sample answers + examiner comments
          cambridge18_academic_questions.txt  the Writing task questions (+ VISUAL: for Task 1)
        (use _gt instead of _academic for General Training books).
        Transcribe from the page images, keeping every candidate error.
        Put a blank line between paragraphs, exactly as on the page.
Output: DATA_DIR/clean/essays_cambridge.xlsx  (sheet "essays" + sheet "how to use")

What the script does NOT do (people must):
  - check the essay text against the page images; transcription errors must be
    fixed, but the candidate's own errors must be kept
  - confirm paragraph breaks

Run from the project folder, with (.venv) active:
    python src/writing/parse_cambridge_samples.py
"""
import argparse
import os
import re
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

HEADER_RE = re.compile(r"^TEST\s+(\d+)\s*,\s*WRITING\s+TASK\s+([12])\s*$", re.I | re.M)
BAND_RE = re.compile(r"achieved\s+a\s+Band\s+(\d(?:\.\d)?)", re.I)
COMMENT_RE = re.compile(r"^Here (?:is the examiner'?s comment|are comments from another examiner):?\s*$", re.I | re.M)
EXAMPLE_RE = re.compile(r"^Example\b[^\n]{0,40}$", re.I | re.M)   # e.g. "Example overview"
PAGE_JUNK_RE = re.compile(r"^\s*(\d{1,4}|Sample Writing answers)\s*$", re.I)
FILE_RE = re.compile(r"^cambridge(\w+?)_(academic|gt)$", re.I)
Q_RE = re.compile(r"^QUESTION:\s*$(.*?)(?:^VISUAL:\s*$(.*))?\Z", re.I | re.M | re.S)

# Patterns that are usually OCR mistakes, not candidate mistakes. Flagged for a person to check.
OCR_PATTERNS = [
    (re.compile(r"\b(?!\d+s\b)(?=\w*\d)(?=\w*[A-Za-z])\w+\b"), "letters and digits mixed"),  # 70s, 1990s are fine
    (re.compile(r"\b(?:[1Il]\s?)?B?OO\b"), "looks like a year read wrongly (e.g. IBOO = 1800)"),
    (re.compile(r"\bIh[a-z]+\b"), "'Ih' at word start (often 'Th')"),
    (re.compile(r"\btg\b"), "'tg' (often 'to')"),
    (re.compile(r"[•|¦]"), "stray symbol"),
    # (?i:...) makes the exception words ignore capitals (e.g. "Modern" at the start of a name).
    (re.compile(r"\b\w*ii\w*\b(?i:(?<!skiing))"), "'ii' may be 'll' (e.g. faiiing = falling)"),
    (re.compile(r"\b\w+rn\b(?i:(?<!return)(?<!modern)(?<!concern)(?<!learn)(?<!turn)(?<!born)(?<!pattern)(?<!western)(?<!eastern)(?<!northern)(?<!southern)(?<!govern)(?<!earn)(?<!burn)(?<!worn)(?<!torn)(?<!morn)(?<!barn)(?<!yarn))"),
     "'rn' may be 'm' (e.g. Farrn = Farm)"),
]

# Flagged words a person has checked against the book and found to be the candidate's real text.
# These are no longer flagged for that essay. Add to this list only after checking the page.
CHECKED_WORDS = {
    "C2016A-Test2-Task2": {"3R"},  # the candidate's "3R" (reduce, reuse, recycle); Jamie, 3 Nov 2026
}


def clean_lines(text):
    """Drop page numbers and running headers left over from the PDF."""
    return "\n".join(l for l in text.splitlines() if not PAGE_JUNK_RE.match(l)).strip()


def paragraphs(raw):
    """Blank lines in the text = paragraph breaks (transcribed text). Otherwise guess."""
    if re.search(r"\n\s*\n", raw.strip()):
        paras = [re.sub(r"\s*\n\s*", " ", p).strip() for p in re.split(r"\n\s*\n", raw.strip())]
        return "\n\n".join(p for p in paras if p), "FROM_TEXT"
    if "\n" not in raw.strip():
        return raw.strip(), "FROM_TEXT"
    return rebuild_paragraphs(raw), "GUESSED"


def rebuild_paragraphs(raw):
    """PDF text is wrapped at a fixed width. A line much shorter than the longest
    line usually ends a paragraph. This is a guess: a person must confirm it."""
    lines = [l.rstrip() for l in raw.splitlines() if l.strip()]
    if not lines:
        return ""
    width = max(len(l) for l in lines)
    paras, cur = [], []
    for l in lines:
        cur.append(l)
        if len(l) < 0.75 * width and re.search(r"[.?!:\"')\]]$|[A-Za-z]$", l):
            paras.append(cur)
            cur = []
    if cur:
        paras.append(cur)
    out = []
    for p in paras:
        s = ""
        for l in p:
            s = s[:-1] + l if s.endswith("-") and not s.endswith(" -") else (s + " " + l if s else l)
        out.append(s.strip())
    return "\n\n".join(out)


def examiner_quotes(comment):
    """Words the examiner quoted from the essay (inside [ ] or ( )), lower-cased.
    A flagged word that the examiner also quoted is probably the candidate's own error."""
    words = set()
    for chunk in re.findall(r"[\[(]([^\[\]()]{1,200})[\])]", comment):
        words.update(w.lower() for w in re.findall(r"[A-Za-z0-9]+", chunk))
    return words


def ocr_flags(essay, quoted, checked=()):
    found = []
    for rx, why in OCR_PATTERNS:
        for m in rx.finditer(essay):
            tok = m.group(0)
            if tok.lower() in quoted or tok in checked:
                continue
            found.append(f"{tok!r}: {why}")
    return "; ".join(dict.fromkeys(found))


def read_questions(path):
    """Questions file: blocks starting 'TEST n, WRITING TASK m', then 'QUESTION:' and optional 'VISUAL:'."""
    qs = {}
    if not path.exists():
        return qs
    text = path.read_text(encoding="utf-8", errors="replace")
    heads = list(HEADER_RE.finditer(text))
    for i, h in enumerate(heads):
        block = text[h.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)].strip()
        m = Q_RE.search(block)
        q, v = (m.group(1).strip(), (m.group(2) or "").strip()) if m else (block, "")
        qs[(h.group(1), h.group(2))] = (q, v)
    return qs


def parse_book(path):
    m = FILE_RE.search(path.stem)
    if not m:
        print(f"SKIPPED {path.name}: name must look like cambridge18_academic.txt or cambridge18_gt.txt")
        return []
    book, module = m.group(1), m.group(2).lower()
    questions = read_questions(path.with_name(path.stem + "_questions.txt"))
    if not questions:
        print(f"  note: no {path.stem}_questions.txt found, question_text will be empty")
    text = clean_lines(path.read_text(encoding="utf-8", errors="replace"))
    heads = list(HEADER_RE.finditer(text))
    rows = []
    for i, h in enumerate(heads):
        block = text[h.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        test, task = h.group(1), h.group(2)
        band = BAND_RE.search(block)
        cm = COMMENT_RE.search(block)
        # The intro is the first line ("This is an answer ... Band 6.0" or "This model has been prepared by an examiner").
        intro_end = block.find("\n", band.end() if band else len(block) - len(block.lstrip()))
        intro = block[:intro_end].lower()
        script_type = "MODEL_ANSWER" if ("model" in intro or "examiner" in intro) else "CANDIDATE"
        problems = []
        if not band and script_type == "CANDIDATE":  # model answers have no band
            problems.append("band not found")
        if not cm and script_type == "CANDIDATE":  # some books print model answers with no comment
            problems.append("examiner comment not found")
        essay_raw = block[intro_end:cm.start() if cm else len(block)].strip()
        comment = block[cm.end():].strip() if cm else ""
        example = ""
        em = EXAMPLE_RE.search(comment)
        if em:  # examiner-written example (e.g. a model overview): NOT part of the candidate's essay
            example = comment[em.end():].strip()
            comment = comment[:em.start()].strip()
        task_type = "T2" if task == "2" else ("T1_ACADEMIC" if module == "academic" else "T1_GT")
        essay, para_source = paragraphs(essay_raw)
        q_text, visual = questions.get((test, task), ("", ""))
        if not q_text:
            problems.append("question not found")
        if task_type == "T1_ACADEMIC" and not visual:
            problems.append("Task 1 VISUAL description missing")
        quoted = examiner_quotes(comment)
        essay_id = f"C{book}{module[0].upper()}-Test{test}-Task{task}"
        rows.append({
            "essay_id": essay_id,
            "source_book": f"Cambridge IELTS {book} {'Academic' if module == 'academic' else 'General Training'}",
            "test": int(test),
            "task_type": task_type,
            "question_id": f"C{book}{module[0].upper()}-Test{test}-Task{task}",
            "question_text": q_text,
            "task1_visual_notes": visual,
            "essay_text": essay,
            "word_count": len(re.findall(r"[A-Za-z0-9'’-]+", essay)),
            "overall_band": float(band.group(1)) if band else None,
            "tr_ta": None, "cc": None, "lr": None, "gra": None,
            "examiner_comment": comment,
            "examiner_example": re.sub(r"\s*\n\s*", " ", example),
            "script_type": script_type,
            "source": "CAMBRIDGE",
            "label_source": "EXAMINER",
            "ocr_flags": ocr_flags(essay, quoted, CHECKED_WORDS.get(essay_id, ())),
            "parse_problems": "; ".join(problems),
            "paragraph_source": para_source,
            "text_checked": "",
            "paragraphs_checked": "",
            "essay_raw": essay_raw,
        })
    print(f"{path.name}: {len(rows)} essays")
    return rows


TO_FILL = ["tr_ta", "cc", "lr", "gra", "text_checked", "paragraphs_checked"]
HELP = [
    ("Column", "What it holds / what to do"),
    ("essay_id, question_id", "Made by the script: book + test + task. Same question = same question_id."),
    ("question_text", "From the _questions.txt file: the task prompt, exactly as in the book."),
    ("task1_visual_notes", "From the VISUAL: part of the questions file: what the chart/table/diagram shows, with all figures. The model cannot see images."),
    ("essay_text", "The candidate's answer with paragraphs rebuilt automatically. Fix OCR errors only; KEEP the candidate's own errors."),
    ("word_count", "Calculated by the script from essay_text."),
    ("overall_band", "The examiner's band for this task."),
    ("tr_ta, cc, lr, gra", "Criterion bands: empty until the per-criterion labelling decision is made."),
    ("examiner_comment", "The examiner's comment, in one paragraph."),
    ("examiner_example", "Examiner-written example text (e.g. a model overview). Never part of the essay."),
    ("script_type", "CANDIDATE or MODEL_ANSWER. Model answers are kept apart from candidate scripts."),
    ("ocr_flags", "Words that look like scanning errors, not candidate errors. Check each against the book."),
    ("parse_problems", "Anything the script could not find. Fix the .txt file and run the script again."),
    ("paragraph_source", "FROM_TEXT = blank lines in the file; GUESSED = rebuilt from line lengths (check these)."),
    ("text_checked", "FILL IN: your initials once essay_text matches the book exactly."),
    ("paragraphs_checked", "FILL IN: your initials once paragraph breaks match the book."),
    ("essay_raw", "The text exactly as extracted, line breaks included. Do not edit."),
    ("", ""),
    ("Yellow columns", "Need a person to fill in. Everything else comes from the script and the .txt files."),
    ("Re-running", "The script rebuilds this file from the .txt files. Save checked work under a different name first."),
]


def write_xlsx(df, out):
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name="essays", index=False)
        pd.DataFrame(HELP[1:], columns=HELP[0]).to_excel(xw, sheet_name="how to use", index=False)
    wb = load_workbook(out)
    yellow = PatternFill("solid", start_color="FFF2CC")
    widths = {"essay_text": 70, "examiner_comment": 60, "examiner_example": 40, "essay_raw": 50,
              "ocr_flags": 40, "question_text": 40, "task1_visual_notes": 35, "source_book": 30}
    ws = wb["essays"]
    for c, col in enumerate(df.columns, start=1):
        letter = ws.cell(1, c).column_letter
        ws.column_dimensions[letter].width = widths.get(col, 14)
        for r in range(1, ws.max_row + 1):
            cell = ws.cell(r, c)
            cell.font = Font(name="Arial", size=10, bold=(r == 1))
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if col in TO_FILL:
                cell.fill = yellow
    ws.freeze_panes = "B2"
    hs = wb["how to use"]
    hs.column_dimensions["A"].width = 24
    hs.column_dimensions["B"].width = 110
    for row in hs.iter_rows():
        for cell in row:
            cell.font = Font(name="Arial", size=10, bold=(cell.row == 1))
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(out)


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.getenv("DATA_DIR"))
    args = ap.parse_args()
    if not args.data_dir:
        sys.exit("DATA_DIR is not set. Add it to .env or pass --data-dir.")
    data = Path(args.data_dir)
    raw, clean = data / "raw", data / "clean"
    clean.mkdir(parents=True, exist_ok=True)
    files = sorted(f for f in raw.rglob("*.txt") if not f.stem.endswith(("_questions", "_extracted")))
    if not files:
        sys.exit(f"No .txt files in {raw}. Put one file per book there, e.g. cambridge18_academic.txt")
    rows = [r for f in files for r in parse_book(f)]
    df = pd.DataFrame(rows)

    dupes = df[df.duplicated("essay_id", keep=False)]
    if not dupes.empty:
        print("\nDUPLICATE essay_id (same book/test/task twice):", ", ".join(dupes.essay_id.unique()))
    short = df[df.word_count <= 20]
    if not short.empty:
        print("\n20 words or fewer (Band 1 rule, check extraction):", ", ".join(short.essay_id))

    out = clean / "essays_cambridge.xlsx"
    write_xlsx(df, out)

    n_cand = (df.script_type == "CANDIDATE").sum()
    n_model = (df.script_type == "MODEL_ANSWER").sum()
    print(f"\nSaved {len(df)} rows ({n_cand} candidate, {n_model} model answers) to {out}\n")
    print("Essays per task type and band:")
    print(pd.crosstab(df.task_type, df.overall_band, margins=True, margins_name="total").to_string())
    print(f"\nEssays with OCR flags to check: {(df.ocr_flags != '').sum()}")
    print(f"Essays with parse problems:     {(df.parse_problems != '').sum()}")
    print(f"Model answers (kept apart):     {(df.script_type == 'MODEL_ANSWER').sum()}")


if __name__ == "__main__":
    main()