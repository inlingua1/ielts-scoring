"""
Compare two finished claude_cli_grader.py runs side by side on the same essays (a fair comparison).

  - Same essays: the candidate essays graded in both runs, old run next to new run.
  - Former Cambridge examples: the 6 essays that were examples in the cli-v1 run (so not graded there),
    shown separately with the new run's bands.
  - Model answer check for both runs.

Per run: exact, within half a band, off by 1 band or more, average difference, bias at 6.5 and above, QWK;
consistency (same 4 bands on both runs) per grading file.

Run from the project folder, with (.venv) active:
    python src/writing/compare_claude_runs.py "<DATA_DIR>/clean/claude_grading_<old>.xlsx" "<DATA_DIR>/clean/claude_grading_<new>.xlsx"
Writes results/claude_cli_compare_<date-time>.json (totals only: no essay text, no essay IDs).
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
from claude_cli_grader import CAMBRIDGE_EXAMPLES
from compare_claude_grading import runs_of

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.model_answer_check import format_model_answer_check, model_answer_check  # noqa: E402
from shared.scorecard import _qwk, task_band  # noqa: E402
from shared.split import split_of  # noqa: E402

HIGH = 6.5  # "bias at 6.5 and above": essays the examiner gave 6.5 or more
FORMER_EXAMPLES = [e for t in CAMBRIDGE_EXAMPLES.values() for e in t]


def load(path):
    grades = pd.read_excel(path, sheet_name="grades")
    settings = dict(pd.read_excel(path, sheet_name="settings").values)
    n = int(settings["runs"])
    runs = {r.essay_id: runs_of(r._asdict(), n) for r in grades.itertuples()}
    kinds = dict(zip(grades.essay_id, grades.script_type))
    return settings, n, runs, kinds


def metrics(true, pred):
    true, pred = np.array(true), np.array(pred)
    d = pred - true
    high = true >= HIGH
    return {"n": len(d), "exact": int((d == 0).sum()), "within_half": int((np.abs(d) <= 0.5).sum()),
            "off_1_or_more": int((np.abs(d) >= 1).sum()), "average_difference": float(d.mean()),
            "n_high": int(high.sum()), "bias_high": float(d[high].mean()) if high.any() else None,
            "qwk": _qwk(list(true), list(pred))}


def consistency(runs, ids):
    done = [runs[e] for e in ids if all(runs[e])]
    return {"n": len(done), "same": sum(all(r == rs[0] for r in rs) for rs in done)}


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("old", help="earlier claude_grading_<stamp>.xlsx")
    ap.add_argument("new", help="later claude_grading_<stamp>.xlsx")
    args = ap.parse_args()

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx").set_index("essay_id")
    runs_files = {"old": load(args.old), "new": load(args.new)}
    for name, (_, _, runs, _) in runs_files.items():
        test = [e for e in runs if split_of(df.loc[e, "question_id"]) == "test"]
        if test:
            sys.exit(f"{name} run has test-set essays, which must not be compared: {test}")

    (s_old, n_old, r_old, k_old), (s_new, n_new, r_new, k_new) = runs_files["old"], runs_files["new"]
    label = {"old": f"{s_old['prompt_version']} {Path(args.old).stem[-13:]}",
             "new": f"{s_new['prompt_version']} {Path(args.new).stem[-13:]}"}
    cand = lambda kinds: {e for e, k in kinds.items() if k == "CANDIDATE"}
    same = sorted(e for e in cand(k_old) & cand(k_new) if all(r_old[e]) and all(r_new[e]))
    former = [e for e in FORMER_EXAMPLES if e in r_new]
    band = lambda e: float(df.loc[e, "overall_band"])

    cols, table = [], {}
    for name, runs, n in (("old", r_old, n_old), ("new", r_new, n_new)):
        for i in range(n):
            col = f"{label[name]} run {i + 1}"
            cols.append(col)
            table[col] = metrics([band(e) for e in same], [task_band(runs[e][i]) for e in same])
    cons = {label["old"]: consistency(r_old, same), label["new"]: consistency(r_new, same)}

    pct = lambda k, m: f"{m[k]} ({m[k] / m['n']:.0%})"
    sign = lambda x: "n/a" if x is None else f"{x:+.2f}"
    rows = [("Exact match", lambda m: pct("exact", m)),
            ("Within half a band", lambda m: pct("within_half", m)),
            ("Off by 1 band or more", lambda m: pct("off_1_or_more", m)),
            ("Average difference", lambda m: sign(m["average_difference"])),
            (f"Bias at {HIGH}+ (n={table[cols[0]]['n_high']})", lambda m: sign(m["bias_high"])),
            ("QWK", lambda m: "n/a" if m["qwk"] is None else f"{m['qwk']:.2f}")]
    w = max(len(c) for c in cols) + 2
    print(f"=== Same {len(same)} essays graded in both runs (+ = Claude higher than the examiner) ===")
    print(f"{'':<30}" + "".join(f"{c:>{w}}" for c in cols))
    for name, f in rows:
        print(f"{name:<30}" + "".join(f"{f(table[c]):>{w}}" for c in cols))
    print("Consistency (same 4 bands on both runs): "
          + "   ".join(f"{k}: {v['same']} of {v['n']} ({v['same'] / v['n']:.0%})" for k, v in cons.items()))

    print(f"\n=== Former Cambridge example essays (examples in {s_old['prompt_version']}, so graded only in the new run) ===")
    for e in former:
        bands = [task_band(r) if r else None for r in r_new[e]]
        print(f"  {e:<20} examiner {band(e)}   Claude " + " | ".join(str(b) for b in bands))
    done = [e for e in former if all(r_new[e])]
    former_m = [metrics([band(e) for e in done], [task_band(r_new[e][i]) for e in done]) for i in range(n_new)]
    for i, m in enumerate(former_m, start=1):
        print(f"  Run {i}: exact {m['exact']}, within half a band {m['within_half']}, 1+ off {m['off_1_or_more']} "
              f"of {m['n']}; average difference {sign(m['average_difference'])}")
    former_c = consistency(r_new, former)
    print(f"  Consistency: {former_c['same']} of {former_c['n']}")

    checks = {}
    for name, runs, kinds in (("old", r_old, k_old), ("new", r_new, k_new)):
        models = [{"essay_id": e, "runs": runs[e]} for e, k in kinds.items() if k == "MODEL_ANSWER"]
        checks[label[name]], check_rows = model_answer_check(models)
        print(f"\n=== {label[name]} ===\n" + format_model_answer_check(checks[label[name]], check_rows))

    out = ROOT / "results" / f"claude_cli_compare_{datetime.now().strftime('%Y%m%d-%H%M')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"old": {"file": Path(args.old).name, "settings": s_old},
                               "new": {"file": Path(args.new).name, "settings": s_new},
                               "same_essays": {"n": len(same), "per_run": table, "consistency": cons},
                               "former_cambridge_examples": {"n": len(former), "per_run": former_m,
                                                             "consistency": former_c},
                               "model_answer_check": checks}, indent=2, default=str))
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
