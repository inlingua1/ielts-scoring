"""
Compare a finished claude_cli_grader.py run with the examiner bands. Run only after every grading session is done:
this is the first place the examiner bands of the graded essays are read.

Reports, for each run: exact matches, off by half a band, off by 1 band or more, average difference and its
direction; the full scorecard next to the Qwen pilot; the model answer check; the essays with the biggest differences.

Run from the project folder, with (.venv) active:
    python src/writing/compare_claude_grading.py "<DATA_DIR>/clean/claude_grading_20261029-1500.xlsx"
Writes results/claude_cli_<date-time>.json (settings + totals: no essay text, no essay IDs).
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.model_answer_check import format_model_answer_check, model_answer_check  # noqa: E402
from shared.scorecard import CRITERIA, format_scorecard, scorecard, task_band  # noqa: E402
from shared.split import split_of  # noqa: E402

QWEN_PILOT = ROOT / "results" / "open_model_train_20261027-1521.json"
QWEN_PILOT_BOOKS = ("C2023A", "C2024A", "C2025A")  # the books the Qwen pilot's 12 train essays came from


def runs_of(row, n_runs):
    return [None if pd.isna(row[f"run{i}_overall"]) else {c: int(row[f"run{i}_{c}"]) for c in CRITERIA}
            for i in range(1, n_runs + 1)]


def differences(card_essays, n_runs):
    """Exact / off by 0.5 / off by 1+ counts and the average difference, per run."""
    out = []
    for i in range(n_runs):
        diff = np.array([task_band(e["runs"][i]) - e["examiner_band"] for e in card_essays if e["runs"][i]])
        out.append({"n": len(diff), "exact": int((diff == 0).sum()), "off_half": int((np.abs(diff) == 0.5).sum()),
                    "off_1_or_more": int((np.abs(diff) >= 1).sum()), "average_difference": float(diff.mean()),
                    "average_absolute_difference": float(np.abs(diff).mean()),
                    "too_high": int((diff > 0).sum()), "too_low": int((diff < 0).sum())})
    return out


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("grading_file", help="claude_grading_<stamp>.xlsx written by claude_cli_grader.py")
    args = ap.parse_args()

    grades = pd.read_excel(args.grading_file, sheet_name="grades")
    settings = dict(pd.read_excel(args.grading_file, sheet_name="settings").values)
    n_runs = int(settings["runs"])

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx").set_index("essay_id")
    test = [e for e in grades.essay_id if split_of(df.loc[e, "question_id"]) == "test"]
    if test:
        sys.exit(f"These are test-set essays and must not be compared here: {test}")

    essays = [{"essay_id": r.essay_id, "set": r.set, "examiner_band": float(df.loc[r.essay_id, "overall_band"]),
               "examiner_criteria": None, "runs": runs_of(r._asdict(), n_runs)}
              for r in grades[grades.script_type == "CANDIDATE"].itertuples()]
    models = [{"essay_id": r.essay_id, "runs": runs_of(r._asdict(), n_runs)}
              for r in grades[grades.script_type == "MODEL_ANSWER"].itertuples()]

    card = scorecard(essays)
    complete = [e for e in essays if all(e["runs"])]
    diffs = differences(complete, n_runs)
    print(f"Claude grading {Path(args.grading_file).name}: {settings['model']}, effort {settings['effort']}, "
          f"prompt {settings['prompt_version']}")
    for i, d in enumerate(diffs, start=1):
        print(f"\nRun {i}: {d['n']} essays")
        print(f"  Exact match:            {d['exact']}")
        print(f"  Off by half a band:     {d['off_half']}   (within half a band: {d['exact'] + d['off_half']})")
        print(f"  Off by 1 band or more:  {d['off_1_or_more']}")
        print(f"  Average difference:     {d['average_difference']:+.2f} bands (+ = Claude higher than the examiner); "
              f"average size of difference {d['average_absolute_difference']:.2f}")
        print(f"  Claude higher: {d['too_high']}, lower: {d['too_low']}, same: {d['exact']}")

    print("\n=== Scorecard: all graded candidate essays (train + tune) ===")
    print(format_scorecard(card))
    by_set = {s: scorecard([e for e in essays if e["set"] == s]) for s in ("train", "tune")}
    for s, c in by_set.items():
        print(f"  {s}: {c['n_essays']} essays, run 1 within half a band "
              f"{c['runs'][0]['within_half_band']:.0%}, exact {c['runs'][0]['exact_match']:.0%}" if c.get("runs") else "")
    overlap = scorecard([e for e in essays if e["set"] == "train" and e["essay_id"].startswith(QWEN_PILOT_BOOKS)])

    qwen = json.loads(QWEN_PILOT.read_text())["scorecard"]
    pct = lambda x: "n/a" if x is None else f"{x:.0%}"
    rows = [("Essays", lambda c: str(c["n_essays"])),
            ("Failed", lambda c: str(c["n_failed"])),
            ("Consistency (2 runs)", lambda c: pct(c.get("consistency"))),
            ("Within half a band, run 1", lambda c: pct(c["runs"][0]["within_half_band"])),
            ("Exact match, run 1", lambda c: pct(c["runs"][0]["exact_match"])),
            ("QWK, run 1", lambda c: "n/a" if c["runs"][0]["qwk"] is None else f"{c['runs'][0]['qwk']:.2f}"),
            ("Average bias, run 1", lambda c: f"{c['runs'][0]['average_bias']:+.2f}"),
            ("Ref: constant band", lambda c: str(c["reference"]["constant_band"])),
            ("Ref: within half a band", lambda c: pct(c["reference"]["within_half_band"])),
            ("Ref: exact match", lambda c: pct(c["reference"]["exact_match"]))]
    cols = [("Claude, all", card), ("Claude, Qwen's books", overlap), ("Qwen pilot", qwen)]
    note = ", 3 of them Claude's examples" if settings.get("examples_set", "cambridge") == "cambridge" else ""
    print(f"\n=== Side by side (Qwen pilot: 12 train essays from 2023-2025{note}) ===")
    print(f"{'':<28}" + "".join(f"{n:>22}" for n, _ in cols))
    for label, f in rows:
        print(f"{label:<28}" + "".join(f"{f(c):>22}" for _, c in cols))

    check, check_rows = model_answer_check(models)
    print("\n" + format_model_answer_check(check, check_rows))

    worst = sorted(complete, key=lambda e: -np.mean([abs(task_band(r) - e["examiner_band"]) for r in e["runs"]]))[:3]
    print("\nBiggest differences (for a teacher to look at):")
    for e in worst:
        print(f"  {e['essay_id']:<20} examiner {e['examiner_band']}   Claude "
              + " | ".join(str(task_band(r)) for r in e["runs"]))

    out = ROOT / "results" / f"claude_cli_{datetime.now().strftime('%Y%m%d-%H%M')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"settings": settings, "scorecard": card, "scorecard_by_set": by_set,
                               "scorecard_qwen_pilot_books": overlap, "differences": diffs,
                               "model_answer_check": check, "grading_file": Path(args.grading_file).name}, indent=2))
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
