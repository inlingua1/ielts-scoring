"""
Score a results file from the Kaggle notebook (notebooks/baseline_open_model_kaggle.ipynb) against the examiner bands,
with the same scorecard as baseline_scorer.py, so the open model and the API baseline can be compared directly.

The examiner bands never leave this computer: they are read here from DATA_DIR/clean/essays_cambridge.xlsx.

Run from the project folder, with (.venv) active:
    python src/writing/score_open_model_results.py results/open_model_results_20261028-1030.jsonl
Writes results/open_model_<split>_<date-time>.json (settings + scorecard, no essay text).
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.model_answer_check import format_model_answer_check, model_answer_check  # noqa: E402
from shared.scorecard import CRITERIA, format_scorecard, scorecard, task_band  # noqa: E402
from shared.split import split_of  # noqa: E402


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("results_file", help="the .jsonl file downloaded from Kaggle")
    args = ap.parse_args()

    lines = [json.loads(l) for l in Path(args.results_file).read_text(encoding="utf-8").splitlines() if l.strip()]
    settings, rows = lines[0]["settings"], lines[1:]

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx").set_index("essay_id")
    unknown = [r["essay_id"] for r in rows if r["essay_id"] not in df.index]
    if unknown:
        sys.exit(f"Essay ids not in essays_cambridge.xlsx: {unknown}")
    test = [r["essay_id"] for r in rows if split_of(df.loc[r["essay_id"], "question_id"]) == "test"]
    if test:
        sys.exit(f"These are test-set essays and must not be scored here: {test}")

    # Model answers are told apart by the spreadsheet, not by the results file
    is_model = lambda r: df.loc[r["essay_id"], "script_type"] == "MODEL_ANSWER"
    essays = [{"essay_id": r["essay_id"], "examiner_band": None if is_model(r) else float(df.loc[r["essay_id"], "overall_band"]),
               "examiner_criteria": None, "runs": r["runs"]} for r in rows]
    for e, r in zip(essays, rows):
        shown = " | ".join(" ".join(f"{c}={b[c]}" for c in CRITERIA) + f" -> {task_band(b)}" if b else "failed"
                           for b in e["runs"])
        print(f"{e['essay_id']:<20} examiner {'n/a' if e['examiner_band'] is None else e['examiner_band']:<4} model {shown}")
        for p in r.get("problems", []):
            print(f"{'':<20} problem: {p}")

    card = scorecard([e for e, r in zip(essays, rows) if not is_model(r)])
    check, check_rows = model_answer_check([e for e, r in zip(essays, rows) if is_model(r)])
    print(f"\nModel: {settings['model']}  ({settings['decoding']})")
    print(format_scorecard(card))
    print("\n" + format_model_answer_check(check, check_rows))

    out = ROOT / "results" / f"open_model_{settings.get('split', 'train')}_{datetime.now().strftime('%Y%m%d-%H%M')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"settings": settings, "scorecard": card, "model_answer_check": check,
                               "source_file": Path(args.results_file).name}, indent=2))
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
