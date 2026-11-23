"""
Checks that a frozen grader (DATA_DIR/frozen/<name>/) is unchanged: every file listed in its manifest.json must still
have the same SHA-256, with no files missing or added, and the 12-character prompt hashes in the manifest must match
the system prompts in its prototype_grader_prompt.json.

--prompt-file checks another copy of the prompt file (e.g. the one built into the app) against the frozen one:
same file hash, or at least the same system prompt text for each task type.

With no --name, every frozen grader in DATA_DIR/frozen is checked (writing_grader_v1, writing_grader_v2, ...).

Run from the project folder, with (.venv) active:
    python src/shared/check_frozen_grader.py                                   # checks every frozen grader
    python src/shared/check_frozen_grader.py --name writing_grader_v2          # checks one
    python src/shared/check_frozen_grader.py --name writing_grader_v2 --prompt-file <path/to/app/prototype_grader_prompt.json>
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prompt_hashes(prompt_file):
    """The 12-character hash of each task type's system prompt, as claude_cli_grader.py computes it."""
    prompts = json.loads(prompt_file.read_text(encoding="utf-8"))["system_prompts"]
    return {t: hashlib.sha256(s.encode()).hexdigest()[:12] for t, s in prompts.items()}


def check(folder):
    """List of problems; empty if the frozen folder is unchanged."""
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    listed = manifest["files"]
    present = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} - {"manifest.json"}
    problems = [f"missing: {f}" for f in sorted(set(listed) - present)]
    problems += [f"not in the manifest: {f}" for f in sorted(present - set(listed))]
    problems += [f"changed: {f}" for f in sorted(set(listed) & present) if sha256(folder / f) != listed[f]]
    if "prototype_grader_prompt.json" in present:
        expected = {t: h for t, h in manifest["grader"]["prompt_sha256_12"].items() if not t.startswith("_")}
        if prompt_hashes(folder / "prototype_grader_prompt.json") != expected:
            problems.append("system prompt hashes don't match prompt_sha256_12 in the manifest")
    return problems


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", help="one folder in DATA_DIR/frozen, e.g. writing_grader_v2 (default: every frozen grader)")
    ap.add_argument("--prompt-file", type=Path, help="another copy of the prompt file to compare with the frozen one "
                                                     "(needs --name)")
    args = ap.parse_args()
    if args.prompt_file and not args.name:
        ap.error("--prompt-file needs --name, the frozen grader to compare it with")
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    names = [args.name] if args.name else sorted(p.name for p in (data / "frozen").iterdir()
                                                 if (p / "manifest.json").exists())
    problems = []
    for name in names:
        folder = data / "frozen" / name
        if not (folder / "manifest.json").exists():
            sys.exit(f"No manifest.json in {folder}")
        version = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["version"]
        found = check(folder)
        problems += found
        print(f"{version} ({folder}): " + ("unchanged" if not found else "CHANGED"))
        for p in found:
            print(f"  {p}")

    if args.prompt_file:
        frozen = data / "frozen" / args.name / "prototype_grader_prompt.json"
        if sha256(args.prompt_file) == sha256(frozen):
            print(f"{args.prompt_file}: identical to {version}")
        elif prompt_hashes(args.prompt_file) == prompt_hashes(frozen):
            print(f"{args.prompt_file}: same system prompts as {version}, but other parts of the file differ "
                  f"(check the model, effort and message templates)")
            problems.append("prompt file differs")
        else:
            print(f"{args.prompt_file}: DIFFERENT system prompts from {version}")
            problems.append("prompt file differs")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
