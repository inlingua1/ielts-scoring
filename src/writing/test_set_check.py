"""
The final test-set check: scores the one claude_cli_grader.py run made with --test-set (the chosen grader on the
held-out test set, 2 gradings per essay) against the examiner bands (Cambridge) and teacher bands (school).

Reports the shared scorecard for all, Cambridge and school candidate essays (accuracy per band, consistency),
and the model answer check. Exits if the run file is not a --test-set run of the final grader (H prompt file,
message format, school essays included) or holds any train or tune essay.
The scorecards print totals only; the model answer check lists each model answer's bands, as in every run.

Run from the project folder, with (.venv) active:
    python src/writing/test_set_check.py "<DATA_DIR>/clean/claude_grading_<stamp>.xlsx"
Writes results/test_set_check_<date-time>.json (totals only: no essay text, no essay IDs).
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT
from claude_cli_grader import PROTOTYPE_FILE
from compare_claude_runs import load
from school_examples import graded_samples

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.model_answer_check import format_model_answer_check, model_answer_check  # noqa: E402
from shared.scorecard import format_scorecard, scorecard  # noqa: E402
from shared.split import split_of  # noqa: E402

FINAL_GRADER = {"examples_set": "prototype", "prompt_file": PROTOTYPE_FILE, "message_format": "True",
                "with_school": "True", "graded_sets": '["test"]'}


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("file", help="the --test-set run (claude_grading_<stamp>.xlsx)")
    args = ap.parse_args()

    settings, n, runs, kinds, cost, recovered = load(args.file)
    wrong = {k: settings.get(k) for k, v in FINAL_GRADER.items() if str(settings.get(k)) != v}
    if wrong:
        sys.exit(f"Not a --test-set run of the final grader: {wrong}")

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx").assign(source="CAMBRIDGE")
    school = graded_samples(data, ("test",))
    df = pd.concat([df, school[["essay_id", "question_id", "overall_band", "source"]]]).set_index("essay_id")
    if any(split_of(df.loc[e, "question_id"]) != "test" for e in runs):
        sys.exit("The run holds essays outside the test set.")

    cand = sorted(e for e, k in kinds.items() if k == "CANDIDATE")
    models = sorted(e for e, k in kinds.items() if k == "MODEL_ANSWER")
    print(f"Test-set run {Path(args.file).name}: {settings['model']} at {settings['effort']}, {settings['prompt_version']}, "
          f"{n} gradings per essay; {len(cand)} candidate essays, {len(models)} model answers")

    cards = {}
    for group, src, who in (("all", None, "examiner or teacher"), ("cambridge", "CAMBRIDGE", "examiner"),
                            ("school", "SCHOOL", "teacher")):
        ids = [e for e in cand if src is None or df.loc[e, "source"] == src]
        if not ids:
            continue
        cards[group] = scorecard([{"essay_id": e, "examiner_band": float(df.loc[e, "overall_band"]),
                                   "runs": runs[e]} for e in ids])
        print(f"\n=== {group} candidate essays ({len(ids)}), against the {who} band ===")
        print(format_scorecard(cards[group]))

    check, check_rows = model_answer_check([{"essay_id": e, "runs": runs[e]} for e in models])
    print("\n" + format_model_answer_check(check, check_rows))
    print("\nCost (API-equivalent): " + " | ".join(f"run {i + 1} ${c:.2f}" for i, c in enumerate(cost))
          + f"; recovered answers: {sum(recovered)}")

    out = ROOT / "results" / f"test_set_check_{datetime.now().strftime('%Y%m%d-%H%M')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"run": {"file": Path(args.file).name, "settings": settings},
                               "scorecards": cards, "model_answer_check": check,
                               "cost_usd": cost, "recovered": recovered}, indent=2, default=str))
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
