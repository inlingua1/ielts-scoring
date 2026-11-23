"""
Writing Batch 2: the independent test of frozen Writing grader v2, against the pass mark set on 20 Nov 2026 before
any results were seen (docs/writing-batch1.md, commit 124e838). Run after grading is finished.

Same measures as Batch 1 (batch1_compare.run_report, per run): QWK of the overall band with the teacher's "Teacher
overall"; SMD overall and per band group by the teacher's band, all divided by the whole-set pooled SD; within half
a band; off by 1.5 bands or more; each criterion within 1 band; pass mark (QWK and SMD lines; the teacher-consistency
line needs the teacher's blind re-mark). Plus:
  - consistency: same overall band in both runs;
  - SMD per band group with essays grouped by v2's own band (descriptive only: the pass mark uses the teacher's band);
  - Batch 1 + Batch 2 combined for v2 (38 essays), Batch 1 being the set the v2 fix was designed on;
  - the per-essay table;
  - the model answer check (examiner model answers, flagged below 7.0; never in the scorecard).

Reads DATA_DIR/results/batch2/batch2_<stamp>.xlsx, v2's Batch 1 run in DATA_DIR/results/batch1/ and
teacher_marks.xlsx; writes DATA_DIR/results/batch2/batch2_<stamp>_report.md (never into the repository).

Run from the project folder, with (.venv) active:
    python src/writing/batch2_report.py <batch 2 stamp> <v2's batch 1 stamp> [--marks <copy of teacher_marks.xlsx>]
    e.g. python src/writing/batch2_report.py v2_20261123-1100 v2-candidate-A2_20261120-1602
"""
import argparse
import math
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT
from batch1_compare import GROUPS, MIN_GROUP, TEACHER_CRITERIA, group_of, run_report

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.model_answer_check import model_answer_check  # noqa: E402
from shared.scorecard import CRITERIA  # noqa: E402

GROUP_NAMES = [g[0] for g in GROUPS] + ["below 4.0"]
# The pass mark word for word as committed in 124e838 (docs/writing-batch1.md, "Pass mark")
PASS_MARK = ("Pass mark, set 20 Nov 2026 before any results were seen. The grader passes if, across all test essays: "
             "quadratic weighted kappa with the teacher's overall bands is at least 0.70; agreement is no more than "
             "0.10 below the teacher's own consistency (blind re-mark of about 10 essays, instead of a second marker); "
             "standardised mean difference is no more than 0.15, overall and within each band group (4.0–5.5, 6.0–6.5, "
             "7.0–7.5, 8.0–9.0). Based on Williamson, Xi and Breyer (ETS, 2012); the one-teacher substitute and the "
             "band groups are our adaptations. Share within half a band is reported, not a pass line (reference: 53% "
             "for guessing the most common band, 80% for v1 on Cambridge). Batch 1 is small, so a borderline result "
             "goes on to Batch 2 rather than triggering changes.")


def with_marks(grades, marks):
    if "script_type" in grades:  # Batch 1 files (graded before model answers were added) are all candidates
        grades = grades[grades.script_type == "CANDIDATE"]
    df = grades.merge(marks, on="essay_id", how="left")
    if df.teacher.isna().any():
        sys.exit(f"No teacher overall band for: {', '.join(df.essay_id[df.teacher.isna()])}")
    return df


def section(df, title):
    same = df.run1_overall == df.run2_overall
    lines = [f"## {title}", "",
             f"{len(df)} essays ({(df.task_type == 'T1_ACADEMIC').sum()} Task 1, {(df.task_type == 'T2').sum()} "
             "Task 2). Essays per teacher band group: "
             + ", ".join(f"{g}: {(df.teacher.map(group_of) == g).sum()}" for g in GROUP_NAMES), "",
             f"Same overall band in both runs: **{same.mean():.0%}** ({same.sum()} of {len(df)}).", ""]
    for run in (1, 2):
        lines += run_report(df, run)
    lines += ["### SMD per band group, grouped by v2's own band (descriptive; not the pass mark)", "",
              "| Group (v2's band) | Run 1 | Run 2 |", "|---|---|---|"]
    for g in GROUP_NAMES:
        cells = []
        for run in (1, 2):
            v = df[f"run{run}_overall"]
            sd = math.sqrt((v.std(ddof=1) ** 2 + df.teacher.std(ddof=1) ** 2) / 2)
            m = v.map(group_of) == g
            cells.append(f"{(v[m].mean() - df.teacher[m].mean()) / sd:+.2f} ({m.sum()} essays)" if m.any() else "(0)")
        if any(c != "(0)" for c in cells):
            lines.append(f"| {g} | " + " | ".join(cells) + " |")
    return lines + [""]


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("stamp", help="the Batch 2 run, e.g. v2_20261123-1100")
    ap.add_argument("batch1_stamp", help="v2's Batch 1 run (as v2-candidate-A2), e.g. v2-candidate-A2_20261120-1602")
    ap.add_argument("--marks", type=Path, help="a copy of teacher_marks.xlsx to read instead")
    args = ap.parse_args()
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    marks = pd.read_excel(args.marks or data / "student_essays" / "teacher_marks.xlsx", sheet_name="Marks",
                          usecols=["Essay ID", "Teacher overall", "Word count", *TEACHER_CRITERIA.values()])
    marks = marks.dropna(subset=["Essay ID"]).rename(
        columns={"Essay ID": "essay_id", "Teacher overall": "teacher", "Word count": "words",
                 **{v: f"teacher_{k}" for k, v in TEACHER_CRITERIA.items()}})
    g2 = pd.read_excel(data / "results" / "batch2" / f"batch2_{args.stamp}.xlsx", sheet_name="grades")
    g1 = pd.read_excel(data / "results" / "batch1" / f"batch1_{args.batch1_stamp}.xlsx", sheet_name="grades")
    b2, b1 = with_marks(g2, marks), with_marks(g1, marks)
    if b2[["run1_overall", "run2_overall"]].isna().any().any():
        sys.exit("Some Batch 2 sessions have no bands: report them before comparing.")
    both = pd.concat([b1.assign(batch="Batch 1 (fix designed on it)"), b2.assign(batch="Batch 2 (independent)")],
                     ignore_index=True)

    lines = [f"# Batch 2: frozen Writing grader v2 vs the teacher (run {args.stamp})", "",
             "Pass mark, exactly as committed in 124e838 (docs/writing-batch1.md, 20 Nov 2026, before any results):", "",
             f"> {PASS_MARK}", "",
             "Decided on 20 Nov 2026 after Batch 1 was graded, before its results were seen: the teacher's overall "
             "band is the \"Teacher overall\" column; band groups are by the teacher's band; every group's difference "
             "is divided by the whole-set pooled SD. Added on 23 Nov 2026, after the Batch 1 and Batch 2 results: "
             f"groups with fewer than {MIN_GROUP} essays are also marked \"too small to judge\" (the pre-set verdict "
             "is still shown). The teacher-consistency line isn't checked: the teacher's blind re-mark isn't in yet.",
             ""]
    lines += section(b2, "Batch 2 (19 essays): the independent test")
    lines += section(both, f"Batch 1 + Batch 2 combined for v2 (38 essays; Batch 1 is the set the v2 fix was designed "
                           f"on, run {args.batch1_stamp})")

    lines += ["## Per essay (Batch 2)", "",
              "| Essay | Words | Teacher overall | Run 1 | Run 2 | Run 1 - teacher | Run 2 - teacher | "
              "Teacher TA/TR, CC, LR, GRA | v2 run 1 | v2 run 2 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in b2.itertuples():
        t = ", ".join(f"{getattr(r, f'teacher_{c}'):g}" for c in CRITERIA)
        v = [", ".join(str(int(getattr(r, f"run{k}_{c}"))) for c in CRITERIA) for k in (1, 2)]
        lines.append(f"| {r.essay_id} | {r.words:.0f} | {r.teacher:.1f} | {r.run1_overall:.1f} | {r.run2_overall:.1f} | "
                     f"{r.run1_overall - r.teacher:+.1f} | {r.run2_overall - r.teacher:+.1f} | {t} | {v[0]} | {v[1]} |")

    ma = g2[g2.get("script_type") == "MODEL_ANSWER"]
    answers = [{"essay_id": r.essay_id, "runs": [({c: int(getattr(r, f"run{k}_{c}")) for c in CRITERIA}
                                                  if pd.notna(getattr(r, f"run{k}_overall")) else None) for k in (1, 2)]}
               for r in ma.itertuples()]
    summary, checked = model_answer_check(answers)
    lines += ["", "## Model answer check (not in the scorecard; flagged below 7.0)", "",
              f"{summary['n_answers']} answers; lowest {summary['lowest_band']}, average {summary['average_band']}, "
              f"failed {summary['n_failed']}, flagged {summary['n_flagged']}.", "",
              "| Model answer | Run 1 | Run 2 | Flagged |", "|---|---|---|---|"]
    for x in checked:
        lines.append(f"| {x['essay_id']} | " + " | ".join(f"{b:.1f}" if b is not None else "failed" for b in x["bands"])
                     + f" | {'YES' if x['flagged'] else ''} |")
    report = "\n".join(lines) + "\n"
    print(report)
    (data / "results" / "batch2" / f"batch2_{args.stamp}_report.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
