"""
Phase 2: baseline scorer. Sends each essay with the official band descriptors to Claude (no training,
no example essays), gets the four criterion bands back as JSON, runs everything twice and reports the scorecard.

Reads:  DATA_DIR/clean/essays_cambridge.xlsx  (candidate scripts with an examiner band, for the scorecard;
                                                examiner model answers, for the separate model answer check)
        DATA_DIR/reference/ielts_writing_band_descriptors.pdf
Writes: results/baseline_<split>_<date-time>.json          settings + scorecard (no essay text)
        results/baseline_<split>_<date-time>_essays.jsonl  bands per essay (kept out of Git by .gitignore)

Only the train or tune set can be scored. The test set is never read (CLAUDE.md).

Needs ANTHROPIC_API_KEY in .env. Run from the project folder, with (.venv) active:
    python src/writing/baseline_scorer.py --dry-run     # builds the prompts, no API calls, no cost
    python src/writing/baseline_scorer.py               # pilot: train set, 2 runs
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import anthropic
import pandas as pd
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from descriptors import descriptors_text, load_descriptors  # noqa: E402
from shared.model_answer_check import format_model_answer_check, model_answer_check  # noqa: E402
from shared.scorecard import CRITERIA, format_scorecard, scorecard, task_band  # noqa: E402
from shared.split import split_of  # noqa: E402

MODEL = "claude-opus-5-5"  # fixed model version, saved in the results file
EFFORT = "high"            # how much the model thinks before answering; saved in the results file
# USD per million tokens for MODEL, for the cost line only (cache write = 1.25 x input)
PRICE = {"input": 4.00, "cache_write": 5.00, "cache_read": 0.20, "output": 20.00}
ROOT = Path(__file__).resolve().parents[2]

SCHEMA = {
    "type": "object",
    "properties": {c: {"type": "integer"} for c in CRITERIA},
    "required": CRITERIA,
    "additionalProperties": False,
}

FEEDBACK_LINE = (
    "\nAlso return \"feedback\": 2 or 3 sentences written to the candidate, in plain English, that they could act on "
    "to raise their score. Base it on the weakest criteria. Do not mention band numbers.")

TASK_NAMES = {"T1_ACADEMIC": "Academic Writing Task 1", "T1_GT": "General Training Writing Task 1",
              "T2": "Writing Task 2"}


def system_prompt(task_type, descriptors, feedback=False):
    """Same text for every essay of one task type, so it can be cached.
    feedback=True also asks for 2-3 sentences of feedback (claude_cli_grader.py); False keeps the original prompt."""
    task1 = task_type != "T2"
    module = "Academic" if task_type == "T1_ACADEMIC" else "General Training"
    task_rules = (
        f"- TR_TA is Task Achievement. The visual (chart, table, diagram, map or process) is described to you in "
        f"words, because you cannot see it. Use that description to judge whether the response selects the key "
        f"features, reports the data accurately and gives an overview.\n"
        f"- This is the {module} module: apply the lines marked ({module}) and ignore the lines for the other module."
        if task1 else
        "- TR_TA is Task Response."
    )
    return f"""You are an experienced IELTS Writing examiner. You rate one {TASK_NAMES[task_type]} response on the four official criteria, using the official band descriptors below (updated May 2023).

How to rate:
- Rate each criterion on its own, as a whole band from 0 to 9.
- A response must fully fit the positive features of a band to be given that band. If it does not fully fit, give the band below.
- Text in **bold** in the descriptors marks negative features that limit a rating: a response showing a bold feature cannot be rated above the band where that feature appears, for that criterion.
- A response of 20 words or fewer is rated Band 1 on every criterion.
- Language copied from the task prompt (the rubric) does not count towards the rating: judge only the candidate's own words.
- The response is reproduced exactly as the candidate wrote it, including spelling, grammar and punctuation errors and paragraph breaks. These are the candidate's own and are part of what you rate.
{task_rules}

Return JSON with four integers: TR_TA (Task {"Achievement" if task1 else "Response"}), CC (Coherence & Cohesion), LR (Lexical Resource), GRA (Grammatical Range & Accuracy).{FEEDBACK_LINE if feedback else ""}

OFFICIAL BAND DESCRIPTORS: WRITING TASK {1 if task1 else 2}

{descriptors_text(descriptors["T1" if task1 else "T2"])}"""


def user_prompt(row):
    parts = [f"<task_prompt>\n{row.question_text}\n</task_prompt>"]
    if row.task_type != "T2":
        parts.append(f"<visual_description>\n{row.task1_visual_notes}\n</visual_description>")
    parts.append(f"<response word_count=\"{row.word_count}\">\n{row.essay_text}\n</response>")
    return "\n\n".join(parts)


def score_essay(client, system, user):
    """Returns (bands dict or None, usage dict, problem text)."""
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
            output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
        )
    except anthropic.AuthenticationError:
        sys.exit("The API key was rejected. Check ANTHROPIC_API_KEY in .env.")
    except anthropic.BadRequestError as e:
        return None, {}, f"request rejected: {e.message}"
    except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
        return None, {}, f"API error after retries: {e}"
    u = response.usage
    usage = {"input": u.input_tokens, "cache_write": u.cache_creation_input_tokens or 0,
             "cache_read": u.cache_read_input_tokens or 0, "output": u.output_tokens}
    if response.stop_reason != "end_turn":
        return None, usage, f"stopped early: {response.stop_reason}"
    text = next(b.text for b in response.content if b.type == "text")
    bands = json.loads(text)
    if not all(isinstance(bands[c], int) and 0 <= bands[c] <= 9 for c in CRITERIA):
        return None, usage, f"bands out of range: {bands}"
    return bands, usage, ""


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["train", "tune"], default="train")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--limit", type=int, help="score only the first N essays (pipeline check)")
    ap.add_argument("--dry-run", action="store_true", help="build the prompts and stop: no API calls")
    args = ap.parse_args()

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx")
    df["split"] = df.question_id.map(split_of)
    models = df[(df.script_type == "MODEL_ANSWER") & (df.split == args.split)].sort_values("essay_id")
    df = df[(df.script_type == "CANDIDATE") & df.overall_band.notna()].copy()
    print("Essays per set:", df.split.value_counts().to_dict(), "(test set is never scored here)")
    df = df[df.split == args.split].sort_values("essay_id")
    if args.limit:
        df, models = df.head(args.limit), models.head(args.limit)
    print(f"Scoring {len(df)} {args.split} essays + {len(models)} model answers (check only) "
          f"x {args.runs} runs with {MODEL}, effort {EFFORT}")

    descriptors = load_descriptors(data / "reference" / "ielts_writing_band_descriptors.pdf")
    systems = {t: system_prompt(t, descriptors) for t in TASK_NAMES}

    if args.dry_run:
        row = df.iloc[0]
        print(f"\n--- system prompt for {row.task_type} ({len(systems[row.task_type])} characters) ---")
        print(systems[row.task_type][:1500] + "\n[... descriptors continue ...]")
        print(f"\n--- user message for {row.essay_id} ---\n{user_prompt(row)[:1500]}")
        print("\nDry run: no API calls made.")
        return
    if not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")):
        sys.exit("No API key: add ANTHROPIC_API_KEY=... to .env (never commit .env).")

    client = anthropic.Anthropic()
    todo = pd.concat([df, models])
    per_essay = {r.essay_id: {"essay_id": r.essay_id, "task_type": r.task_type, "script_type": r.script_type,
                              "examiner_band": float(r.overall_band) if r.script_type == "CANDIDATE" else None,
                              "examiner_criteria": None, "runs": [], "problems": []} for r in todo.itertuples()}
    total = {k: 0 for k in PRICE}
    for run in range(1, args.runs + 1):
        print(f"\nRun {run}")
        for r in todo.itertuples():
            e = per_essay[r.essay_id]
            if r.word_count <= 20:  # rubric rule: 20 words or fewer = Band 1, no need to ask the model
                bands, usage, problem = {c: 1 for c in CRITERIA}, {}, ""
            else:
                bands, usage, problem = score_essay(client, systems[r.task_type], user_prompt(r))
            for k, v in usage.items():
                total[k] += v
            e["runs"].append(bands)
            if problem:
                e["problems"].append(f"run {run}: {problem}")
            shown = " ".join(f"{c}={bands[c]}" for c in CRITERIA) + f" -> {task_band(bands)}" if bands else problem
            examiner = r.overall_band if r.script_type == "CANDIDATE" else "n/a"
            print(f"  {r.essay_id:<20} examiner {examiner:<4} model {shown}")

    card = scorecard([e for e in per_essay.values() if e["script_type"] == "CANDIDATE"])
    check, check_rows = model_answer_check([e for e in per_essay.values() if e["script_type"] == "MODEL_ANSWER"])
    cost = sum(total[k] * PRICE[k] for k in PRICE) / 1e6
    print("\n" + format_scorecard(card))
    print("\n" + format_model_answer_check(check, check_rows))
    print(f"\nTokens: {total}   cost about ${cost:.2f}")

    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    out = ROOT / "results" / f"baseline_{args.split}_{stamp}"
    out.parent.mkdir(exist_ok=True)
    settings = {
        "phase": "2 baseline (rubric only, no examples)", "date": datetime.now().isoformat(timespec="seconds"),
        "model": MODEL, "effort": EFFORT, "thinking": "adaptive (always on for this model)",
        "temperature": "not sent: the API rejects sampling parameters since 2026-10-21",
        "split": args.split, "runs": args.runs, "limit": args.limit,
        "task_band_rule": "mean of 4 criteria, rounded to nearest half band (.25 up, .75 up); TO CONFIRM",
        "prompt_sha256": {t: hashlib.sha256(s.encode()).hexdigest()[:12] for t, s in systems.items()},
        "data_file": "clean/essays_cambridge.xlsx",
    }
    Path(f"{out}.json").write_text(json.dumps(
        {"settings": settings, "scorecard": card, "model_answer_check": check, "tokens": total, "cost_usd": round(cost, 2)}, indent=2))
    with open(f"{out}_essays.jsonl", "w", encoding="utf-8") as f:
        for e in per_essay.values():
            f.write(json.dumps(e) + "\n")
    print(f"Saved {out}.json and {out.name}_essays.jsonl")


if __name__ == "__main__":
    main()
