"""
Writing Batch 1 (practice set for v2): one or more v2 candidates side by side with frozen v1, all compared with the
teacher.
Same measures as batch1_compare.py (QWK, SMD with the whole-set spread, band groups by the teacher's band), plus:
  - TA/TR difference (grader - teacher) per band group;
  - each under-length essay (teacher's word count under 150 / 250): words, teacher TA/TR, each grader's TA/TR;
  - CC, LR and GRA difference (grader - teacher) per band group;
  - SMD per band group with essays grouped by each grader's own band as well;
  - with 2+ candidates: essays at 7.0+ (teacher) that the last candidate marks lower than the one before;
  - T1-2A (3 words short): its TA/TR and what the new feedback says about length.
Uses only saved results (batch1_grade.py): no grading.

Writes DATA_DIR/results/batch1/batch1_<v1 stamp>_vs_<candidate stamps joined by _and_>.md (never into the repository).

Run from the project folder, with (.venv) active:
    python src/writing/batch1_side_by_side.py 20261120-1420 v2-candidate-A_20261120-1528 [more candidate runs] [--marks <copy>]
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT
from batch1_compare import GROUPS, TEACHER_CRITERIA, group_of
from batch1_diagnose import LENGTH_WORDS, MIN_WORDS

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.scorecard import CRITERIA, _qwk  # noqa: E402

GROUP_NAMES = [g[0] for g in GROUPS]
CAP = {"T1_ACADEMIC": 90, "T2": 150}  # v2-candidate-A: TA/TR no higher than 4 at this many words or fewer


def measures(df, run):
    """{measure: value} for one run of one grader against the teacher."""
    v, t = df[f"run{run}_overall"], df.teacher
    sd = math.sqrt((v.std(ddof=1) ** 2 + t.std(ddof=1) ** 2) / 2)
    out = {"QWK, overall band": f"{_qwk(list(t), list(v)):.2f}",
           "SMD, overall": f"{(v.mean() - t.mean()) / sd:+.2f}"}
    groups = t.map(group_of)
    for name in GROUP_NAMES:
        m = groups == name
        out[f"SMD, {name} ({m.sum()} essays)"] = f"{(v[m].mean() - t[m].mean()) / sd:+.2f}" if m.any() else ""
    d = (v - t).abs()
    out["Within half a band"] = f"{(d <= 0.5).mean():.0%} ({(d <= 0.5).sum()})"
    out["Off by 1.5 bands or more"] = str((d >= 1.5).sum())
    for c in CRITERIA:
        dc = (df[f"run{run}_{c}"] - df[f"teacher_{c}"]).abs()
        out[f"{c} within 1 band"] = f"{(dc <= 1).mean():.0%} ({(dc <= 1).sum()})"
    return out


def load(out_dir, stamp, marks, prefix):
    g = pd.read_excel(out_dir / f"batch1_{stamp}.xlsx", sheet_name="grades")
    keep = ["essay_id", "task_type", "word_count_v1"] + [c for c in g.columns if c.startswith(("run1_", "run2_"))]
    df = g[keep].merge(marks, on="essay_id")
    if df[["run1_overall", "run2_overall"]].isna().any().any():
        sys.exit(f"{stamp}: some sessions have no bands")
    return df.rename(columns={c: f"{prefix}{c}" for c in df.columns if c.startswith(("run1_", "run2_"))})


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("v1_stamp", help="v1's Batch 1 run, e.g. 20261120-1420")
    ap.add_argument("new_stamps", nargs="+", help="one or more candidate runs, e.g. v2-candidate-A_20261120-1528")
    ap.add_argument("--marks", type=Path, help="a copy of teacher_marks.xlsx to read instead")
    args = ap.parse_args()
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    out_dir = data / "results" / "batch1"
    marks = pd.read_excel(args.marks or data / "student_essays" / "teacher_marks.xlsx", sheet_name="Marks",
                          usecols=["Essay ID", "Teacher overall", "Word count", *TEACHER_CRITERIA.values()])
    marks = marks.dropna(subset=["Essay ID"]).rename(
        columns={"Essay ID": "essay_id", "Teacher overall": "teacher", "Word count": "words",
                 **{v: f"teacher_{k}" for k, v in TEACHER_CRITERIA.items()}})
    # graders: (label, column prefix); v1 first, then each candidate named from its stamp
    graders = [("v1", "g0_")] + [(s.split("_")[0], f"g{i}_") for i, s in enumerate(args.new_stamps, start=1)]
    df = load(out_dir, args.v1_stamp, marks, "g0_")
    for (_, prefix), stamp in zip(graders[1:], args.new_stamps):
        new = load(out_dir, stamp, marks, prefix)
        df = df.merge(new[["essay_id"] + [c for c in new.columns if c.startswith(prefix)]], on="essay_id")
    names = [g[0] for g in graders]

    def as_grader(prefix):
        return df.rename(columns={c: c[len(prefix):] for c in df.columns if c.startswith(prefix)})

    cols = {f"{label} run {r}": measures(as_grader(prefix), r) for label, prefix in graders for r in (1, 2)}
    lines = [f"# Batch 1: {', '.join(names[1:])} vs frozen v1 (runs {args.v1_stamp}, {', '.join(args.new_stamps)})", "",
             f"{len(df)} essays, each graded twice by each grader; compared with the teacher's \"Teacher overall\" "
             "band and criterion marks. SMD uses the whole-set spread; band groups are by the teacher's band. "
             "Pass lines: QWK at least 0.70, SMD within ±0.15 overall and in each group.", "",
             "| Measure | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for m in next(iter(cols.values())):
        lines.append(f"| {m} | " + " | ".join(c[m] for c in cols.values()) + " |")
    lines.append("")
    for label, p in graders:
        same = (df[f"{p}run1_overall"] == df[f"{p}run2_overall"])
        lines.append(f"- Consistency, {label}: same overall band in both runs {same.mean():.0%} ({same.sum()} of {len(df)}).")

    df["group"] = df.teacher.map(group_of)
    for _, p in graders:
        df[f"{p}ta"] = (df[f"{p}run1_TR_TA"] + df[f"{p}run2_TR_TA"]) / 2
    lines += ["", "## TA/TR difference (grader - teacher) per band group, mean of both runs", "",
              "| Group | Essays | " + " | ".join(names) + " |", "|---" * (len(names) + 2) + "|"]
    for g in GROUP_NAMES:
        m = df.group == g
        lines.append(f"| {g} | {m.sum()} | "
                     + " | ".join(f"{(df[f'{p}ta'][m] - df.teacher_TR_TA[m]).mean():+.2f}" for _, p in graders) + " |")

    for c in ("CC", "LR", "GRA"):
        lines += ["", f"## {c} difference (grader - teacher) per band group, mean of both runs", "",
                  "| Group | Essays | " + " | ".join(names) + " |", "|---" * (len(names) + 2) + "|"]
        for g in GROUP_NAMES:
            m = df.group == g
            lines.append(f"| {g} | {m.sum()} | " + " | ".join(
                f"{((df[f'{p}run1_{c}'][m] + df[f'{p}run2_{c}'][m]) / 2 - df[f'teacher_{c}'][m]).mean():+.2f}"
                for _, p in graders) + " |")

    lines += ["", "## SMD per band group, grouped by the grader's own band (whole-set spread, per run)", "",
              "Each grader's gradings are grouped by the band that grader gave; the number of essays in each group is in "
              "brackets.", "",
              "| Group | " + " | ".join(f"{n} run {k}" for n in names for k in (1, 2)) + " |",
              "|---" * (2 * len(names) + 1) + "|"]
    for g in GROUP_NAMES:
        cells = []
        for _, p in graders:
            for k in (1, 2):
                v = df[f"{p}run{k}_overall"]
                sd = math.sqrt((v.std(ddof=1) ** 2 + df.teacher.std(ddof=1) ** 2) / 2)
                m = v.map(group_of) == g
                cells.append(f"{(v[m].mean() - df.teacher[m].mean()) / sd:+.2f} ({m.sum()})" if m.any() else "(0)")
        lines.append(f"| {g} | " + " | ".join(cells) + " |")

    if len(graders) >= 3:
        (a, pa), (b, pb) = graders[-2], graders[-1]
        high = df[df.teacher >= 7.0]
        ma = (high[f"{pa}run1_overall"] + high[f"{pa}run2_overall"]) / 2
        mb = (high[f"{pb}run1_overall"] + high[f"{pb}run2_overall"]) / 2
        lower = high[mb < ma]
        lines += ["", f"## Essays at 7.0+ (teacher): {b} vs {a}", "",
                  f"{len(high)} essays at 7.0+. Average overall: {a} {ma.mean():.2f}, {b} {mb.mean():.2f} "
                  f"(change {mb.mean() - ma.mean():+.2f}; teacher {high.teacher.mean():.2f}). {b} marks {len(lower)} "
                  f"of them lower than {a}" + (":" if len(lower) else "."), ""]
        if len(lower):
            lines += [f"| Essay | Teacher | {a} (run 1, run 2) | {b} (run 1, run 2) |", "|---|---|---|---|"]
            for r in lower.itertuples():
                lines.append(f"| {r.essay_id} | {r.teacher:.1f} | {getattr(r, pa + 'run1_overall'):.1f}, "
                             f"{getattr(r, pa + 'run2_overall'):.1f} | {getattr(r, pb + 'run1_overall'):.1f}, "
                             f"{getattr(r, pb + 'run2_overall'):.1f} |")

    short = df[df.words < df.task_type.map(MIN_WORDS)]
    lines += ["", f"## Under-length essays ({len(short)} of {len(df)}, teacher's word count)", "",
              "| Essay | Words (teacher / v1 count) | Minimum | 60% cap | Teacher TA/TR | "
              + " | ".join(f"{n} TA/TR" for n in names) + " |", "|---" * (len(names) + 5) + "|"]
    for r in short.itertuples():
        lines.append(f"| {r.essay_id} | {r.words:.0f} / {r.word_count_v1} | {MIN_WORDS[r.task_type]} | "
                     f"{'yes' if r.word_count_v1 <= CAP[r.task_type] else 'no'} | {r.teacher_TR_TA:.1f} | "
                     + " | ".join(f"{getattr(r, p + 'run1_TR_TA')}, {getattr(r, p + 'run2_TR_TA')}" for _, p in graders)
                     + " |")

    r = df[df.essay_id == "T1-2A"].iloc[0]
    lines += ["", "## T1-2A (3 words short of 150)", "",
              f"Teacher TA {r.teacher_TR_TA:.1f}, overall {r.teacher:.1f}. "
              + "; ".join(f"{label} TA {r[p + 'run1_TR_TA']}, {r[p + 'run2_TR_TA']}, overall "
                          f"{r[p + 'run1_overall']:.1f}, {r[p + 'run2_overall']:.1f}" for label, p in graders) + ".", ""]
    for label, p in graders[1:]:
        for run in (1, 2):
            fb = r[f"{p}run{run}_feedback"]
            ta = json.loads(fb).get("TR_TA", {}) if isinstance(fb, str) and fb.startswith("{") else {}
            said = sorted({m.group(0).strip() for m in LENGTH_WORDS.finditer(json.dumps(ta, ensure_ascii=False))})
            lines.append(f"- {label} run {run}, TA feedback on length: " + (" / ".join(said) if said else "nothing"))
            lines.append(f"  - holds back: {ta.get('holds_back', '(no feedback saved)')}")

    lines += ["", "## Per essay (overall band)", "",
              "| Essay | Teacher | " + " | ".join(f"{n} run {k}" for n in names for k in (1, 2)) + " |",
              "|---" * (2 * len(names) + 2) + "|"]
    for r in df.itertuples():
        lines.append(f"| {r.essay_id} | {r.teacher:.1f} | "
                     + " | ".join(f"{getattr(r, p + f'run{k}_overall'):.1f}" for _, p in graders for k in (1, 2)) + " |")
    report = "\n".join(lines) + "\n"
    print(report)
    (out_dir / f"batch1_{args.v1_stamp}_vs_{'_and_'.join(args.new_stamps)}.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
