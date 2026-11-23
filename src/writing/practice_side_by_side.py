"""
The original practice set (train + tune: Cambridge essays and school essays, never the test set) graded by frozen
v1 and v2 candidates side by side, each compared with the examiner's (Cambridge) or teacher's (school) overall band.
Kept separate from Batch 1: the two sets are never pooled.

Per grader (each run file has 2 gradings per essay):
  - QWK, within half a band, average difference (grader - examiner), per run;
  - average difference per band group (examiner's band: 4.0-5.5, 6.0-6.5, 7.0-7.5, 8.0-9.0; below 4.0 apart),
    both runs together;
  - consistency: same overall band in both runs, with the prompt version and Claude Code version of each run;
  - the model answer check (examiner model answers, never in the scorecard; flagged below 7.0).
Then, for the last two graders given (e.g. A2 then B): every essay at 7.0+ that the last marks lower than the one
before (mean of its two runs), and the average change for essays at 7.0+.

Reads DATA_DIR/clean/claude_grading_<stamp>.xlsx (claude_cli_grader.py) and the examiner/teacher bands; writes
DATA_DIR/results/practice_<stamps joined by _vs_>.md (never into the repository).

Run from the project folder, with (.venv) active:
    python src/writing/practice_side_by_side.py v1=20261103-1015 A2=<stamp> B=<stamp>
"""
import argparse
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT
from batch1_compare import GROUPS, group_of
from school_examples import graded_samples

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.model_answer_check import model_answer_check  # noqa: E402
from shared.scorecard import CRITERIA, _qwk  # noqa: E402
from shared.split import split_of  # noqa: E402

GROUP_NAMES = [g[0] for g in GROUPS] + ["below 4.0"]


def examiner_bands(data):
    """{essay_id: overall band} for the train + tune candidate essays (Cambridge examiner, school teacher)."""
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx")
    df = df[df.question_id.map(split_of).isin(["train", "tune"]) & (df.script_type == "CANDIDATE")]
    bands = dict(zip(df.essay_id, df.overall_band))
    school = graded_samples(data, ("train", "tune"))
    bands.update(dict(zip(school.essay_id, school.overall_band)))
    return {k: float(v) for k, v in bands.items() if pd.notna(v)}


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", metavar="NAME=STAMP", help="e.g. v1=20261103-1015 A2=20261120-1700")
    args = ap.parse_args()
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    bands = examiner_bands(data)
    graders = [r.split("=", 1) for r in args.runs]
    runs = {}
    for name, stamp in graders:
        g = pd.read_excel(data / "clean" / f"claude_grading_{stamp}.xlsx", sheet_name="grades")
        if (g.set == "test").any():
            sys.exit(f"{stamp} contains test-set essays: stopped.")
        runs[name] = g.set_index("essay_id")
    cand = sorted(set.intersection(*[set(g.index[g.script_type == "CANDIDATE"]) for g in runs.values()]) & set(bands))
    names = [n for n, _ in graders]
    t = pd.Series({e: bands[e] for e in cand})
    src = runs[names[0]].loc[cand, "source"]
    lines = [f"# Original practice set: {', '.join(names)} (runs {', '.join(s for _, s in graders)})", "",
             f"{len(cand)} candidate essays graded by every grader ({(src == 'CAMBRIDGE').sum()} Cambridge, "
             f"{(src == 'SCHOOL').sum()} school), train + tune only; each grader graded each essay twice. Bands are the "
             "examiner's (Cambridge) or teacher's (school) overall band. Not pooled with Batch 1.", "",
             "Essays per band group: " + ", ".join(f"{g}: {(t.map(group_of) == g).sum()}" for g in GROUP_NAMES), "",
             "| Measure | " + " | ".join(f"{n} run {k}" for n in names for k in (1, 2)) + " |",
             "|---" * (2 * len(names) + 1) + "|"]
    rows = {"QWK, overall band": [], "Within half a band": [], "Average difference": [], "Off by 1.5 bands or more": []}
    for n in names:
        for k in (1, 2):
            v = runs[n].loc[cand, f"run{k}_overall"].astype(float)
            ok = v.notna()
            d = (v - t)[ok]
            rows["QWK, overall band"].append(f"{_qwk(list(t[ok]), list(v[ok])):.2f}")
            rows["Within half a band"].append(f"{(d.abs() <= 0.5).mean():.0%} ({(d.abs() <= 0.5).sum()} of {ok.sum()})")
            rows["Average difference"].append(f"{d.mean():+.2f}")
            rows["Off by 1.5 bands or more"].append(str((d.abs() >= 1.5).sum()))
    lines += [f"| {m} | " + " | ".join(v) + " |" for m, v in rows.items()]
    lines.append("")
    for (n, stamp) in graders:
        r = runs[n].loc[cand]
        same = r.run1_overall == r.run2_overall
        settings = pd.read_excel(data / "clean" / f"claude_grading_{stamp}.xlsx", sheet_name="settings")
        settings = dict(zip(settings.setting, settings.value))
        lines.append(f"- Consistency, {n}: same overall band in both runs {same.mean():.0%} ({same.sum()} of "
                     f"{len(cand)}). Prompt {settings.get('prompt_version')}, Claude Code "
                     f"{str(settings.get('claude_code_version')).replace(' (Claude Code)', '')}, run {stamp}.")

    mean = {n: (runs[n].loc[cand, "run1_overall"] + runs[n].loc[cand, "run2_overall"]) / 2 for n in names}
    groups = t.map(group_of)
    lines += ["", "## Average difference (grader - examiner) per band group, mean of both runs", "",
              "| Group | Essays | " + " | ".join(names) + " |", "|---" * (len(names) + 2) + "|"]
    for g in GROUP_NAMES:
        m = groups == g
        if m.any():
            lines.append(f"| {g} | {m.sum()} | " + " | ".join(f"{(mean[n][m] - t[m]).mean():+.2f}" for n in names) + " |")

    if len(names) >= 2:
        a, b = names[-2], names[-1]
        high = t[t >= 7.0].index
        lower = [e for e in high if mean[b][e] < mean[a][e]]
        lines += ["", f"## Essays at 7.0+ (examiner): {b} vs {a}", "",
                  f"{len(high)} essays at 7.0+. Average overall: {a} {mean[a][high].mean():.2f}, {b} "
                  f"{mean[b][high].mean():.2f} (change {mean[b][high].mean() - mean[a][high].mean():+.2f}; examiner "
                  f"{t[high].mean():.2f}). {b} marks {len(lower)} of them lower than {a}:", "",
                  f"| Essay | Source | Examiner | {a} (run 1, run 2) | {b} (run 1, run 2) |", "|---|---|---|---|---|"]
        for e in lower:
            lines.append(f"| {e} | {src[e]} | {t[e]:.1f} | {runs[a].loc[e, 'run1_overall']:.1f}, "
                         f"{runs[a].loc[e, 'run2_overall']:.1f} | {runs[b].loc[e, 'run1_overall']:.1f}, "
                         f"{runs[b].loc[e, 'run2_overall']:.1f} |")

    lines += ["", "## Model answer check (examiner model answers, not in the scorecard; flagged below 7.0)", ""]
    for n in names:
        r = runs[n][runs[n].script_type == "MODEL_ANSWER"]
        answers = [{"essay_id": e, "runs": [({c: int(row[f"run{k}_{c}"]) for c in CRITERIA}
                                             if pd.notna(row[f"run{k}_overall"]) else None) for k in (1, 2)]}
                   for e, row in r.iterrows()]
        summary, checked = model_answer_check(answers)
        flagged = [f"{x['essay_id']} ({', '.join(f'{b:.1f}' for b in x['bands'] if b is not None)})"
                   for x in checked if x["flagged"]]
        lines.append(f"- {n}: {summary['n_answers']} answers, lowest {summary['lowest_band']}, average "
                     f"{summary['average_band']}, flagged {summary['n_flagged']}" + (f": {'; '.join(flagged)}" if flagged else ""))
    report = "\n".join(lines) + "\n"
    print(report)
    out = data / "results" / f"practice_{'_vs_'.join(s for _, s in graders)}.md"
    out.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
