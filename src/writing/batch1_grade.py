"""
Writing check set Batch 1: grades the school's student essays with the FROZEN Writing grader v1
(docs/writing-batch1.md, docs/writing-grader-v1.md). Not tuning: nothing about v1 is changed.

v1 exactly as in its validation runs (claude_cli_grader.py --examples prototype --message-format, same functions):
  - the prompt file is the frozen copy, DATA_DIR/frozen/writing_grader_v1/prototype_grader_prompt.json, and the
    run stops if check_frozen_grader finds any change;
  - each essay is graded twice (run 1 for all essays, then run 2), each time in a new, isolated claude -p session;
  - word counts by v1's own method (as parse_cambridge_samples.py), not the teacher's.
Each essay is sent with its question from questions/<question id>.txt and, for Task 1, the chart description from
questions/<question id>_chart_facts.txt (never _chart.txt). teacher_marks.xlsx is never opened here; the
sessions also run without DATA_DIR, in an empty folder, so they can't reach it. batch1_compare.py reads it after.

--prompt-file grades with a v2 candidate instead (DATA_DIR/clean/prototype_grader_prompt_<name>.json, built from
v1 by make_v2_candidate.py) in exactly the same way; v1 is still checked first, and the candidate must keep v1's
model, effort, message templates and output format.

Reads DATA_DIR/student_essays/ and writes to DATA_DIR/results/batch1/ (never into the repository):
    batch1_<stamp>_sessions.jsonl   settings, then one line per session as it finishes (used to resume)
    batch1_<stamp>.xlsx             one row per essay (bands, overall, feedback per run), when all are done
With --prompt-file the stamp starts with the candidate's name, e.g. batch1_v2-candidate-A_20261120-1600.xlsx.

Batch 2 (the independent test of a frozen grader) uses the same code with:
    --batch 2                       Batch 2's essays; results in DATA_DIR/results/batch2/, files batch2_<stamp>
    --frozen writing_grader_v2      grade with that frozen copy (checked first, with v1)
    --model-answers                 also grade the 9 train + tune examiner model answers (CLAUDE.md: model answer
                                    check; never in the scorecard), with their question and visual notes as in
                                    claude_cli_grader.py
    --claude-code 2.1.322           stop before any session if Claude Code is another version

Run from the project folder, with (.venv) active:
    python src/writing/batch1_grade.py --dry-run           # reads the files, prints the plan: no sessions
    python src/writing/batch1_grade.py                     # both runs
    python src/writing/batch1_grade.py --resume <stamp>    # carry on after a stop (usage limit)
    python src/writing/batch1_grade.py --prompt-file prototype_grader_prompt_v2-candidate-A.json
    python src/writing/batch1_grade.py --batch 2 --frozen writing_grader_v2 --model-answers --claude-code 2.1.322
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

import claude_cli_grader as v1
from baseline_scorer import ROOT

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.check_frozen_grader import check  # noqa: E402
from shared.scorecard import CRITERIA, task_band  # noqa: E402

FROZEN = "writing_grader_v1"
BATCHES = {
    1: ["T1-1A", "T1-1B", "T1-2A", "T1-2B", "T1-5A", "T1-5B", "T1-8A", "T1-8B", "T1-8C",
        "T2-2A", "T2-2B", "T2-6A", "T2-6B", "T2-6C", "T2-7A", "T2-7B", "T2-8A", "T2-8B", "T2-8C"],
    2: ["T1-3A", "T1-3B", "T1-3C", "T1-4A", "T1-4B", "T1-6A", "T1-6B", "T1-6C", "T1-7A", "T1-7B",
        "T2-1A", "T2-1B", "T2-3A", "T2-3B", "T2-3C", "T2-4A", "T2-4B", "T2-5A", "T2-5B"],
}
ESSAY_IDS = BATCHES[1]
ID = re.compile(r"^(T[12])-(\d+)[A-Z]$")  # T1-8C: Task 1, question 8, student C -> question T1-Q1.8
WORKERS = 2  # as in v1's validation runs


def read_text(path):
    """A text file as the school example files are read: surrounding blank space removed, at most one blank line."""
    if not path.exists() or not path.read_text(encoding="utf-8-sig").strip():
        sys.exit(f"Missing or empty: {path}")
    return re.sub(r"\n{3,}", "\n\n", path.read_text(encoding="utf-8-sig").strip())


def load_batch(folder, essay_ids=ESSAY_IDS):
    rows = []
    for essay_id in essay_ids:
        task, number = ID.match(essay_id).groups()
        question_id = f"{task}-Q{task[1]}.{number}"
        essay = read_text(folder / "essays" / f"{essay_id}.txt")
        rows.append({"essay_id": essay_id, "question_id": question_id,
                     "task_type": "T1_ACADEMIC" if task == "T1" else "T2",
                     "question_text": read_text(folder / "questions" / f"{question_id}.txt"),
                     "task1_visual_notes": (read_text(folder / "questions" / f"{question_id}_chart_facts.txt")
                                            if task == "T1" else ""),
                     "word_count": len(re.findall(r"[A-Za-z0-9'’-]+", essay)),  # v1's method
                     "essay_text": essay, "script_type": "CANDIDATE"})
    return pd.DataFrame(rows)


def model_answers(data):
    """The train + tune examiner model answers, exactly as claude_cli_grader.py grades them (test set dropped first)."""
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx")
    df = df[df.question_id.map(v1.split_of).isin(["train", "tune"]) & (df.script_type == "MODEL_ANSWER")
            & df.task_type.isin(v1.TASK_TYPES)].copy()
    df["task1_visual_notes"] = df.task1_visual_notes.fillna("")
    return df[["essay_id", "question_id", "script_type"] + v1.INPUT_FIELDS].sort_values("essay_id")


def write_spreadsheet(path, graded, sessions, settings):
    rows = []
    for r in graded.itertuples():
        row = {"essay_id": r.essay_id, "question_id": r.question_id, "script_type": r.script_type,
               "task_type": r.task_type, "word_count_v1": r.word_count}
        for run in range(1, v1.RUNS + 1):
            s = sessions[(r.essay_id, run)]
            for c in CRITERIA:
                row[f"run{run}_{c}"] = s["bands"][c] if s["bands"] else None
            row[f"run{run}_overall"] = task_band(s["bands"]) if s["bands"] else None
            row[f"run{run}_status"] = s["status"] + (f": {s['problem']}" if s["problem"] else "")
            row[f"run{run}_warning"] = s["warning"]
        for run in range(1, v1.RUNS + 1):
            row[f"run{run}_feedback"] = sessions[(r.essay_id, run)]["feedback"]
        rows.append(row)
    with pd.ExcelWriter(path) as xl:
        pd.DataFrame(rows).to_excel(xl, sheet_name="grades", index=False)
        pd.DataFrame([{"setting": k, "value": json.dumps(v) if isinstance(v, (dict, list)) else v}
                      for k, v in settings.items()]).to_excel(xl, sheet_name="settings", index=False)


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="read the files and print the plan: no sessions")
    ap.add_argument("--resume", metavar="STAMP", help="carry on an earlier run, e.g. 20261120-1430")
    ap.add_argument("--prompt-file", help="a v2 candidate in DATA_DIR/clean, e.g. "
                                          "prototype_grader_prompt_v2-candidate-A.json (default: frozen v1)")
    ap.add_argument("--batch", type=int, choices=sorted(BATCHES), default=1, help="which batch (default 1)")
    ap.add_argument("--frozen", default=FROZEN, help=f"the frozen grader to use (default {FROZEN})")
    ap.add_argument("--model-answers", action="store_true", help="also grade the 9 train + tune model answers")
    ap.add_argument("--claude-code", metavar="VERSION", help="stop if Claude Code is not this version, e.g. 2.1.322")
    args = ap.parse_args()
    if args.prompt_file and args.frozen != FROZEN:
        ap.error("--prompt-file builds on v1; use it without --frozen")
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    for name in sorted({FROZEN, args.frozen}):
        problems = check(data / "frozen" / name)
        if problems:
            sys.exit(f"{name} has changed. Stopped:\n  " + "\n  ".join(problems))
    frozen_name = args.frozen
    frozen = data / "frozen" / frozen_name
    proto = json.loads((frozen / "prototype_grader_prompt.json").read_text(encoding="utf-8"))
    prompt_file = f"frozen/{frozen_name}/prototype_grader_prompt.json"
    if args.prompt_file:
        v1_proto, prompt_file = proto, f"clean/{args.prompt_file}"
        proto = json.loads((data / prompt_file).read_text(encoding="utf-8"))
        same = ("model", "effort", "user_message_templates", "output_schema")
        if FROZEN not in str(proto.get("variant_of")) or any(proto[k] != v1_proto[k] for k in same):
            sys.exit(f"{args.prompt_file} is not a v1-based candidate with v1's {', '.join(same)}: stopped.")
    v1.MODEL = proto["model"]  # used by every session's command and checked against the answering model
    if v1.MODEL != "claude-opus-5-5" or proto["effort"] != v1.EFFORT:
        sys.exit(f"Frozen prompt file is for {proto['model']} at {proto['effort']}, not v1's claude-opus-5-5 at high")
    prompts, templates = proto["system_prompts"], proto["user_message_templates"]
    sha = {t: hashlib.sha256(s.encode()).hexdigest()[:12] for t, s in prompts.items()}

    essay_ids = BATCHES[args.batch]
    graded = load_batch(data / "student_essays", essay_ids)
    if args.model_answers:
        graded = pd.concat([graded, model_answers(data)], ignore_index=True)
    claude = v1.find_claude()
    version = subprocess.run([claude, "--version"], capture_output=True, text=True).stdout.strip()
    if args.claude_code and version.split()[0] != args.claude_code:
        sys.exit(f"Claude Code is {version}, not {args.claude_code}: stopped before any session.")
    print(f"{frozen_name}: unchanged. Batch {args.batch}. Grading with {proto['version']} ({prompt_file}).")
    print(f"Model {v1.MODEL}, effort {v1.EFFORT}, prompt hashes {sha}")
    print(f"Claude Code {version}: {claude}")
    cand = graded.script_type == "CANDIDATE"
    print(f"Essays: {cand.sum()} ({(graded.task_type[cand] == 'T1_ACADEMIC').sum()} Task 1, "
          f"{(graded.task_type[cand] == 'T2').sum()} Task 2), model answers: {(~cand).sum()}; sessions: "
          f"{len(graded)} x {v1.RUNS} runs = {len(graded) * v1.RUNS}, {WORKERS} at a time")
    for r in graded.itertuples():
        print(f"  {r.essay_id:20} {r.question_id:20} {r.word_count:4} words (v1 count)"
              + (f", chart {len(r.task1_visual_notes)} characters" if r.task1_visual_notes else ""))
    if args.dry_run:
        print("\nExample message (first essay), as sent after the instructions:\n")
        print(v1.user_message(graded.iloc[0], templates[graded.iloc[0].task_type]))
        print("\nDry run: no sessions started.")
        return

    out_dir = data / "results" / f"batch{args.batch}"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = args.resume or ((f"{proto['version']}_" if args.prompt_file else "")
                            + (f"{frozen_name.replace('writing_grader_', '')}_" if frozen_name != FROZEN else "")
                            + datetime.now().strftime("%Y%m%d-%H%M"))
    log_path = out_dir / f"batch{args.batch}_{stamp}_sessions.jsonl"
    sessions = {}
    if args.resume:
        for line in log_path.read_text(encoding="utf-8").splitlines():
            s = json.loads(line)
            if "settings" in s:
                settings = s["settings"]
                if settings["prompt_sha256"] != sha or settings["model"] != v1.MODEL:
                    sys.exit("The prompts or model changed since this run started: start a new run instead.")
            else:
                sessions[(s["essay_id"], s["run"])] = s
        print(f"Resuming {stamp}: {len(sessions)} sessions already done")
    else:
        settings = {"date": datetime.now().isoformat(timespec="seconds"),
                    "grader": proto["version"] if args.prompt_file else frozen_name, "batch": args.batch,
                    "model": v1.MODEL,
                    "effort": v1.EFFORT, "claude_code_version": version, "prompt_version": proto["version"],
                    "prompt_sha256": sha, "prompt_file": prompt_file,
                    "message_format": True, "runs": v1.RUNS, "essays": essay_ids,
                    "model_answers": sorted(graded.essay_id[~cand]),
                    "data": "student_essays/essays + questions (Task 1 chart: <question id>_chart_facts.txt)",
                    "word_count": "v1's method: words and numbers matched by [A-Za-z0-9'’-]+",
                    "task_band_rule": "mean of 4 criteria, rounded to nearest half band (.25 up, .75 up)",
                    "isolation": "claude -p in an empty temp folder, --safe-mode, --tools \"\", --strict-mcp-config, "
                                 "--no-session-persistence, Claude/Anthropic env vars and DATA_DIR removed"}
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"settings": settings}) + "\n")

    lock, stop = threading.Lock(), threading.Event()

    def grade(job):
        run, r = job
        if stop.is_set():
            return
        try:  # message format: no system prompt file is used, the instructions open the message
            s = v1.run_session(claude, None, r, templates[r.task_type], proto["output_schema"], prompts[r.task_type])
        except RuntimeError as e:
            stop.set()
            print(f"  STOPPED at {r.essay_id} run {run}: {e}")
            return
        s = {"essay_id": r.essay_id, "run": run, **s, "finished": datetime.now().isoformat(timespec="seconds")}
        with lock:
            sessions[(r.essay_id, run)] = s
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
            shown = (" ".join(f"{c}={s['bands'][c]}" for c in CRITERIA) + f" -> {task_band(s['bands'])}"
                     if s["bands"] else f"FAILED: {s['problem']}") + (f"  (warning: {s['warning']})" if s["warning"] else "")
            print(f"  [{len(sessions)}/{len(graded) * v1.RUNS}] run {run} {r.essay_id:<20} {shown}  ({s['seconds']} s)",
                  flush=True)

    for run in range(1, v1.RUNS + 1):  # all of run 1 first, then run 2
        todo = [(run, r) for r in graded.itertuples() if (r.essay_id, run) not in sessions]
        print(f"\nRun {run}: {len(todo)} sessions", flush=True)
        with ThreadPoolExecutor(WORKERS) as pool:
            list(pool.map(grade, todo))
        if stop.is_set():
            sys.exit(f"\nStopped. Finished sessions are saved. Carry on later with: "
                     f"python src/writing/batch1_grade.py --resume {stamp}"
                     + (f" --prompt-file {args.prompt_file}" if args.prompt_file else "")
                     + (f" --batch {args.batch}" if args.batch != 1 else "")
                     + (f" --frozen {frozen_name}" if frozen_name != FROZEN else "")
                     + (" --model-answers" if args.model_answers else "")
                     + (f" --claude-code {args.claude_code}" if args.claude_code else ""))

    done = list(sessions.values())
    out = out_dir / f"batch{args.batch}_{stamp}.xlsx"
    write_spreadsheet(out, graded, sessions, settings)
    print(f"\nAll {len(done)} sessions done: {sum(s['status'] == 'ok' for s in done)} ok, "
          f"{sum(s['status'] == 'failed' for s in done)} failed, {sum(bool(s['warning']) for s in done)} warnings "
          f"({sum(bool(s.get('recovered')) for s in done)} recovered).")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
