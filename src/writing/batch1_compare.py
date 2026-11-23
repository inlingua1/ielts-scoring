"""
Writing check set Batch 1: compares frozen v1's two runs (batch1_grade.py) with the teacher's marks, after grading
is finished, against the pass mark in docs/writing-batch1.md (set 20 Nov 2026, before any results were seen).

Per run:
  - QWK of the overall band with the teacher's overall band ("Teacher overall" column), on half bands;
  - standardised mean difference (SMD) = (grader mean - teacher mean) / pooled SD, where pooled SD =
    sqrt((SD_v1^2 + SD_teacher^2) / 2) over the whole batch. Each band group uses the same whole-batch SD (decided
    20 Nov 2026, before results: a group's own spread is too small with 2-6 essays). Groups are by the teacher's
    overall band: 4.0-5.5, 6.0-6.5, 7.0-7.5, 8.0-9.0; any essay below 4.0 is shown on its own;
  - share within half a band, and the number off by 1.5 bands or more;
  - each criterion: share within 1 band (the teacher marks criteria in half bands, v1 in whole bands);
  - pass mark: QWK >= 0.70 and |SMD| <= 0.15 overall and in each group. The third line (agreement no more than
    0.10 below the teacher's own consistency) needs the teacher's blind re-mark, so it is reported as not checked.
Both runs: consistency (same overall band in both runs), and a table per essay.

Reads DATA_DIR/results/batch1/batch1_<stamp>.xlsx and DATA_DIR/student_essays/teacher_marks.xlsx.
Writes DATA_DIR/results/batch1/batch1_<stamp>_compare.md (never into the repository).

Run from the project folder, with (.venv) active:
    python src/writing/batch1_compare.py <stamp>       # e.g. 20261120-1420
"""
import argparse
import math
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.scorecard import CRITERIA, _qwk  # noqa: E402

TEACHER_CRITERIA = {"TR_TA": "TA / TR", "CC": "CC", "LR": "LR", "GRA": "GRA"}
GROUPS = [("4.0-5.5", 4.0, 5.5), ("6.0-6.5", 6.0, 6.5), ("7.0-7.5", 7.0, 7.5), ("8.0-9.0", 8.0, 9.0)]
QWK_MIN, SMD_MAX = 0.70, 0.15
# Added 23 Nov 2026, AFTER the Batch 1 and Batch 2 results (not part of the pass mark set before testing): a band
# group with fewer than this many essays is also marked "too small to judge". The pre-set verdict is still shown.
MIN_GROUP = 5


def group_of(band):
    return next((name for name, lo, hi in GROUPS if lo <= band <= hi), "below 4.0")


def run_report(df, run):
    v1, t = df[f"run{run}_overall"], df.teacher
    ok = v1.notna()
    v1, t, d = v1[ok], t[ok], df[ok]
    sd = math.sqrt((v1.std(ddof=1) ** 2 + t.std(ddof=1) ** 2) / 2)
    qwk = _qwk(list(t), list(v1))
    smd = (v1.mean() - t.mean()) / sd
    diff = v1 - t
    lines = [f"### Run {run} ({ok.sum()} essays)", "",
             f"- QWK of the overall band: **{qwk:.2f}** (pass line {QWK_MIN:.2f}: "
             f"{'met' if qwk >= QWK_MIN else 'NOT met'})",
             f"- SMD overall: **{smd:+.2f}** (grader mean {v1.mean():.2f}, teacher mean {t.mean():.2f}, "
             f"pooled SD {sd:.2f}; pass line ±{SMD_MAX}: {'met' if abs(smd) <= SMD_MAX else 'NOT met'})",
             f"- Within half a band: **{(diff.abs() <= 0.5).mean():.0%}** ({(diff.abs() <= 0.5).sum()} of {len(diff)}); "
             f"off by 1.5 bands or more: **{(diff.abs() >= 1.5).sum()}**", "",
             "| Band group (teacher) | Essays | Teacher mean | Grader mean | Average difference (bands) | SMD | Pass line |",
             "|---|---|---|---|---|---|---|"]
    groups = d.teacher.map(group_of)
    all_groups_met = big_groups_met = True
    small = []
    for name in [g[0] for g in GROUPS] + ["below 4.0"]:
        m = groups == name
        if not m.any():
            if name != "below 4.0":
                lines.append(f"| {name} | 0 | | | | | no essays |")
            continue
        g_smd = (v1[m].mean() - t[m].mean()) / sd
        met = abs(g_smd) <= SMD_MAX
        all_groups_met &= met or name == "below 4.0"
        too_small = m.sum() < MIN_GROUP and name != "below 4.0"
        big_groups_met &= met or name == "below 4.0" or too_small
        if too_small:
            small.append(name)
        lines.append(f"| {name} | {m.sum()} | {t[m].mean():.2f} | {v1[m].mean():.2f} | {(v1[m] - t[m]).mean():+.2f} | "
                     f"{g_smd:+.2f} | "
                     f"{'met' if met else 'NOT met'}{' (outside the pass mark)' if name == 'below 4.0' else ''}"
                     f"{f'; too small to judge (fewer than {MIN_GROUP} essays; reading added after the results)' if too_small else ''} |")
    lines += ["", "| Criterion | Within 1 band | Teacher mean | Grader mean |", "|---|---|---|---|"]
    for c in CRITERIA:
        v, tc = d[f"run{run}_{c}"], d[f"teacher_{c}"]
        both = v.notna() & tc.notna()
        lines.append(f"| {c} | {((v[both] - tc[both]).abs() <= 1).mean():.0%} ({((v[both] - tc[both]).abs() <= 1).sum()}"
                     f" of {both.sum()}) | {tc[both].mean():.2f} | {v[both].mean():.2f} |")
    passed = qwk >= QWK_MIN and abs(smd) <= SMD_MAX and all_groups_met
    lines += ["", f"Pass mark (QWK and SMD lines): **{'met' if passed else 'NOT met'}**. "
                  "Agreement vs the teacher's own consistency: not checked (the teacher's blind re-mark isn't in yet)."]
    if small:
        passed_big = qwk >= QWK_MIN and abs(smd) <= SMD_MAX and big_groups_met
        lines.append(f"Leaving out the groups too small to judge ({', '.join(small)}; a reading added after the "
                     f"results, not part of the pass mark): **{'met' if passed_big else 'NOT met'}**.")
    lines.append("")
    return lines


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("stamp", help="the grading run, e.g. 20261120-1420")
    ap.add_argument("--marks", type=Path, help="a copy of teacher_marks.xlsx to read instead (e.g. while Excel has "
                                               "the original open and locked)")
    args = ap.parse_args()
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    out_dir = data / "results" / "batch1"
    grades = pd.read_excel(out_dir / f"batch1_{args.stamp}.xlsx", sheet_name="grades")
    marks = pd.read_excel(args.marks or data / "student_essays" / "teacher_marks.xlsx", sheet_name="Marks",
                          usecols=["Essay ID", "Teacher overall", *TEACHER_CRITERIA.values()])
    marks = marks.dropna(subset=["Essay ID"]).rename(
        columns={"Essay ID": "essay_id", "Teacher overall": "teacher",
                 **{v: f"teacher_{k}" for k, v in TEACHER_CRITERIA.items()}})
    df = grades.merge(marks, on="essay_id", how="left")
    if df.teacher.isna().any():
        sys.exit(f"No teacher overall band for: {', '.join(df.essay_id[df.teacher.isna()])}")

    same = (df.run1_overall == df.run2_overall)
    lines = [f"# Batch 1: {'frozen Writing grader v1' if args.stamp[0].isdigit() else args.stamp.split('_')[0]} vs the teacher (run {args.stamp})", "",
             f"{len(df)} essays ({(df.task_type == 'T1_ACADEMIC').sum()} Task 1, {(df.task_type == 'T2').sum()} Task 2). "
             "Teacher bands are the \"Teacher overall\" column; v1's overall is the mean of its 4 criteria rounded to "
             "the nearest half band.", "",
             "Essays per teacher band group: "
             + ", ".join(f"{g}: {(df.teacher.map(group_of) == g).sum()}" for g in [x[0] for x in GROUPS] + ["below 4.0"]),
             "", "## Per run", ""]
    for run in (1, 2):
        lines += run_report(df, run)
    lines += ["## Consistency", "",
              f"Same overall band in both runs: **{same.mean():.0%}** ({same.sum()} of {len(df)}).", "",
              "## Per essay", "",
              "| Essay | Teacher overall | Run 1 | Run 2 | Run 1 - teacher | Run 2 - teacher |", "|---|---|---|---|---|---|"]
    for r in df.itertuples():
        lines.append(f"| {r.essay_id} | {r.teacher:.1f} | {r.run1_overall:.1f} | {r.run2_overall:.1f} | "
                     f"{r.run1_overall - r.teacher:+.1f} | {r.run2_overall - r.teacher:+.1f} |")
    report = "\n".join(lines) + "\n"
    print(report)
    (out_dir / f"batch1_{args.stamp}_compare.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
