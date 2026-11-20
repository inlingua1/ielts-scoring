"""
Writing Batch 1 (now the practice set for v2): evidence for why frozen v1 marks weak essays high and strong essays
low. Uses only the saved Batch 1 results (batch1_grade.py) and the teacher's marks: no grading, nothing changed.

Prints, for the diagnosis report:
  1. per teacher band group, the average difference (v1 - teacher) per criterion; essays under the minimum length
     (Task 1 < 150, Task 2 < 250 words, teacher's count) with TA/TR and what v1's feedback says about length;
  2. (from 1) whether the weak essays (4.0-5.5) are higher on all criteria or mainly TA/TR;
  3. criterion marks where the teacher gave a half band: v1 up or down, and the gap against whole-band marks;
  5. the band-group bias with essays grouped by v1's band instead of the teacher's;
  6. v1's TA feedback for T1-1B and T1-2A.
v1's grade per essay and criterion is the mean of its two runs.

Run from the project folder, with (.venv) active:
    python src/writing/batch1_diagnose.py <stamp> [--marks <copy of teacher_marks.xlsx>]
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT
from batch1_compare import GROUPS, TEACHER_CRITERIA, group_of

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.scorecard import CRITERIA  # noqa: E402

MIN_WORDS = {"T1_ACADEMIC": 150, "T2": 250}
LENGTH_WORDS = re.compile(r"[^.]*\b(word|words|length|short|brief|150|250|minimum|underlength|under-length)\b[^.]*\.?",
                          re.I)
GROUP_NAMES = [g[0] for g in GROUPS]


def table(df, by, value_cols, title, counted="Essays"):
    lines = [title, "", f"| Group | {counted} | " + " | ".join(value_cols) + " |", "|---" * (len(value_cols) + 2) + "|"]
    for name in GROUP_NAMES:
        g = df[df[by] == name]
        if len(g):
            lines.append(f"| {name} | {len(g)} | " + " | ".join(f"{g[c].mean():+.2f}" for c in value_cols) + " |")
    return lines + [""]


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("stamp", help="the grading run, e.g. 20261120-1420")
    ap.add_argument("--marks", type=Path, help="a copy of teacher_marks.xlsx to read instead")
    args = ap.parse_args()
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    grades = pd.read_excel(data / "results" / "batch1" / f"batch1_{args.stamp}.xlsx", sheet_name="grades")
    marks = pd.read_excel(args.marks or data / "student_essays" / "teacher_marks.xlsx", sheet_name="Marks",
                          usecols=["Essay ID", "Teacher overall", "Word count", *TEACHER_CRITERIA.values()])
    marks = marks.dropna(subset=["Essay ID"]).rename(
        columns={"Essay ID": "essay_id", "Teacher overall": "teacher", "Word count": "words",
                 **{v: f"t_{k}" for k, v in TEACHER_CRITERIA.items()}})
    df = grades.merge(marks, on="essay_id")
    for c in CRITERIA:
        df[f"v1_{c}"] = (df[f"run1_{c}"] + df[f"run2_{c}"]) / 2
        df[f"d_{c}"] = df[f"v1_{c}"] - df[f"t_{c}"]
    df["v1"] = (df.run1_overall + df.run2_overall) / 2
    df["d_overall"] = df.v1 - df.teacher
    df["t_group"] = df.teacher.map(group_of)
    diff_cols = [f"d_{c}" for c in CRITERIA] + ["d_overall"]
    out = []

    out += table(df, "t_group", diff_cols, "## 1-2. Average difference (v1 - teacher), grouped by the teacher's band")

    out += ["## 1. Under the minimum length (teacher's word count)", ""]
    short = df[df.words < df.task_type.map(MIN_WORDS)]
    out.append(f"{len(short)} of {len(df)} essays are under the minimum. TA/TR difference (v1 - teacher): "
               f"under the minimum {short.d_TR_TA.mean():+.2f}, at or over it "
               f"{df.drop(short.index).d_TR_TA.mean():+.2f}.")
    out += ["", "| Essay | Words | Minimum | Teacher TA/TR | v1 TA/TR (run 1, run 2) | Teacher overall | v1 overall |",
            "|---|---|---|---|---|---|---|"]
    for r in short.itertuples():
        out.append(f"| {r.essay_id} | {r.words:.0f} | {MIN_WORDS[r.task_type]} | {r.t_TR_TA:.1f} | "
                   f"{r.run1_TR_TA}, {r.run2_TR_TA} | {r.teacher:.1f} | {r.run1_overall:.1f}, {r.run2_overall:.1f} |")
    out += ["", "What v1's feedback says about length (any sentence with word/length/short/150/250, both runs):", ""]
    for r in short.itertuples():
        for run in (1, 2):
            fb = getattr(r, f"run{run}_feedback")
            said = sorted({m.group(0).strip() for m in LENGTH_WORDS.finditer(str(fb))}) if isinstance(fb, str) else []
            out.append(f"- {r.essay_id} run {run}: " + (" / ".join(said) if said else
                       ("(no feedback saved)" if not isinstance(fb, str) else "nothing about length")))
    out.append("")

    out += ["## 3. Teacher half bands per criterion", ""]
    rows = []
    for c in CRITERIA:
        for r in df.itertuples():
            t = getattr(r, f"t_{c}")
            for run in (1, 2):
                rows.append({"criterion": c, "half": t % 1 == 0.5, "t": t, "v": getattr(r, f"run{run}_{c}"),
                             "group": r.t_group})
    h = pd.DataFrame(rows)
    h["diff"] = h.v - h.t
    half = h[h.half]
    out.append(f"Half-band teacher marks: {half.half.sum() // 2} of {len(h) // 2} criterion marks "
               f"({len(half)} v1 gradings). v1 went up on {(half['diff'] > 0).sum()}, down on {(half['diff'] < 0).sum()}.")
    out.append(f"Average gap |v1 - teacher|: half-band marks {half['diff'].abs().mean():.2f}, whole-band marks "
               f"{h[~h.half]['diff'].abs().mean():.2f}. Average signed difference: half {half['diff'].mean():+.2f}, "
               f"whole {h[~h.half]['diff'].mean():+.2f}.")
    out += ["", "| Teacher group | Half-band marks | v1 up | v1 down | Signed diff, half | Signed diff, whole |",
            "|---|---|---|---|---|---|"]
    for name in GROUP_NAMES:
        g = h[h.group == name]
        gh = g[g.half]
        out.append(f"| {name} | {len(gh) // 2} | {(gh['diff'] > 0).sum()} | {(gh['diff'] < 0).sum()} | "
                   f"{gh['diff'].mean():+.2f} | {g[~g.half]['diff'].mean():+.2f} |")
    out.append("")

    runs = []
    for run in (1, 2):
        d = df.assign(v1_group=df[f"run{run}_overall"].map(group_of),
                      d_run=df[f"run{run}_overall"] - df.teacher)
        runs.append(d)
    both = pd.concat(runs)
    out += table(both, "v1_group", ["d_run"],
                 "## 5. Average difference (v1 - teacher) in the overall band, grouped by v1's band (both runs, "
                 "38 gradings)", "Gradings")
    out += table(both.assign(t_group=both.teacher.map(group_of)), "t_group", ["d_run"],
                 "Same, grouped by the teacher's band (for comparison)", "Gradings")

    out += ["## 6. v1's TA feedback for T1-1B and T1-2A", ""]
    for essay_id in ("T1-1B", "T1-2A"):
        r = df[df.essay_id == essay_id].iloc[0]
        out.append(f"**{essay_id}**: teacher TA {r.t_TR_TA:.1f}, overall {r.teacher:.1f}; v1 TA {r.run1_TR_TA}, "
                   f"{r.run2_TR_TA}, overall {r.run1_overall:.1f}, {r.run2_overall:.1f}")
        for run in (1, 2):
            fb = r[f"run{run}_feedback"]
            ta = json.loads(fb).get("TR_TA") if isinstance(fb, str) and fb.startswith("{") else None
            out.append(f"- run {run}: " + (json.dumps(ta, ensure_ascii=False) if ta else "(no feedback saved)"))
        out.append("")

    out += ["## Per essay (v1 = mean of 2 runs)", "",
            "| Essay | Words | Teacher | v1 | " + " | ".join(f"{c} t / v1" for c in CRITERIA) + " |",
            "|---" * (4 + len(CRITERIA)) + "|"]
    for r in df.itertuples():
        out.append(f"| {r.essay_id} | {r.words:.0f} | {r.teacher:.1f} | {r.v1:.2f} | "
                   + " | ".join(f"{getattr(r, f't_{c}'):.1f} / {getattr(r, f'v1_{c}'):.1f}" for c in CRITERIA) + " |")
    print("\n".join(out))


if __name__ == "__main__":
    main()
