"""
Blind grading with Claude through Claude Code on the subscription: one fresh, non-interactive session (claude -p)
per essay per run, started in an empty temporary folder outside the project.

Each session sees only:
  - system prompt: the rubric for its task type (baseline_scorer.system_prompt, with a feedback line) followed by
    the example essays for that task type (the --examples setting), each with its band and the marker's explanation;
  - user message: the task type, question, VISUAL description (Task 1) and essay text of the one essay.
No tools, no MCP servers, no CLAUDE.md, memory, skills, hooks or plugins (--safe-mode), no session saved, and the
Claude/Anthropic environment variables of the calling session removed. The essay ID is not sent.

Example sets (--examples, required):
    school     the school's own marked essays in DATA_DIR/examples_school/ (check them with school_examples.py)
    cambridge  the 6 Cambridge essays chosen on 29 Oct 2026 (kept for comparison; they are then not graded)
    none       rubric only
    prototype  the prototype's own prompt, exactly as saved in DATA_DIR/clean/prototype_grader_prompt.json by
               build_prototype_prompt.py (system prompts, message template, output format with feedback per criterion)

--message-format (with --examples prototype) sends the prompt the way the shared prototype page does: the page can't
set a system prompt, so the instructions open the user message, followed by the essay message and REPLY_LINE. There
is no enforced output format: the JSON is taken from the first "{" to the last "}" of the answer, as the page does.
If that JSON can't be read but the four bands at its start are complete, the bands are kept, the feedback is
recorded as missing, and the session is marked "recovered" (counted separately by compare_claude_runs.py).
The session gets a one-line neutral system prompt (MESSAGE_SYSTEM_PROMPT), since claude -p always has one.
--prompt-file names a variant of the prototype file in DATA_DIR/clean (the original is never changed). The run uses
the model named in the prompt file (Opus 5.5, or Sonnet 5.5 for variant E-sonnet).

Grades train + tune candidate essays (minus any Cambridge examples) and the train + tune examiner model answers,
twice each. --without-former-examples also leaves out the 6 Cambridge examples with the other sets, so a run grades
the same 29 essays as the 29 Oct 2026 run. A prompt file that lists "example_essay_ids" (variant J-contrast) has
those essays left out too. --with-school also grades the train + tune school essays in
DATA_DIR/raw/schoolsamples_academic (question_id SCHOOL-<file name>; never the prompt's examples).
The test set is dropped as soon as the spreadsheet is read. The examiner bands of graded essays are never used here:
compare_claude_grading.py reads them only after grading is finished.
--test-set is for the one final run of the chosen grader: it grades the test-set essays and model answers only
(train and tune dropped instead), scored with test_set_check.py.

Writes to DATA_DIR/clean/ (never into the repository):
    claude_grading_<stamp>_sessions.jsonl  one line per session, written as each finishes (used to resume)
    claude_grading_<stamp>.xlsx            one row per essay, when every session is done
    claude_grading_prompts/                the exact system prompts sent, for checking (not for --examples cambridge,
                                           so no Cambridge text is saved)

Run from the project folder, with (.venv) active:
    python src/writing/claude_cli_grader.py --examples school --dry-run         # builds the prompts, prints the plan
    python src/writing/claude_cli_grader.py --probe                             # one isolation check session (no essay)
    python src/writing/claude_cli_grader.py --examples school                   # the full grading run
    python src/writing/claude_cli_grader.py --examples school --resume <stamp>  # carry on after a stop (usage limit)
    python src/writing/claude_cli_grader.py --examples prototype --without-former-examples --workers 2
    python src/writing/claude_cli_grader.py --examples prototype --message-format --workers 2  # as the page sends it
    python src/writing/claude_cli_grader.py --examples prototype --message-format --with-school --workers 2
    python src/writing/claude_cli_grader.py --examples prototype --message-format --with-school --test-set --workers 2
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
from school_examples import graded_samples, usable_examples

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.scorecard import CRITERIA, task_band  # noqa: E402
from shared.split import split_of  # noqa: E402

MODEL = "claude-opus-5-5"  # fixed model version, saved with the results
# A prototype prompt file may name another of these (variant E-sonnet); the run then uses the file's model
PROTOTYPE_MODELS = ("claude-opus-5-5", "claude-sonnet-5-5")
EFFORT = "high"
PROMPT_VERSION = "cli-v3"  # change when the prompt wording changes; the example set is saved with it
RUNS = 2
TIMEOUT_S = 600

EXAMPLE_SETS = ("school", "cambridge", "none", "prototype")
PROTOTYPE_FILE = "prototype_grader_prompt.json"
FEEDBACK_PARTS = ("shows", "holds_back", "next_band")
# --message-format: as the shared prototype page (v10) sends it
REPLY_LINE = "\n\nReply with only the JSON object described under WHAT TO RETURN, with no other text."
MESSAGE_SYSTEM_PROMPT = "You are Claude, an AI assistant made by Anthropic."
RECOVERED = "feedback missing: the JSON could not be read, the bands were recovered from its start"
TASK_TYPES = ("T1_ACADEMIC", "T2")
# --examples cambridge only (for comparison). Chosen by Jamie, 29 Oct 2026: train set, bands 5.0-7.0
CAMBRIDGE_EXAMPLES = {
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


def examples_block(task_type, examples, marker):
    """examples: rows with the user_prompt fields plus overall_band and explanation.
    marker: "examiner" (Cambridge) or "teacher" (school)."""
    who = "IELTS examiners" if marker == "examiner" else "experienced IELTS teachers"
    parts = [
        f"EXAMPLE RESPONSES MARKED BY {who.upper()}",
        f"Below are {len(examples)} responses to other {TASK_NAMES[task_type]} questions. Each shows the band "
        f"{'an IELTS examiner' if marker == 'examiner' else 'a teacher'} gave it and the {marker}'s explanation of "
        "that band. Use them only to calibrate how you apply the descriptors: they are not the response you are "
        "rating. The marker gave one overall band for the task, not separate criterion bands.",
    ]
    for i, r in enumerate(examples, start=1):
        parts.append(f"<example number=\"{i}\">\n{user_prompt(r)}\n\n"
                     f"<{marker}_overall_band>{r.overall_band:.1f}</{marker}_overall_band>\n\n"
                     f"<{marker}_explanation_of_band>\n{r.explanation}\n</{marker}_explanation_of_band>\n"
                     f"</example>")
    return "\n\n".join(parts)


def grading_prompt(task_type, descriptors, examples, marker):
    rubric = system_prompt(task_type, descriptors, feedback=True)
    return rubric + "\n\n" + examples_block(task_type, examples, marker) if examples else rubric


def user_message(row, template=None):
    """The essay message; with a template (the prototype file), filled in exactly as the prototype would."""
    if template:
        return template.format(question=row.question_text, visual=row.task1_visual_notes,
                               word_count=row.word_count, essay=row.essay_text)
    return f"<task_type>{TASK_NAMES[row.task_type]}</task_type>\n\n{user_prompt(row)}\n\nRate this response."


def command(claude, prompt_file, schema=SCHEMA, message_format=False):
    """The exact command for one session. The essay goes in on stdin. With message_format the instructions are in
    the message, so the system prompt is the neutral line and no output format is enforced."""
    system = ["--system-prompt", MESSAGE_SYSTEM_PROMPT] if message_format else ["--system-prompt-file", str(prompt_file)]
    return [claude, "-p", "--model", MODEL, "--effort", EFFORT, *system,
            "--tools", "", "--strict-mcp-config", "--safe-mode", "--disable-slash-commands",
            "--no-session-persistence", "--output-format", "json"] + (
            [] if message_format else ["--json-schema", json.dumps(schema)])


def parse_text_answer(text):
    """The JSON object in a plain-text answer, taken as the prototype page does (first "{" to last "}")."""
    text = str(text or "")
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < a:
        return None
    try:
        return json.loads(text[a:b + 1])
    except json.JSONDecodeError:
        return None


def recover_bands(text):
    """The four bands from the start of an answer whose JSON can't be read (before "feedback"), if all are there."""
    head = str(text or "").split('"feedback"')[0]
    found = {c: re.search(rf'"{c}"\s*:\s*(\d+)\s*[,}}]', head) for c in CRITERIA}
    if not all(found.values()):
        return None
    bands = {c: int(m.group(1)) for c, m in found.items()}
    return bands if all(0 <= b <= 9 for b in bands.values()) else None


def sentence_count(text):
    text = re.sub(r"\b(e\.g|i\.e|etc)\.", "x", text.strip())
    return len([s for s in re.split(r"(?<=[.!?])\s+", text) if s])


def check_answer(out):
    """(bands dict, feedback, problem, warning). Only a problem with the bands fails the answer (problem != "");
    feedback that is missing or not 2-3 sentences is kept with a warning, so the bands are not lost."""
    answer = out.get("structured_output")
    if answer is None and "structured_output" not in out:  # --message-format: no enforced format
        answer = parse_text_answer(out.get("result"))
        if answer is None:
            bands = recover_bands(out.get("result"))
            if bands:
                return bands, None, "", RECOVERED
    if not isinstance(answer, dict):
        return None, None, "no structured answer", ""
    bands = {c: answer.get(c) for c in CRITERIA}
    if not all(type(b) is int and 0 <= b <= 9 for b in bands.values()):
        return None, None, f"bands missing or not whole numbers 0-9: {bands}", ""
    feedback = answer.get("feedback")
    if isinstance(feedback, dict):  # prototype format: shows / holds_back / next_band per criterion
        missing = [f"{c}.{k}" for c in CRITERIA for k in FEEDBACK_PARTS
                   if not (isinstance(feedback.get(c), dict) and str(feedback[c].get(k) or "").strip())]
        return (bands, json.dumps(feedback, ensure_ascii=False), "",
                f"feedback parts missing: {', '.join(missing)}" if missing else "")
    if not isinstance(feedback, str) or not feedback.strip():
        return bands, None, "", "no feedback"
    n = sentence_count(feedback)
    return bands, feedback, "", "" if 2 <= n <= 3 else f"feedback has {n} sentences, not 2-3"


def run_session(claude, prompt_file, row, template=None, schema=SCHEMA, opening=None):
    """Returns a dict for the sessions log, or raises RuntimeError if the session itself broke (not a format
    failure), so the run stops and can be resumed. opening: the instructions, sent at the start of the message
    (--message-format) instead of as the system prompt."""
    workdir = tempfile.mkdtemp(prefix="ielts-grade-")  # empty folder, outside the project
    started = time.time()
    try:
        if row.word_count <= 20:  # rubric rule: 20 words or fewer = Band 1, no session needed
            return {"status": "ok", "bands": {c: 1 for c in CRITERIA}, "problem": "", "warning": "",
                    "feedback": "Your answer is 20 words or fewer, so it is rated Band 1. Write a full answer to the task.",
                    "model_reported": None, "cost_usd": 0, "usage": {}, "seconds": 0}
        message = user_message(row, template)
        if opening is not None:
            message = opening + "\n\n" + message + REPLY_LINE
        proc = subprocess.run(command(claude, prompt_file, schema, opening is not None), input=message, cwd=workdir,
                              env=clean_env(),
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
            "warning": warning, "recovered": warning == RECOVERED, "raw_answer": out.get("result"),  # the full answer text (message format), e.g. to see why one failed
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


def load_examples(data, df, example_set, prompt_file=PROTOTYPE_FILE):
    """({task type: [example rows]}, marker, description saved with the results)."""
    if example_set == "none":
        return {t: [] for t in TASK_TYPES}, None, "none"
    if example_set == "prototype":  # the examples are already inside the prototype file's prompts
        return {t: [] for t in TASK_TYPES}, None, load_prototype(data, prompt_file)["examples"]
    if example_set == "cambridge":
        ids = [e for t in TASK_TYPES for e in CAMBRIDGE_EXAMPLES[t]]
        rows = df.set_index("essay_id").loc[ids].reset_index()
        assert (rows.split == "train").all() and (rows.script_type == "CANDIDATE").all()
        rows = rows.assign(explanation=rows.examiner_comment)
        by_id = {r.essay_id: r for r in rows.itertuples()}
        return {t: [by_id[e] for e in CAMBRIDGE_EXAMPLES[t]] for t in TASK_TYPES}, "examiner", CAMBRIDGE_EXAMPLES
    school = usable_examples(data)  # exits if any file is incomplete
    out = {}
    for t in TASK_TYPES:
        rows = pd.DataFrame([{"task_type": t, "question_text": v["QUESTION"], "task1_visual_notes": v["VISUAL"],
                              "word_count": v["word_count"], "essay_text": v["ESSAY"],
                              "overall_band": v["OVERALL_BAND"], "explanation": v["TEACHER_EXPLANATION"]}
                             for v in school[t]])
        out[t] = list(rows.itertuples())
    return out, "teacher", {t: [f"band {r.overall_band:.1f}" for r in out[t]] for t in TASK_TYPES}


def load_prototype(data, name=PROTOTYPE_FILE):
    p = json.loads((data / "clean" / name).read_text(encoding="utf-8"))
    if p["model"] not in PROTOTYPE_MODELS or p["effort"] != EFFORT:
        sys.exit(f"{name} is for {p['model']} at effort {p['effort']}, but this grader runs "
                 f"{' or '.join(PROTOTYPE_MODELS)} at {EFFORT}.")
    return p


def load_essays(data, example_set, without_former_examples=False, prompt_file=PROTOTYPE_FILE, with_school=False,
                sets=("train", "tune")):
    """(graded essays: input columns only, examples per task type, marker, examples description).
    Only the given sets are kept, first: the test set only for the final test-set run."""
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx")
    df["split"] = df.question_id.map(split_of)
    df = df[df.split.isin(sets)].copy()
    df["task1_visual_notes"] = df.task1_visual_notes.fillna("")
    examples, marker, described = load_examples(data, df, example_set, prompt_file)
    df["source"] = "CAMBRIDGE"
    if with_school:
        df = pd.concat([df, graded_samples(data, sets)], ignore_index=True)
    leave_out = example_set == "cambridge" or without_former_examples
    example_ids = [e for t in TASK_TYPES for e in CAMBRIDGE_EXAMPLES[t]] if leave_out else []
    if example_set == "prototype":  # a variant with Cambridge essays as examples (J-contrast) lists them
        example_ids += load_prototype(data, prompt_file).get("example_essay_ids", [])
    graded = df[~df.essay_id.isin(example_ids) & df.task_type.isin(TASK_TYPES)
                & ((df.script_type == "MODEL_ANSWER") | ((df.script_type == "CANDIDATE") & df.overall_band.notna()))]
    graded = graded.sort_values(["script_type", "essay_id"])[["essay_id", "split", "script_type", "source"]
                                                             + INPUT_FIELDS]
    return graded.reset_index(drop=True), examples, marker, described


def write_spreadsheet(path, graded, sessions, settings):
    rows = []
    for r in graded.itertuples():
        row = {"essay_id": r.essay_id, "set": r.split, "script_type": r.script_type, "source": r.source,
               "task_type": r.task_type}
        for run in range(1, RUNS + 1):
            s = sessions[(r.essay_id, run)]
            for c in CRITERIA:
                row[f"run{run}_{c}"] = s["bands"][c] if s["bands"] else None
            row[f"run{run}_overall"] = task_band(s["bands"]) if s["bands"] else None
            row[f"run{run}_status"] = s["status"] + (f": {s['problem']}" if s["problem"] else "")
            row[f"run{run}_warning"] = s["warning"]
        for run in range(1, RUNS + 1):
            row[f"run{run}_feedback"] = sessions[(r.essay_id, run)]["feedback"]
        row.update(model=MODEL, effort=EFFORT, date=settings["date"][:10], prompt_version=settings["prompt_version"],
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
    ap.add_argument("--examples", choices=EXAMPLE_SETS,
                    help="example essays in the prompt: school (DATA_DIR/examples_school), cambridge (for comparison), "
                         "none (rubric only) or prototype (the prototype's saved prompt file)")
    ap.add_argument("--without-former-examples", action="store_true",
                    help="leave out the 6 Cambridge examples of 29 Oct, to grade the same 29 essays as that run")
    ap.add_argument("--with-school", action="store_true",
                    help="also grade the train + tune school essays in DATA_DIR/raw/schoolsamples_academic")
    ap.add_argument("--message-format", action="store_true",
                    help="with --examples prototype: send the instructions at the start of the message, as the "
                         "shared prototype page does (no system prompt, no enforced output format)")
    ap.add_argument("--prompt-file", default=PROTOTYPE_FILE,
                    help=f"with --examples prototype: the prompt file in DATA_DIR/clean (default {PROTOTYPE_FILE})")
    ap.add_argument("--test-set", action="store_true",
                    help="the one final run: grade the test set only, with --examples prototype and the saved prompt")
    args = ap.parse_args()
    if args.test_set and (args.examples != "prototype" or args.without_former_examples):
        ap.error("--test-set goes with --examples prototype, without --without-former-examples")
    sets = ("test",) if args.test_set else ("train", "tune")
    if (args.message_format or args.prompt_file != PROTOTYPE_FILE) and args.examples != "prototype":
        ap.error("--message-format and --prompt-file go with --examples prototype")
    if not args.probe and not args.examples:
        ap.error("choose the example set: --examples school, --examples cambridge or --examples none")

    claude = find_claude()
    version = subprocess.run([claude, "--version"], capture_output=True, text=True).stdout.strip()
    if args.probe:
        return probe(claude)

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    graded, examples, marker, described = load_essays(data, args.examples, args.without_former_examples,
                                                      args.prompt_file, args.with_school, sets)
    templates, schema = {t: None for t in TASK_TYPES}, SCHEMA
    if args.examples == "prototype":  # use the saved file exactly, nothing rebuilt here
        proto = load_prototype(data, args.prompt_file)
        global MODEL
        MODEL = proto["model"]  # the file's model, used by every session and saved with the results
        version_name, prompts = proto["version"], proto["system_prompts"]
        templates, schema = proto["user_message_templates"], proto["output_schema"]
    else:
        version_name = f"{PROMPT_VERSION}-{args.examples}"
        descriptors = load_descriptors(data / "reference" / "ielts_writing_band_descriptors.pdf")
        prompts = {t: grading_prompt(t, descriptors, examples[t], marker) for t in TASK_TYPES}
    prompt_dir = data / "clean" / "claude_grading_prompts"
    if args.examples not in ("cambridge", "prototype"):  # never save Cambridge text again; prototype has its file
        prompt_dir.mkdir(exist_ok=True)
        for t, text in prompts.items():
            (prompt_dir / f"{version_name}_{t}.txt").write_text(text, encoding="utf-8")
    sha = {t: hashlib.sha256(s.encode()).hexdigest()[:12] for t, s in prompts.items()}

    counts = graded.groupby(["script_type", "source", "split", "task_type"]).size()
    print(f"Claude Code {version}: {claude}")
    print(f"Essays to grade:\n{counts.to_string()}")
    print(f"Sessions: {len(graded)} essays x {RUNS} runs = {len(graded) * RUNS}, {args.workers} at a time")
    print(f"Examples ({args.examples}): {described}")
    for t, text in prompts.items():
        saved = (f"from {data / 'clean' / args.prompt_file}" if args.examples == "prototype" else
                 f"saved to {prompt_dir / f'{version_name}_{t}.txt'}" if args.examples != "cambridge" else "not saved")
        print(f"System prompt {t}: {len(text)} characters (about {len(text) // 4} tokens), sha {sha[t]}, {saved}")
    avg_msg = graded.apply(lambda r: len(user_message(r, templates[r.task_type])), axis=1).mean()
    print(f"Average essay message: {avg_msg:.0f} characters (about {avg_msg / 4:.0f} tokens)")
    example_cmd = command("claude", f"<temp folder>\\{version_name}_T2.txt", schema, args.message_format)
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
                if (settings["prompt_sha256"] != sha or settings["model"] != MODEL
                        or settings.get("examples_set") != args.examples
                        or settings.get("message_format", False) != args.message_format
                        or settings.get("with_school", False) != args.with_school
                        or settings.get("graded_sets", ["train", "tune"]) != list(sets)):
                    sys.exit("The prompts or model changed since this run started: start a new run instead.")
            else:
                sessions[(s["essay_id"], s["run"])] = s
        print(f"Resuming {stamp}: {len(sessions)} sessions already done")
    else:
        settings = {"date": datetime.now().isoformat(timespec="seconds"), "model": MODEL, "effort": EFFORT,
                    "claude_code_version": version, "prompt_version": version_name, "prompt_sha256": sha,
                    "examples_set": args.examples, "examples": described, "runs": RUNS,
                    "without_former_examples": args.without_former_examples,
                    "prompt_file": args.prompt_file if args.examples == "prototype" else None,
                    "message_format": args.message_format,
                    "with_school": args.with_school,
                    "graded_sets": list(sets),
                    "data_file": "clean/essays_cambridge.xlsx"
                                 + (" + raw/schoolsamples_academic" if args.with_school else ""),
                    "task_band_rule": "mean of 4 criteria, rounded to nearest half band (.25 up, .75 up); TO CONFIRM",
                    "isolation": "claude -p in an empty temp folder, --safe-mode, --tools \"\", --strict-mcp-config, "
                                 "--system-prompt-file, --no-session-persistence, Claude/Anthropic env vars removed"}
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"settings": settings}) + "\n")

    tmp_prompts = Path(tempfile.mkdtemp(prefix="ielts-prompt-"))  # outside the project and DATA_DIR
    prompt_files = {}
    for t, text in prompts.items():
        prompt_files[t] = tmp_prompts / f"{version_name}_{t}.txt"
        prompt_files[t].write_text(text, encoding="utf-8")

    lock, stop = threading.Lock(), threading.Event()

    def grade(job):
        run, r = job
        if stop.is_set():
            return
        try:
            s = run_session(claude, prompt_files[r.task_type], r, templates[r.task_type], schema,
                            prompts[r.task_type] if args.message_format else None)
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
                         f"python src/writing/claude_cli_grader.py --examples {args.examples}"
                         + (" --without-former-examples" if args.without_former_examples else "")
                         + (" --message-format" if args.message_format else "")
                         + (" --with-school" if args.with_school else "")
                         + (" --test-set" if args.test_set else "")
                         + (f" --prompt-file {args.prompt_file}" if args.prompt_file != PROTOTYPE_FILE else "")
                         + f" --workers {args.workers} --resume {stamp}")
    finally:
        shutil.rmtree(tmp_prompts, ignore_errors=True)

    done = list(sessions.values())
    out = data / "clean" / f"claude_grading_{stamp}.xlsx"
    write_spreadsheet(out, graded, sessions, settings)
    print(f"\nAll {len(done)} sessions done: {sum(s['status'] == 'ok' for s in done)} ok, "
          f"{sum(s['status'] == 'failed' for s in done)} failed (bands missing or wrong, recorded as failed), "
          f"{sum(bool(s['warning']) for s in done)} feedback warnings, of which "
          f"{sum(bool(s.get('recovered')) for s in done)} recovered (bands kept, JSON unreadable, feedback missing).")
    print(f"API-equivalent cost reported by Claude Code: ${sum(s['cost_usd'] or 0 for s in done):.2f} "
          f"(on the subscription this is usage, not a charge)")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
