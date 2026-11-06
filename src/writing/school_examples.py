"""
The school's own marked example essays, used to calibrate the grader (claude_cli_grader.py --examples school).

They live in DATA_DIR/examples_school/, one .txt file per essay, filled in from _TEMPLATE.txt (see _INSTRUCTIONS.txt).
Files whose names start with "_" are not examples and are skipped.

Run this file to check the folder before a grading run:
    python src/writing/school_examples.py            # report per task: bands covered, missing or incomplete fields
    python src/writing/school_examples.py --setup    # create the folder with the template and instructions
                                                     # (--setup --overwrite replaces old copies of both)
"""
import argparse
import os
import re
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))  # so "shared" can be imported
from shared.split import split_of  # noqa: E402

FOLDER = "examples_school"
# School essays that are graded and scored (never prompt examples): same file format as the examples.
# question_id = SCHOOL-<file name> (Jamie, 3 Nov 2026): each school essay has its own question.
SAMPLES_FOLDER = Path("raw") / "schoolsamples_academic"
TASK_TYPES = ("T1_ACADEMIC", "T2")
SOURCES = ("TEACHER_WRITTEN", "STUDENT_WITH_CONSENT")
TARGET_BANDS = (4.0, 5.5, 7.0, 8.0)  # 4 per task, at about these bands
NEAR = 0.5                           # "about": a band within this of a target counts for it

# One-line fields ("NAME: value") and text sections (a "NAME:" line, then the text up to the next section)
FIELDS = ("TASK_TYPE", "OVERALL_BAND", "SOURCE")
SECTIONS = ("QUESTION", "VISUAL", "ESSAY", "TEACHER_EXPLANATION")
PLACEHOLDER_RE = re.compile(r"<[^<>\n]{3,}>")  # template hints like <write the question here>

TEMPLATE = """\
TASK_TYPE: <T1_ACADEMIC or T2>
OVERALL_BAND: <0-9 in half bands, e.g. 5.5>
SOURCE: <TEACHER_WRITTEN or STUDENT_WITH_CONSENT>

QUESTION:
<the full task question, as given to the student>

VISUAL:
<Task 1 only: describe the chart, table, map or diagram with every figure and label; mark read-off values as approximate. For Task 2 leave this section empty.>

ESSAY:
<the essay exactly as written: keep every spelling, grammar and punctuation error; leave out crossed-out words; one blank line between paragraphs; no names>

TEACHER_EXPLANATION:
<why the essay gets this band, in terms of the band descriptors (a few sentences up to a paragraph per criterion)>
"""

INSTRUCTIONS = """\
SCHOOL EXAMPLE ESSAYS: HOW TO FILL THEM IN

These essays show the grader how our teachers apply the IELTS band descriptors.
The grader uses them when it is run with --examples school.

TARGET
4 essays per task (Task 1 Academic and Task 2), at about bands 4, 5.5, 7 and 8.

ONE FILE PER ESSAY
1. Copy _TEMPLATE.txt and rename the copy:
       <task>_band<band>_<two-digit number>.txt
   for example  T1_band5.5_01.txt   T2_band7.0_01.txt   T2_band4.0_02.txt
   Task is T1 (Academic Task 1) or T2. Write the band with one decimal place.
2. Replace every <...> hint with the real content. Delete the hint brackets.
3. Save as plain text (UTF-8). In Notepad: File > Save as > Encoding: UTF-8.

THE FIELDS
- TASK_TYPE: T1_ACADEMIC or T2.
- OVERALL_BAND: the band for this task, 0-9 in half bands (e.g. 6.5).
- SOURCE: TEACHER_WRITTEN (a teacher wrote it to show the band) or STUDENT_WITH_CONSENT
  (a real student's essay, used with the student's written consent).
- QUESTION: the full question as the student saw it.
- VISUAL: Task 1 only. Describe the chart/table/map/diagram with all figures and labels,
  and mark values read off a graph as approximate. Leave it empty for Task 2.
- ESSAY: exactly as written. Keep every error; never correct anything. Leave out crossed-out
  words. One blank line between paragraphs.
- TEACHER_EXPLANATION: why the essay gets this band, using the descriptors' terms.

NAMES REMOVED
No student names, teacher names, class names or anything else that identifies a student.

DO NOT USE
Essays from Cambridge books or other published material, or any essay in the test set.

CHECK
When files are added or changed, run:
    python src/writing/school_examples.py
It lists the bands covered per task and any missing or incomplete fields. The grader refuses
to start with --examples school until every file passes.
"""


def folder(data_dir):
    return Path(data_dir) / FOLDER


def read_example(path):
    """(dict of fields and sections, list of problems) for one file."""
    values, problems, section = {}, [], None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"^([A-Z_]+):(.*)$", line)
        if m and m.group(1) in FIELDS and section is None:
            values[m.group(1)] = m.group(2).strip()
        elif m and m.group(1) in SECTIONS and not m.group(2).strip():
            section = m.group(1)
            values[section] = []
        elif section:
            values[section].append(line)
        elif line.strip():
            problems.append(f"line not understood before the first section: {line.strip()[:40]!r}")
    for s in SECTIONS:
        values[s] = "\n".join(values.get(s, [])).strip()
        values[s] = re.sub(r"\n{3,}", "\n\n", values[s])

    for name in FIELDS + SECTIONS:
        if PLACEHOLDER_RE.search(values.get(name, "")):
            problems.append(f"{name}: template hint <...> still there")
    task = values.get("TASK_TYPE", "")
    if task not in TASK_TYPES:
        problems.append(f"TASK_TYPE missing or not one of {', '.join(TASK_TYPES)}")
    band = values.get("OVERALL_BAND", "")
    try:
        b = float(band)
        if not (0 <= b <= 9 and b * 2 == int(b * 2)):
            raise ValueError
        values["OVERALL_BAND"] = b
    except ValueError:
        problems.append("OVERALL_BAND missing or not 0-9 in half bands")
        values["OVERALL_BAND"] = None
    if values.get("SOURCE") not in SOURCES:
        problems.append(f"SOURCE missing or not one of {', '.join(SOURCES)}")
    for s in ("QUESTION", "ESSAY", "TEACHER_EXPLANATION"):
        if not values[s]:
            problems.append(f"{s} missing")
    if task == "T1_ACADEMIC" and not values["VISUAL"]:
        problems.append("VISUAL missing (needed for Task 1)")
    if task == "T2" and values["VISUAL"]:
        problems.append("VISUAL should be empty for Task 2")
    values["word_count"] = len(values["ESSAY"].split())

    name = re.fullmatch(r"(T1|T2)_band(\d(?:\.\d)?)_\d{2}", path.stem)
    if not name:
        problems.append("file name should look like T1_band5.5_01.txt or T2_band7.0_02.txt")
    else:
        if task and {"T1": "T1_ACADEMIC", "T2": "T2"}[name.group(1)] != task:
            problems.append("file name and TASK_TYPE give different tasks")
        if values["OVERALL_BAND"] is not None and float(name.group(2)) != values["OVERALL_BAND"]:
            problems.append("file name and OVERALL_BAND give different bands")
    return values, problems


def load_examples(data_dir):
    """{file name: (values, problems)} for every example file, in name order."""
    return {p.name: read_example(p) for p in sorted(folder(data_dir).glob("*.txt")) if not p.name.startswith("_")}


def usable_examples(data_dir):
    """{task type: [values, ...] sorted by band}, or exits if any file has a problem or a task has none."""
    found = load_examples(data_dir)
    bad = {f: p for f, (_, p) in found.items() if p}
    if bad:
        sys.exit(f"{len(bad)} school example file(s) have problems. Run: python src/writing/school_examples.py")
    out = {t: sorted((v for v, _ in found.values() if v["TASK_TYPE"] == t), key=lambda v: v["OVERALL_BAND"])
           for t in TASK_TYPES}
    empty = [t for t, v in out.items() if not v]
    if empty:
        sys.exit(f"No school examples for {', '.join(empty)} in {folder(data_dir)}")
    return out


def graded_samples(data_dir, sets=("train", "tune")):
    """The school essays to grade, one row per essay, in the Cambridge spreadsheet's columns.
    Only the given sets are kept, as soon as the files are read: the test set only for the final test-set run.
    Exits if any file has a problem."""
    rows, bad = [], {}
    for p in sorted((Path(data_dir) / SAMPLES_FOLDER).glob("T*.txt")):
        if p.stem == "template":
            continue
        v, problems = read_example(p)
        if problems:
            bad[p.name] = problems
            continue
        qid = f"SCHOOL-{p.stem}"
        rows.append({"essay_id": qid, "question_id": qid, "split": split_of(qid), "script_type": "CANDIDATE",
                     "source": "SCHOOL", "task_type": v["TASK_TYPE"], "question_text": v["QUESTION"],
                     "task1_visual_notes": v["VISUAL"], "essay_text": v["ESSAY"],
                     "word_count": len(re.findall(r"[A-Za-z0-9'’-]+", v["ESSAY"])),  # as parse_cambridge_samples
                     "overall_band": v["OVERALL_BAND"]})
    if bad:
        sys.exit(f"School sample file(s) with problems in {Path(data_dir) / SAMPLES_FOLDER}: {bad}")
    df = pd.DataFrame(rows)
    return df[df.split.isin(sets)].reset_index(drop=True)


def setup(data_dir, overwrite=False):
    f = folder(data_dir)
    f.mkdir(exist_ok=True)
    for name, text in (("_TEMPLATE.txt", TEMPLATE), ("_INSTRUCTIONS.txt", INSTRUCTIONS)):
        p = f / name
        if p.exists() and not overwrite:
            print(f"kept (already there): {p}")
        else:
            print(f"{'replaced' if p.exists() else 'created'}: {p}")
            p.write_text(text, encoding="utf-8")


def report(data_dir):
    f = folder(data_dir)
    if not f.is_dir():
        sys.exit(f"{f} does not exist. Run: python src/writing/school_examples.py --setup")
    found = load_examples(data_dir)
    print(f"School examples in {f}: {len(found)} file(s)\n")
    for t in TASK_TYPES:
        files = {n: (v, p) for n, (v, p) in found.items() if v.get("TASK_TYPE") == t}
        ok = sorted(v["OVERALL_BAND"] for v, p in files.values() if not p)
        print(f"{t}: {len(ok)} complete (target {len(TARGET_BANDS)}), bands: {', '.join(f'{b:.1f}' for b in ok) or 'none'}")
        for target in TARGET_BANDS:
            near = [b for b in ok if abs(b - target) <= NEAR]
            print(f"  about {target:.1f}: {', '.join(f'{b:.1f}' for b in near) if near else 'MISSING'}")
        for n, (v, _) in files.items():
            print(f"  {n}: band {v['OVERALL_BAND']}, {v['word_count']} words, {v.get('SOURCE') or '?'}")
    print()
    problems = {n: p for n, (_, p) in found.items() if p}
    if problems:
        print(f"Incomplete or wrong ({len(problems)} file(s)); the grader won't run with --examples school until fixed:")
        for n, ps in problems.items():
            for p in ps:
                print(f"  {n}: {p}")
    else:
        print("No missing or incomplete fields.")


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--setup", action="store_true", help="create the folder with the template and instructions")
    ap.add_argument("--overwrite", action="store_true", help="with --setup: replace the template and instructions")
    args = ap.parse_args()
    data_dir = os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env")
    setup(data_dir, args.overwrite) if args.setup else report(data_dir)


if __name__ == "__main__":
    main()
