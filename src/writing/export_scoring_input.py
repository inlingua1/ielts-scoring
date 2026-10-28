"""
Export what an outside scoring model may see, for running the baseline somewhere else (e.g. a Kaggle notebook).

Writes to DATA_DIR/clean/:
    scoring_input_<split>.jsonl  one essay per line: essay_id, task_type, question_text, task1_visual_notes, essay_text
                                 (no bands, no examiner comments, no test-set essays)
    scoring_input_<split>_model_answers.jsonl  the examiner model answers in the same set, same columns
                                 (scored only for the model answer check, never for the scorecard)
    rubric_prompts.json          the exact system prompt baseline_scorer.py uses for each task type, with its hash

Run from the project folder, with (.venv) active. Nothing is sent anywhere; the files stay in DATA_DIR.
    python src/writing/export_scoring_input.py            # train set (the pilot)
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT, TASK_NAMES, system_prompt
from descriptors import load_descriptors

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.split import split_of  # noqa: E402

FIELDS = ["essay_id", "task_type", "question_text", "task1_visual_notes", "essay_text"]


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["train", "tune"], default="train")  # never test
    args = ap.parse_args()

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx")
    df = df[df.question_id.map(split_of) == args.split].sort_values("essay_id")
    df["task1_visual_notes"] = df.task1_visual_notes.fillna("")
    models = df[df.script_type == "MODEL_ANSWER"]
    df = df[(df.script_type == "CANDIDATE") & df.overall_band.notna()]

    out = data / "clean" / f"scoring_input_{args.split}.jsonl"
    models_out = data / "clean" / f"scoring_input_{args.split}_model_answers.jsonl"
    for rows, path in ((df, out), (models, models_out)):
        with open(path, "w", encoding="utf-8") as f:
            for row in rows[FIELDS].to_dict("records"):
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    descriptors = load_descriptors(data / "reference" / "ielts_writing_band_descriptors.pdf")
    prompts = {t: system_prompt(t, descriptors) for t in TASK_NAMES}
    (data / "clean" / "rubric_prompts.json").write_text(json.dumps({
        "source": "src/writing/baseline_scorer.py system_prompt()",
        "prompt_sha256": {t: hashlib.sha256(s.encode()).hexdigest()[:12] for t, s in prompts.items()},
        "system_prompts": prompts,
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Saved {len(df)} {args.split} essays to {out}")
    print(f"Saved {len(models)} {args.split} model answers to {models_out}")
    print(f"Saved rubric prompts to {data / 'clean' / 'rubric_prompts.json'}")
    print("Columns:", ", ".join(FIELDS), "(no bands, no examiner comments)")


if __name__ == "__main__":
    main()
