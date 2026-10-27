"""
Read the official Writing band descriptors (DATA_DIR/reference/ielts_writing_band_descriptors.pdf)
into one text table per task, for the scoring prompt.

Bolded text in the PDF ("negative features that will limit a rating") is kept as **bold**,
so the model can see which features cap a band.
"""
import re

import pdfplumber

CRITERIA_T1 = ["Task Achievement", "Coherence & Cohesion", "Lexical Resource", "Grammatical Range & Accuracy"]
CRITERIA_T2 = ["Task Response"] + CRITERIA_T1[1:]


def _cell_text(page, bbox):
    """Words in one table cell, with runs of bold words wrapped in **...**."""
    if bbox is None:
        return ""
    # A character belongs to the cell that holds its centre (cell borders overlap slightly).
    x0, top, x1, bottom = bbox
    inside = lambda o: o.get("object_type") != "char" or (
        x0 <= (o["x0"] + o["x1"]) / 2 <= x1 and top <= (o["top"] + o["bottom"]) / 2 <= bottom)
    words = page.filter(inside).extract_words(extra_attrs=["fontname"])
    out, bold_run = [], []
    for w in words:
        if "Bold" in w["fontname"]:
            bold_run.append(w["text"])
            continue
        if bold_run:
            out.append("**" + " ".join(bold_run) + "**")
            bold_run = []
        out.append(w["text"])
    if bold_run:
        out.append("**" + " ".join(bold_run) + "**")
    return re.sub(r"\s+", " ", " ".join(out)).strip()


def load_descriptors(pdf_path):
    """Returns {"T1": {band: {criterion: text}}, "T2": {...}} for bands 9 to 0."""
    result = {"T1": {}, "T2": {}}
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page = page.dedupe_chars()  # some text is drawn twice in the PDF
            head = page.extract_text() or ""
            task = "T1" if "Writing Task 1 Band Descriptors" in head else (
                "T2" if "Writing Task 2 Band Descriptors" in head else None)
            tables = page.find_tables()
            if not task or not tables:
                continue
            criteria = CRITERIA_T1 if task == "T1" else CRITERIA_T2
            for row in tables[0].rows[1:]:  # row 0 = criterion names
                band_text = _cell_text(page, row.cells[0]).strip("* ")
                if not band_text.isdigit():
                    continue
                result[task][int(band_text)] = {
                    c: _cell_text(page, cell) for c, cell in zip(criteria, row.cells[1:])}
    for task in result:
        missing = [b for b in range(10) if b not in result[task]]
        if missing:
            raise ValueError(f"Band descriptors for {task}: bands {missing} not found in {pdf_path}")
    return result


def descriptors_text(table):
    """One task's descriptors as plain text, highest band first."""
    lines = []
    for band in sorted(table, reverse=True):
        lines.append(f"BAND {band}")
        for criterion, text in table[band].items():
            if text:
                lines.append(f"- {criterion}: {text}")
        lines.append("")
    return "\n".join(lines).strip()
