"""
Calibration analysis of one finished claude_cli_grader.py run (no new gradings). Cambridge candidate essays only.

  1. Grader overall band x examiner band, per run (cells = essays), and the average grader band per examiner band.
  2. Simple correction rules ("add 0.5 or 1.0 when the grader gives X or above", "add 0.5 to every essay"), chosen
     on train only (most within half a band, then exact, then smallest bias), then checked on tune.
     Within half a band, exact, QWK and bias before and after, for train and tune, each run separately.

Run from the project folder, with (.venv) active:
    python src/writing/calibration_analysis.py "<DATA_DIR>/clean/claude_grading_<stamp>.xlsx"
Writes results/calibration_<date-time>.json (totals only: no essay text, no essay IDs).
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT
from compare_claude_runs import load

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.scorecard import _qwk, task_band  # noqa: E402
from shared.split import split_of  # noqa: E402

RULES = [("none", None, 0.0), ("shift", None, 0.5)] + [
    ("at_or_above", t / 2, add) for t in range(10, 17) for add in (0.5, 1.0)]


def rule_name(rule):
    kind, t, add = rule
    return {"none": "no change", "shift": f"add {add} to every essay"}.get(kind, f"add {add} when grader >= {t}")


def apply(rule, g):
    kind, t, add = rule
    return g if kind == "none" else g + add if kind == "shift" or g >= t else g


def stats(exam, pred):
    d = np.array(pred) - np.array(exam)
    return {"n": len(d), "within_half": int((np.abs(d) <= 0.5).sum()), "exact": int((d == 0).sum()),
            "qwk": _qwk(list(exam), list(pred)), "bias": float(d.mean())}


def line(s):
    return f"within {s['within_half']}/{s['n']}  exact {s['exact']}  QWK {s['qwk']:.2f}  bias {s['bias']:+.2f}"


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("file", help="claude_grading_<stamp>.xlsx")
    args = ap.parse_args()

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    settings, n, runs, kinds, _, _ = load(args.file)
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx").set_index("essay_id")

    rows = []
    for e, k in kinds.items():
        if k != "CANDIDATE" or e not in df.index:  # school essays are not in the Cambridge file
            continue
        split = split_of(df.loc[e, "question_id"])
        if split not in ("train", "tune"):
            sys.exit(f"{e} is in the {split} set, which must not be analysed")
        for i in range(n):
            if runs[e][i]:
                rows.append({"split": split, "run": i + 1, "exam": float(df.loc[e, "overall_band"]),
                             "grader": task_band(runs[e][i])})
    r = pd.DataFrame(rows)
    count = lambda s: r[r.split == s].groupby("run").size().max()
    print(f"{Path(args.file).name}: prompt {settings['prompt_version']}, {n} runs; "
          f"Cambridge essays: train {count('train')}, tune {count('tune')}")

    out = {"file": Path(args.file).name, "settings": settings, "tables": {}}
    print("\n=== 1. Rows: grader overall band; columns: examiner band; cells: essays ===")
    for i in range(1, n + 1):
        s = r[r.run == i]
        table = pd.crosstab(s.grader, s.exam, margins=True, margins_name="total")
        print(f"\nRun {i}:\n{table.to_string()}")
        out["tables"][f"run {i}"] = {str(g): {str(b): int(v) for b, v in row.items()} for g, row in table.iterrows()}
    avg = r.groupby("exam").grader.agg(["count", "mean", "min", "max"]).round(2)
    print("\nAverage grader band per examiner band (all runs; count = gradings):\n" + avg.to_string())
    out["average_grader_per_examiner_band"] = {str(b): float(m) for b, m in avg["mean"].items()}

    train = r[r.split == "train"]
    print("\n=== 2. Correction rules, chosen on train (all runs pooled) ===")
    fit = [(rule, stats(train.exam, [apply(rule, g) for g in train.grader])) for rule in RULES]
    for rule, s in fit:
        print(f"  {rule_name(rule):<28} {line(s)}")
    best = max(fit, key=lambda x: (x[1]["within_half"], x[1]["exact"], -abs(x[1]["bias"])))[0]
    print(f"\nBest on train (most within half a band, then exact, then smallest bias): {rule_name(best)}")
    out["train_rules"] = {rule_name(rule): s for rule, s in fit}
    out["best_rule"] = rule_name(best)
    out["before_after"] = {}
    for split in ("train", "tune"):
        for i in range(1, n + 1):
            s = r[(r.split == split) & (r.run == i)]
            b, a = stats(s.exam, s.grader), stats(s.exam, [apply(best, g) for g in s.grader])
            print(f"  {split} run {i} (n={b['n']}): within {b['within_half']} -> {a['within_half']}, "
                  f"exact {b['exact']} -> {a['exact']}, QWK {b['qwk']:.2f} -> {a['qwk']:.2f}, "
                  f"bias {b['bias']:+.2f} -> {a['bias']:+.2f}")
            out["before_after"][f"{split} run {i}"] = {"before": b, "after": a}

    path = ROOT / "results" / f"calibration_{datetime.now().strftime('%Y%m%d-%H%M')}.json"
    path.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
