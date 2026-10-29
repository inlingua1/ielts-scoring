"""
Blind grading with Claude through Claude Code on the subscription: one fresh, non-interactive session (claude -p)
per essay per run, started in an empty temporary folder outside the project.

Each session sees only:
  - system prompt: the rubric for its task type (baseline_scorer.system_prompt, with a feedback line) followed by
    the example essays for that task type, each with its examiner band and the examiner's explanation of the band;
  - user message: the task type, question, VISUAL description (Task 1) and essay text of the one essay.
No tools, no MCP servers, no CLAUDE.md, memory, skills, hooks or plugins (--safe-mode), no session saved, and the
Claude/Anthropic environment variables of the calling session removed. The essay ID is not sent.

Grades train + tune candidate essays (minus the examples) and the train + tune examiner model answers, twice each.
The test set is dropped as soon as the spreadsheet is read. The examiner bands of graded essays are never used here:
compare_claude_grading.py reads them only after grading is finished.

Writes to DATA_DIR/clean/ (never into the repository):
    claude_grading_<stamp>_sessions.jsonl  one line per session, written as each finishes (used to resume)
    claude_grading_<stamp>.xlsx            one row per essay, when every session is done
    claude_grading_prompts/                the exact system prompts sent, for checking

Run from the project folder, with (.venv) active:
    python src/writing/claude_cli_grader.py --dry-run         # builds the prompts, prints the plan: no sessions
    python src/writing/claude_cli_grader.py --probe           # one isolation check session (no essay)
    python src/writing/claude_cli_grader.py                   # the full grading run
    python src/writing/claude_cli_grader.py --resume <stamp>  # carry on after a stop (e.g. usage limit)
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT, TASK_NAMES, system_prompt, user_prompt
from descriptors import load_descriptors

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.scorecard import CRITERIA, task_band  # noqa: E402
from shared.split import split_of  # noqa: E402

MODEL = "claude-opus-5-5"  # fixed model version, saved with the results
EFFORT = "high"
PROMPT_VERSION = "cli-v1"  # change when the prompt wording or the examples change
RUNS = 2
TIMEOUT_S = 600

# Chosen by Jamie, 29 Oct 2026: train set only, bands 5.0-7.0, low / mid / high per task type
EXAMPLES = {
    "T1_ACADEMIC": ["C2024A-Test4-Task1", "C2022A-Test1-Task1", "C2024A-Test3-Task1"],
    "T2": ["C2015A-Test4-Task2", "C2020A-Test2-Task2", "C2025A-Test2-Task2"],
}
# The only columns a graded essay's session is built from (no ID, band or comment)
INPUT_FIELDS = ["task_type", "question_text", "task1_visual_notes", "word_count", "essay_text"]

SCHEMA = {
    "type": "object",
    "properties": {**{c: {"type": "integer", "minimum": 0, "maximum": 9} for c in CRITERIA},
                   "feedback": {"type": "string"}},
    "required": CRITERIA + ["feedback"],
    "additionalProperties": False,
}


def find_claude():
    """The claude command, or the copy that comes with the VS Code extension (newest version)."""
    found = shutil.which("claude")
    if found:
        return found
    bundled = sorted(Path.home().glob(".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude.exe"))
    return str(bundled[-1]) if bundled else sys.exit("Claude Code (claude) not found.")


def clean_env():
    """This computer's environment without the calling Claude session's variables, the API key or DATA_DIR,
    so a grading session can't reach back into this session and uses the subscription login."""
    return {k: v for k, v in os.environ.items()
            if not k.upper().startswith(("CLAUDE", "ANTHROPIC", "MCP_")) and k.upper() != "DATA_DIR"}


def examples_block(examples):
    parts = [
        "EXAMPLE RESPONSES MARKED BY IELTS EXAMINERS",
        f"Below are {len(examples)} responses to other {TASK_NAMES[examples.iloc[0].task_type]} questions. Each shows "
        "the band an IELTS examiner gave it and the examiner's explanation of that band. Use them only to calibrate "
        "how you apply the descriptors: they are not the response you are rating. The examiner gave one overall "
        "band for the task, not a band per criterion.",
    ]
    for i, r in enumerate(examples.itertuples(), start=1):
        parts.append(f"<example number=\"{i}\">\n{user_prompt(r)}\n\n"
                     f"<examiner_overall_band>{r.overall_band:.1f}</examiner_overall_band>\n\n"
                     f"<examiner_explanation_of_band>\n{r.examiner_comment}\n</examiner_explanation_of_band>\n"
                     f"</example>")
    return "\n\n".join(parts)


def grading_prompt(task_type, descriptors, examples):
    return system_prompt(task_type, descriptors, feedback=True) + "\n\n" + examples_block(examples)


def user_message(row):
    return f"<task_type>{TASK_NAMES[row.task_type]}</task_type>\n\n{user_prompt(row)}\n\nRate this response."


def command(claude, prompt_file):
    """The exact command for one session. The essay goes in on stdin."""
    return [claude, "-p", "--model", MODEL, "--effort", EFFORT,
            "--system-prompt-file", str(prompt_file),
            "--tools", "", "--strict-mcp-config", "--safe-mode", "--disable-slash-commands",
            "--no-session-persistence", "--output-format", "json", "--json-schema", json.dumps(SCHEMA)]


def sentence_count(text):
    text = re.sub(r"\b(e\.g|i\.e|etc)\.", "x", text.strip())
    return len([s for s in re.split(r"(?<=[.!?])\s+", text) if s])


def check_answer(out):
    """(bands dict, feedback, problem, warning). Only a problem with the bands fails the answer (problem != "");
    feedback that is missing or not 2-3 sentences is kept with a warning, so the bands are not lost."""
    answer = out.get("structured_output")
    if not isinstance(answer, dict):
        return None, None, "no structured answer", ""
    bands = {c: answer.get(c) for c in CRITERIA}
    if not all(type(b) is int and 0 <= b <= 9 for b in bands.values()):
        return None, None, f"bands missing or not whole numbers 0-9: {bands}", ""
    feedback = answer.get("feedback")
    if not isinstance(feedback, str) or not feedback.strip():
        return bands, None, "", "no feedback"
    n = sentence_count(feedback)
    return bands, feedback, "", "" if 2 <= n <= 3 else f"feedback has {n} sentences, not 2-3"


def run_session(claude, prompt_file, row):
    """Returns a dict for the sessions log, or raises RuntimeError if the session itself broke (not a format
    failure), so the run stops and can be resumed."""
    workdir = tempfile.mkdtemp(prefix="ielts-grade-")  # empty folder, outside the project
    started = time.time()
    try:
        if row.word_count <= 20:  # rubric rule: 20 words or fewer = Band 1, no session needed
            return {"status": "ok", "bands": {c: 1 for c in CRITERIA}, "problem": "", "warning": "",
                    "feedback": "Your answer is 20 words or fewer, so it is rated Band 1. Write a full answer to the task.",
                    "model_reported": None, "cost_usd": 0, "usage": {}, "seconds": 0}
        proc = subprocess.run(command(claude, prompt_file), input=user_message(row), cwd=workdir, env=clean_env(),
                              capture_output=True, text=True, encoding="utf-8", timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"session timed out after {TIMEOUT_S} s")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"exit code {proc.returncode}: {(proc.stderr or proc.stdout).strip()[:300]}")
    subtype = out.get("subtype", "")
    if subtype.startswith("error_max_structured_output"):  # the model kept answering in the wrong format
        bands, feedback, problem, warning = None, None, subtype, ""
    elif subtype != "success" or out.get("is_error"):
        raise RuntimeError(f"{subtype}: {str(out.get('result', ''))[:300]}")
    else:
        bands, feedback, problem, warning = check_answer(out)
    reported = sorted(out.get("modelUsage", {}))
    if bands and MODEL not in reported:
        bands, feedback, problem, warning = None, None, f"answered by {reported}, not {MODEL}", ""
    return {"status": "ok" if bands else "failed", "bands": bands, "feedback": feedback, "problem": problem,
            "warning": warning,
            "model_reported": reported, "cost_usd": out.get("total_cost_usd"), "usage": out.get("usage", {}),
            "seconds": round(time.time() - started, 1)}


def probe(claude):
    """One session with no essay, to show what a grading session can see: tools, MCP servers, context."""
    workdir, prompt_dir = tempfile.mkdtemp(prefix="ielts-grade-"), tempfile.mkdtemp(prefix="ielts-prompt-")
    prompt_file = Path(prompt_dir) / "probe.txt"
    prompt_file.write_text("You are taking part in a configuration test. Answer factually.", encoding="utf-8")
    cmd = command(claude, prompt_file)
    cmd[cmd.index("--output-format") + 1:cmd.index("--output-format") + 2] = ["stream-json", "--verbose"]
    del cmd[cmd.index("--json-schema"):cmd.index("--json-schema") + 2]
    question = ("List the names of every tool you can call (or say none). Then reproduce, word for word, any text "
                "you received other than this message and the one-line system prompt: for example project "
                "instructions, CLAUDE.md, memory, file contents, reminders or environment details such as a working "
                "directory. If there is none, write NONE.")
    try:
        proc = subprocess.run(cmd, input=question, cwd=workdir, env=clean_env(), capture_output=True, text=True,
                              encoding="utf-8", timeout=TIMEOUT_S)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(prompt_dir, ignore_errors=True)
    for line in proc.stdout.splitlines():
        event = json.loads(line)
        if event.get("type") == "system" and event.get("subtype") == "init":
            print({k: event.get(k) for k in ("model", "tools", "mcp_servers", "slash_commands", "agents", "skills",
                                             "plugins", "apiKeySource", "permissionMode")})
        if event.get("type") == "result":
            print("Answer:", event.get("result"))
            print("Models used:", sorted(event.get("modelUsage", {})), " cost (API-equivalent):", event.get("total_cost_usd"))
    if proc.returncode:
        print("stderr:", proc.stderr[:500])


def load_essays(data):
    """(graded essays: input columns only, examples per task type). The test set is dropped first."""
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx")
    df["split"] = df.question_id.map(split_of)
    df = df[df.split.isin(["train", "tune"])].copy()  # never the test set
    df["task1_visual_notes"] = df.task1_visual_notes.fillna("")
    example_ids = [e for ids in EXAMPLES.values() for e in ids]
    examples = df.set_index("essay_id").loc[example_ids].reset_index()
    assert (examples.split == "train").all() and (examples.script_type == "CANDIDATE").all()
    examples = {t: examples[examples.essay_id.isin(ids)].set_index("essay_id").loc[ids].reset_index()
                for t, ids in EXAMPLES.items()}
    graded = df[~df.essay_id.isin(example_ids) & df.task_type.isin(EXAMPLES)
                & ((df.script_type == "MODEL_ANSWER") | ((df.script_type == "CANDIDATE") & df.overall_band.notna()))]
    graded = graded.sort_values(["script_type", "essay_id"])[["essay_id", "split", "script_type"] + INPUT_FIELDS]
    return graded.reset_index(drop=True), examples


def write_spreadsheet(path, graded, sessions, settings):
    rows = []
    for r in graded.itertuples():
        row = {"essay_id": r.essay_id, "set": r.split, "script_type": r.script_type, "task_type": r.task_type}
        for run in range(1, RUNS + 1):
            s = sessions[(r.essay_id, run)]
            for c in CRITERIA:
                row[f"run{run}_{c}"] = s["bands"][c] if s["bands"] else None
            row[f"run{run}_overall"] = task_band(s["bands"]) if s["bands"] else None
            row[f"run{run}_status"] = s["status"] + (f": {s['problem']}" if s["problem"] else "")
            row[f"run{run}_warning"] = s["warning"]
        for run in range(1, RUNS + 1):
            row[f"run{run}_feedback"] = sessions[(r.essay_id, run)]["feedback"]
        row.update(model=MODEL, effort=EFFORT, date=settings["date"][:10], prompt_version=PROMPT_VERSION,
                   prompt_sha256=settings["prompt_sha256"][r.task_type])
        rows.append(row)
    with pd.ExcelWriter(path) as xl:
        pd.DataFrame(rows).to_excel(xl, sheet_name="grades", index=False)
        pd.DataFrame([{"setting": k, "value": json.dumps(v) if isinstance(v, (dict, list)) else v}
                      for k, v in settings.items()]).to_excel(xl, sheet_name="settings", index=False)


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="build the prompts and print the plan: no sessions")
    ap.add_argument("--probe", action="store_true", help="run one isolation check session (no essay) and stop")
    ap.add_argument("--resume", metavar="STAMP", help="carry on an earlier run, e.g. 20261029-1500")
    ap.add_argument("--workers", type=int, default=3, help="sessions at the same time")
    args = ap.parse_args()

    claude = find_claude()
    version = subprocess.run([claude, "--version"], capture_output=True, text=True).stdout.strip()
    if args.probe:
        return probe(claude)

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    graded, examples = load_essays(data)
    descriptors = load_descriptors(data / "reference" / "ielts_writing_band_descriptors.pdf")
    prompts = {t: grading_prompt(t, descriptors, examples[t]) for t in EXAMPLES}
    prompt_dir = data / "clean" / "claude_grading_prompts"
    prompt_dir.mkdir(exist_ok=True)
    for t, text in prompts.items():
        (prompt_dir / f"{PROMPT_VERSION}_{t}.txt").write_text(text, encoding="utf-8")
    sha = {t: hashlib.sha256(s.encode()).hexdigest()[:12] for t, s in prompts.items()}

    counts = graded.groupby(["script_type", "split", "task_type"]).size()
    print(f"Claude Code {version}: {claude}")
    print(f"Essays to grade:\n{counts.to_string()}")
    print(f"Sessions: {len(graded)} essays x {RUNS} runs = {len(graded) * RUNS}, {args.workers} at a time")
    for t, text in prompts.items():
        print(f"System prompt {t}: {len(text)} characters (about {len(text) // 4} tokens), sha {sha[t]}, "
              f"saved to {prompt_dir / f'{PROMPT_VERSION}_{t}.txt'}")
    avg_msg = graded.apply(lambda r: len(user_message(r)), axis=1).mean()
    print(f"Average essay message: {avg_msg:.0f} characters (about {avg_msg / 4:.0f} tokens)")
    example_cmd = command("claude", f"<temp folder>\\{PROMPT_VERSION}_T2.txt")
    print("Command per session (run in a new empty temp folder, essay message on stdin):\n  "
          + subprocess.list2cmdline(example_cmd))
    if args.dry_run:
        print("\nDry run: no sessions started.")
        return

    stamp = args.resume or datetime.now().strftime("%Y%m%d-%H%M")
    log_path = data / "clean" / f"claude_grading_{stamp}_sessions.jsonl"
    sessions = {}
    if args.resume:
        for line in log_path.read_text(encoding="utf-8").splitlines():
            s = json.loads(line)
            if "settings" in s:
                settings = s["settings"]
                if settings["prompt_sha256"] != sha or settings["model"] != MODEL:
                    sys.exit("The prompts or model changed since this run started: start a new run instead.")
            else:
                sessions[(s["essay_id"], s["run"])] = s
        print(f"Resuming {stamp}: {len(sessions)} sessions already done")
    else:
        settings = {"date": datetime.now().isoformat(timespec="seconds"), "model": MODEL, "effort": EFFORT,
                    "claude_code_version": version, "prompt_version": PROMPT_VERSION, "prompt_sha256": sha,
                    "examples": EXAMPLES, "runs": RUNS, "data_file": "clean/essays_cambridge.xlsx",
                    "task_band_rule": "mean of 4 criteria, rounded to nearest half band (.25 up, .75 up); TO CONFIRM",
                    "isolation": "claude -p in an empty temp folder, --safe-mode, --tools \"\", --strict-mcp-config, "
                                 "--system-prompt-file, --no-session-persistence, Claude/Anthropic env vars removed"}
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"settings": settings}) + "\n")

    tmp_prompts = Path(tempfile.mkdtemp(prefix="ielts-prompt-"))  # outside the project and DATA_DIR
    prompt_files = {}
    for t, text in prompts.items():
        prompt_files[t] = tmp_prompts / f"{PROMPT_VERSION}_{t}.txt"
        prompt_files[t].write_text(text, encoding="utf-8")

    lock, stop = threading.Lock(), threading.Event()

    def grade(job):
        run, r = job
        if stop.is_set():
            return
        try:
            s = run_session(claude, prompt_files[r.task_type], r)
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
            print(f"  [{len(sessions)}/{len(graded) * RUNS}] run {run} {r.essay_id:<20} {shown}  ({s['seconds']} s)")

    try:
        for run in range(1, RUNS + 1):  # all of run 1 first, then run 2
            todo = [(run, r) for r in graded.itertuples() if (r.essay_id, run) not in sessions]
            print(f"\nRun {run}: {len(todo)} sessions")
            with ThreadPoolExecutor(args.workers) as pool:
                list(pool.map(grade, todo))
            if stop.is_set():
                sys.exit(f"\nStopped. Finished sessions are saved. Carry on later with: "
                         f"python src/writing/claude_cli_grader.py --resume {stamp}")
    finally:
        shutil.rmtree(tmp_prompts, ignore_errors=True)

    done = list(sessions.values())
    out = data / "clean" / f"claude_grading_{stamp}.xlsx"
    write_spreadsheet(out, graded, sessions, settings)
    print(f"\nAll {len(done)} sessions done: {sum(s['status'] == 'ok' for s in done)} ok, "
          f"{sum(s['status'] == 'failed' for s in done)} failed (bands missing or wrong, recorded as failed), "
          f"{sum(bool(s['warning']) for s in done)} feedback warnings.")
    print(f"API-equivalent cost reported by Claude Code: ${sum(s['cost_usd'] or 0 for s in done):.2f} "
          f"(on the subscription this is usage, not a charge)")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
