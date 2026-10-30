"""
Phase 1, step 1 of 3: pull the raw text out of one book's trimmed PDF.

Page by page:
  - selectable text is read with pdfplumber;
  - large images with no text behind them (scanned essays, scanned pages) are
    rendered and read with Tesseract OCR;
  - a page with no text and no images is rendered whole and OCR'd.
Text and OCR pieces are put back in top-to-bottom order.

Output: DATA_DIR/raw/<book>_extracted.txt
  Each page starts with a line like
      ===== PAGE 12 | text =====
      ===== PAGE 13 | text + OCR (1 image) =====
      ===== PAGE 14 | OCR (whole page) =====
  and each OCR'd piece sits between "--- OCR start ---" and "--- OCR end ---".
  Blank lines = paragraph breaks (from line spacing or from Tesseract).

Next step: src/writing/build_book_txt.py turns this file into the parser's input files.

Needs Tesseract (winget install UB-Mannheim.TesseractOCR). If it is not on PATH,
set TESSERACT_CMD in .env to the full path of tesseract.exe.

Run from the project folder, with (.venv) active:
    python src/writing/extract_book_text.py cambridge2020_academic
"""
import argparse
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

import pdfplumber
from dotenv import load_dotenv

DPI = 300
PSM = "4"                        # Tesseract layout mode: 4 = one column of text of varying sizes
MIN_IMAGE_SHARE = (0.35, 0.06)   # OCR an image only if at least 35% of page width and 6% of page height
MAX_WORDS_BEHIND_IMAGE = 20      # more text-layer words than this inside an image = it already has text
PARA_GAP = 1.3                   # a line gap this many times the usual gap = new paragraph (Cambridge 2022: 1.38)


def find_tesseract():
    for c in (os.getenv("TESSERACT_CMD"), shutil.which("tesseract"),
              Path(os.getenv("LOCALAPPDATA", "")) / "Programs/Tesseract-OCR/tesseract.exe",
              Path("C:/Program Files/Tesseract-OCR/tesseract.exe")):
        if c and Path(c).is_file():
            return str(c)
    sys.exit("Tesseract not found. Install it (winget install UB-Mannheim.TesseractOCR) "
             "or set TESSERACT_CMD in .env.")


def ocr(tesseract, pil_image, tmp):
    png = Path(tmp) / "ocr.png"
    pil_image.save(png)
    out = subprocess.run([tesseract, str(png), "stdout", "-l", "eng", "--psm", PSM],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    # Tesseract leaves runs of blank lines; keep at most one (= a paragraph break).
    lines, blank = [], False
    for l in out.splitlines():
        if l.strip():
            lines.append(l.rstrip())
            blank = False
        elif lines and not blank:
            lines.append("")
            blank = True
    return "\n".join(lines).strip()


def text_lines(page, skip_boxes):
    """Text-layer lines outside the OCR'd images, with a blank line where the gap is large."""
    lines = [l for l in page.extract_text_lines(return_chars=False)
             if not any(inside(l, b) for b in skip_boxes)]
    gaps = [b["top"] - a["top"] for a, b in zip(lines, lines[1:]) if b["top"] > a["top"]]
    usual = statistics.median(gaps) if gaps else 0
    out = []
    for i, l in enumerate(lines):
        if i and usual and l["top"] - lines[i - 1]["top"] > PARA_GAP * usual:
            out.append((l["top"], ""))
        out.append((l["top"], l["text"]))
    return out


def inside(obj, box):
    cx, cy = (obj["x0"] + obj["x1"]) / 2, (obj["top"] + obj["bottom"]) / 2
    return box[0] <= cx <= box[2] and box[1] <= cy <= box[3]


def extract_page(page, tesseract, tmp):
    """Returns (label, text) for one page."""
    pw, ph = float(page.width), float(page.height)
    px0, ptop, px1, pbottom = page.bbox   # usually (0, 0, pw, ph), but some PDFs start above 0
    words = page.extract_words()
    boxes = []
    for im in page.images:
        box = (max(im["x0"], px0), max(im["top"], ptop), min(im["x1"], px1), min(im["bottom"], pbottom))
        if box[2] - box[0] < MIN_IMAGE_SHARE[0] * pw or box[3] - box[1] < MIN_IMAGE_SHARE[1] * ph:
            continue
        if sum(inside(w, box) for w in words) > MAX_WORDS_BEHIND_IMAGE:
            continue
        boxes.append(box)

    if not words and not boxes:     # nothing selectable and no image objects: OCR the whole page
        boxes = [tuple(page.bbox)]
    whole = boxes == [tuple(page.bbox)] or (len(boxes) == 1 and
                                          (boxes[0][2] - boxes[0][0]) * (boxes[0][3] - boxes[0][1]) > 0.8 * pw * ph)

    pieces = text_lines(page, boxes)
    for box in boxes:
        img = page.crop(box).to_image(resolution=DPI).original
        txt = ocr(tesseract, img, tmp)
        pieces.append((box[1], "--- OCR start ---\n" + txt + "\n--- OCR end ---"))
    pieces.sort(key=lambda p: p[0])     # stable: text before OCR at the same height

    if not boxes:
        label = "text"
    elif whole:
        label = "OCR (whole page)"
    else:
        label = f"text + OCR ({len(boxes)} image{'s' if len(boxes) > 1 else ''})"
    return label, "\n".join(p[1] for p in pieces).strip()


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("book", help="folder name under DATA_DIR/raw, e.g. cambridge2020_academic")
    ap.add_argument("--data-dir", default=os.getenv("DATA_DIR"))
    args = ap.parse_args()
    if not args.data_dir:
        sys.exit("DATA_DIR is not set. Add it to .env or pass --data-dir.")
    raw = Path(args.data_dir) / "raw"
    pdfs = sorted((raw / args.book).glob("*.pdf"))
    if len(pdfs) != 1:
        sys.exit(f"Expected exactly one PDF in {raw / args.book}, found {len(pdfs)}.")
    tesseract = find_tesseract()

    out = raw / f"{args.book}_extracted.txt"
    parts, ocr_pages = [], []
    with pdfplumber.open(pdfs[0]) as pdf, tempfile.TemporaryDirectory() as tmp:
        for n, page in enumerate(pdf.pages, start=1):
            label, text = extract_page(page, tesseract, tmp)
            if "OCR" in label:
                ocr_pages.append(f"{n} ({label})")
            parts.append(f"===== PAGE {n} | {label} =====\n{text}\n")
        n_pages = len(pdf.pages)
    out.write_text("\n".join(parts), encoding="utf-8")

    print(f"{pdfs[0].name}: {n_pages} pages -> {out}")
    print(f"OCR'd pages ({len(ocr_pages)}): {', '.join(ocr_pages) or 'none'}")


if __name__ == "__main__":
    main()
