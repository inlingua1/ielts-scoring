"""
Phase 1, step 2 of 3: turn a book's extracted text into the parser's two input files.

Input:  DATA_DIR/raw/<book>_extracted.txt   (from src/writing/extract_book_text.py)
Output: DATA_DIR/raw/<book>/<book>.txt            sample answers + examiner comments
        DATA_DIR/raw/<book>/<book>_questions.txt  the Writing questions (VISUAL: left empty)
        DATA_DIR/raw/<book>/<book>_to_fix.md      what needs a person (line numbers only)

How it finds things:
  - questions: each "WRITING TASK m" before the sample answers; the k-th Task 1 is Test k.
    The question runs from "You should spend about ..." to "Write at least N words."
  - answers: "TEST n, WRITING TASK m" headings; the first paragraph is the intro
    ("... achieved a Band 6.5 score." or "This model has been prepared by an examiner ...");
    the essay runs to "Here is the examiner's comment:" (or "Here are comments from
    another examiner:"); the comment runs to the next heading.
  - running headers, page numbers and page markers are dropped.
Text is kept exactly as extracted, except curly quotes become straight quotes.
Anything it cannot place goes in the to-fix list, by line number in the extracted file.

Step 3: fix the to-fix items in the two .txt files, then run
    python src/writing/parse_cambridge_samples.py

Run from the project folder, with (.venv) active:
    python src/writing/build_book_txt.py cambridge2020_academic
"""
import argparse
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

PAGE_RE = re.compile(r"^===== PAGE (\d+) \| (.*) =====$")
OCR_MARK_RE = re.compile(r"^--- OCR (start|end) ---$")
ANSWER_HEAD_RE = re.compile(r"^\s*TEST\s*(\d+)\s*[,.]?\s*WRITING\s+TASK\s*([12])\b", re.I)
TASK_HEAD_RE = re.compile(r"^\s*WRITING\s+TASK\s*([12])\S?\s*$", re.I)    # \S?: OCR noise, e.g. "TASK 14" (Cambridge 2010)
TEST_HEAD_RE = re.compile(r"^\s*Test\s+(\d)\s*$", re.I)
SPEND_RE = re.compile(r"^[\W_]*You should spend about", re.I)    # OCR may add a stray mark
WRITE_LEAST_RE = re.compile(r"(Write at least \d+ words\.?)\s*[\W_]{0,3}\s*$", re.I)   # OCR may add a stray mark
BAND_RE = re.compile(r"achieved\s+a\s+Band\s+\d(?:\.\d)?", re.I)
MODEL_RE = re.compile(r"model has been prepared by an examiner", re.I)
COMMENT_INLINE_RE = re.compile(r"(Here (?:is the examiner'?s comment|are comments from another examiner)\s*:?)", re.I)
INTRO_END_RE = re.compile(r"achieved\s+a\s+Band\s+\d(?:\.\d)?\s+score\.|one example out of many possible approaches\.", re.I)
COMMENT_RE = re.compile(r"^\s*Here (?:is the examiner'?s comment|are comments from another examiner)\s*:?\s*$", re.I)
# Page furniture: page numbers, running headers, watermarks, side tabs, website footers,
# and the SAMPLE ANSWER / MODEL ANSWER labels of older books.
JUNK_RE = re.compile(r"^\s*(\d{1,4}|Sample Writing answers|Writing|Test\s+\d|@\w+|[\W_]{1,3}"
                     r"|(?:Model and sample answers for)?\s*Writing tasks|Model and sample answers for"
                     r"|SAMPLE ANSWER|MODEL ANSWER|.*\bwww\.\s*\S+.*"
                     r"|.{0,30}\b[\w-]+\.(?:edu\.\w{2}|com|net|org|vn)\b.{0,30})\s*$", re.I)

QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def load_lines(path):
    """[(line_no, page, text)] without page and OCR marker lines."""
    out, page = [], 0
    for n, l in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        m = PAGE_RE.match(l)
        if m:
            page = int(m.group(1))
            out.append((n, page, None))     # None = page break
        elif not OCR_MARK_RE.match(l):
            out.append((n, page, l.translate(QUOTES).rstrip()))
    return out


def tidy(lines, fix, where):
    """Drop page furniture and page breaks. A blank line next to a page break is not
    trusted as a paragraph break: it is kept only if the text before the break ends a
    sentence, and added to fix as (line_no, message) for checking either way."""
    out = []      # (line_no, page, text)
    pending_break = None
    for n, p, t in lines:
        if t is None:
            pending_break = (n, p)
            continue
        if JUNK_RE.match(t):
            continue
        if not t.strip():
            if out and out[-1][2] != "" and pending_break is None:
                out.append((n, p, ""))
            continue
        if pending_break and out:
            prev = out[-1] if out[-1][2] else out[-2]
            ends = bool(re.search(r"[.?!:\"')]$", prev[2]))
            if out[-1][2] == "":
                out.pop()
            if ends:
                out.append((n, p, ""))
            fix.append((n, f"{where}: text continues from page {prev[1]} to page {p} "
                           f"(extracted line {n}); {'new paragraph assumed' if ends else 'same paragraph assumed'}, check"))
        pending_break = None
        out.append((n, p, t))
    while out and out[-1][2] == "":
        out.pop()
    while out and out[0][2] == "":
        out.pop(0)
    return out


def as_paragraphs(lines):
    """Join wrapped lines; one paragraph per line, blank line between (questions file format)."""
    paras, cur = [], []
    for _, _, t in lines:
        if t:
            cur.append(t.strip())
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    return "\n\n".join(paras)


def find_questions(lines, fix):
    """{(test, task): question text}."""
    heads = [i for i, (_, _, t) in enumerate(lines) if t and TASK_HEAD_RE.match(t)]
    qs, test = {}, 0
    for k, i in enumerate(heads):
        n, page, t = lines[i]
        task = TASK_HEAD_RE.match(t).group(1)
        if task == "1":
            test += 1
        elif test == 0:
            test = 1
        where = f"Questions Test {test} Task {task} (page {page}, extracted line {n})"
        # A "Test n" running header on the same page should agree with the count.
        shown = {TEST_HEAD_RE.match(x).group(1) for _, pg, x in lines if x and pg == page and TEST_HEAD_RE.match(x)}
        if shown and str(test) not in shown:
            fix.append(f"{where}: page header says Test {', '.join(sorted(shown))}; check the test number")
        end = heads[k + 1] if k + 1 < len(heads) else len(lines)
        block = lines[i + 1:end]
        s = next((j for j, (_, _, x) in enumerate(block) if x and SPEND_RE.match(x)), None)
        e = next((j for j, (_, _, x) in enumerate(block) if x and WRITE_LEAST_RE.search(x)), None)
        if s is None or e is None or e < s:
            fix.append(f"{where}: could not find the question between 'You should spend about' "
                       f"and 'Write at least N words.'; type it in by hand")
            text = ""
        else:
            breaks = []
            q = block[s + 1:e + 1]
            ln, pg, last = q[-1]
            q[-1] = (ln, pg, last[:WRITE_LEAST_RE.search(last).end(1)])
            text = as_paragraphs(tidy(q, breaks, where))
            fix.extend(m for _, m in breaks)
        if (test, task) in qs:
            fix.append(f"{where}: Test {test} Task {task} found twice; the second one was used")
        qs[(test, task)] = text
    return qs


def find_answers(lines, fix):
    """[(test, task, intro, essay, comment_marker, comment)] in book order."""
    heads = [i for i, (_, _, t) in enumerate(lines) if t and ANSWER_HEAD_RE.match(t)]
    out = []
    for k, i in enumerate(heads):
        n, page, t = lines[i]
        hm = ANSWER_HEAD_RE.match(t)
        test, task = int(hm.group(1)), hm.group(2)
        where = f"Answer Test {test} Task {task} (page {page}, extracted line {n})"
        rest = t[hm.end():].strip()
        if rest and not JUNK_RE.match(rest):    # a watermark next to the heading is fine
            fix.append(f"{where}: extra text after the heading on the same line; check")
        end = heads[k + 1] if k + 1 < len(heads) else len(lines)
        breaks = []
        block = tidy(lines[i + 1:end], breaks, where)

        # Intro = first paragraph, cut after its last sentence: OCR sometimes runs the
        # essay's first line into it.
        j = next((j for j, (_, _, x) in enumerate(block) if not x), len(block))
        intro = " ".join(x.strip() for _, _, x in block[:j])
        body = block[j + 1:]
        cut = INTRO_END_RE.search(intro)
        comment_first = None
        if cut and intro[cut.end():].strip():
            rest = intro[cut.end():].strip()
            inline = COMMENT_INLINE_RE.match(rest)
            if inline:      # older books: "... score. Here is the examiner's comment:" then comment, then essay
                comment_first = (inline.group(1), rest[inline.end():].strip())
            else:
                body = [(block[0][0], block[0][1], rest), (block[0][0], block[0][1], "")] + body
                fix.append(f"{where}: essay started on the intro's line; split after the intro sentence, check the first paragraph")
            intro = intro[:cut.end()]
        if not (BAND_RE.search(intro) or MODEL_RE.search(intro)):
            fix.append(f"{where}: first paragraph is not a recognised intro "
                       f"('achieved a Band ...' or 'model has been prepared by an examiner'); check")

        c = next((j for j, (_, _, x) in enumerate(body) if x and COMMENT_RE.match(x)), None)
        if comment_first:
            # The comment is taken to be the first paragraph after the intro; the essay is the rest.
            e = next((j for j, (_, _, x) in enumerate(body) if not x), len(body))
            marker = comment_first[0]
            comment = ([(0, 0, comment_first[1])] if comment_first[1] else []) + body[:e]
            essay = body[e + 1:]
            fix.append(f"{where}: comment comes before the essay; the first paragraph after the intro was "
                       f"taken as the comment, check where the essay starts")
            comment_end = body[e - 1][0] if e else 0
            fix.extend(m for ln, m in breaks if ln > comment_end)
        elif c is None and MODEL_RE.search(intro):
            fix.append(f"{where}: model answer has no examiner comment (none found in the book)")
            essay, marker, comment = body, "", []
            fix.extend(m for _, m in breaks)
        elif c is None:
            fix.append(f"{where}: no \"Here is the examiner's comment:\" line found; essay and comment not split")
            essay, marker, comment = body, "Here is the examiner's comment:", []
            fix.extend(m for _, m in breaks)
        else:
            essay, marker, comment = body[:c], body[c][2].strip(), body[c + 1:]
            # Page breaks matter only inside the essay; comment paragraphs are joined anyway.
            fix.extend(m for ln, m in breaks if ln < body[c][0])
        while essay and not essay[-1][2]:
            essay.pop()
        for ln, pg, x in essay:     # short leftovers inside an essay are usually OCR noise
            if x and len(x.strip()) <= 3 and not re.search(r"[A-Za-z]{2}", x):
                fix.append(f"{where}: very short line inside the essay (extracted line {ln}, page {pg}); "
                           f"OCR noise or real text?")
        if not any(x for _, _, x in essay):
            fix.append(f"{where}: essay is empty")
        out.append((test, task, intro, "\n".join(x for _, _, x in essay),
                    marker, "\n".join(x for _, _, x in comment if x)))
    seen = [(a[0], a[1]) for a in out]
    for d in sorted({s for s in seen if seen.count(s) > 1}):
        fix.append(f"Answer Test {d[0]} Task {d[1]} appears more than once; remove the extra one by hand")
    return out, (heads[0] if heads else len(lines))


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("book", help="e.g. cambridge2020_academic")
    ap.add_argument("--data-dir", default=os.getenv("DATA_DIR"))
    ap.add_argument("--out-dir", help="write here instead of DATA_DIR/raw/<book>/ (for testing)")
    ap.add_argument("--overwrite", action="store_true", help="replace existing .txt files (they may hold hand fixes)")
    args = ap.parse_args()
    if not args.data_dir:
        sys.exit("DATA_DIR is not set. Add it to .env or pass --data-dir.")
    raw = Path(args.data_dir) / "raw"
    src = raw / f"{args.book}_extracted.txt"
    if not src.exists():
        sys.exit(f"{src} not found. Run src/writing/extract_book_text.py {args.book} first.")
    out_dir = Path(args.out_dir) if args.out_dir else raw / args.book
    answers_f = out_dir / f"{args.book}.txt"
    questions_f = out_dir / f"{args.book}_questions.txt"
    fix_f = out_dir / f"{args.book}_to_fix.md"
    if not args.overwrite and (answers_f.exists() or questions_f.exists()):
        sys.exit(f"{answers_f.name} or {questions_f.name} already exists in {out_dir} and may hold "
                 f"hand fixes. Use --overwrite to replace them.")

    lines = load_lines(src)
    fix = []
    answers, first_answer = find_answers(lines, fix)
    questions = find_questions(lines[:first_answer], fix)
    if not answers:
        fix.append("No 'TEST n, WRITING TASK m' headings found: nothing in the answers file")

    # Questions file: every question found, Task 1 with an empty VISUAL: for a person to describe.
    q_parts = []
    for (test, task), text in sorted(questions.items()):
        part = f"TEST {test}, WRITING TASK {task}\nQUESTION:\n{text}\n"
        if task == "1":
            part += "VISUAL:\n"
        q_parts.append(part)
    a_parts = [f"TEST {t}, WRITING TASK {k}\n{intro}\n{essay}\n" + (f"{marker}\n{comment}\n" if marker else "")
               for t, k, intro, essay, marker, comment in answers]
    for t, k, *_ in answers:
        if (t, k) not in questions:
            fix.append(f"Answer Test {t} Task {k} has no matching question; type the question in by hand")
    visual = [f"Test {t}" for (t, k) in sorted(questions) if k == "1" and (t, "1") in {(a[0], a[1]) for a in answers}]
    if visual:
        fix.append(f"VISUAL: describe the Task 1 chart/diagram, with all figures, by hand for {', '.join(visual)}")

    out_dir.mkdir(parents=True, exist_ok=True)
    answers_f.write_text("\n".join(a_parts), encoding="utf-8")
    questions_f.write_text("\n".join(q_parts), encoding="utf-8")
    fix_f.write_text(f"# {args.book}: needs a person\n\nLine numbers refer to {src.name}.\n\n"
                     + "".join(f"- {f}\n" for f in fix), encoding="utf-8")

    n_model = sum(bool(MODEL_RE.search(a[2])) for a in answers)
    print(f"Questions found: {len(questions)} -> {questions_f}")
    print(f"Sample answers found: {len(answers)} ({len(answers) - n_model} candidate, {n_model} model answers) -> {answers_f}")
    print(f"\nNeeds a person ({len(fix)}), also saved to {fix_f}:")
    for f in fix:
        print(f"  - {f}")


if __name__ == "__main__":
    main()
