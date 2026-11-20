"""
Builds a v2 candidate of the Writing grader as a copy of frozen v1 with only the listed additions. Frozen v1
(DATA_DIR/frozen/writing_grader_v1/) is only read, never written; check_frozen_grader.py must still say "unchanged".

v2-candidate-A (fix 1 of the Batch 1 diagnosis, docs/writing-batch1.md): a minimum-length rule for TA/TR, decided by
the owner and the teacher on 20 Nov 2026 after seeing Batch 1:
  - minimum 150 words for Task 1, 250 for Task 2;
  - at 60% of the minimum or less (Task 1: 90 words or fewer, Task 2: 150 or fewer) TA/TR is no higher than 4,
    marked [LIMIT] like the other limits;
  - below the minimum but above 60%, the shortfall alone is never a reason to lower the band;
  - length affects TA/TR only (the 20-words rule stays as it is).
Each addition goes in at an exact place in v1's text; the build stops if that place isn't found exactly once.

Writes DATA_DIR/clean/prototype_grader_prompt_<name>.json (run with batch1_grade.py --prompt-file) and, for reading,
DATA_DIR/clean/claude_grading_prompts/<name>_<task type>.txt.

Run from the project folder, with (.venv) active:
    python src/writing/make_v2_candidate.py --show     # print the additions only
    python src/writing/make_v2_candidate.py            # build the candidate file
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from baseline_scorer import ROOT

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.check_frozen_grader import check  # noqa: E402

FROZEN = "writing_grader_v1"
NAME = "v2-candidate-A"
MINIMUM = {"T1_ACADEMIC": 150, "T2": 250}
CRITERION = {"T1_ACADEMIC": "Task Achievement", "T2": "Task Response"}
TWENTY_WORDS = "- A response of 20 words or fewer gets Band 1 on all four criteria.\n"


def capped(task):
    return MINIMUM[task] * 6 // 10  # 60% of the minimum: 90 for Task 1, 150 for Task 2


def length_rule(task):
    """Added to HOW TO RATE, straight after the 20-words rule."""
    m, cap, crit = MINIMUM[task], capped(task), CRITERION[task]
    return (f"- Minimum length: this task asks for at least {m} words. Use the word count given with the response.\n"
            f"  - A response of {cap} words or fewer (60% of the minimum or less) can score no higher than Band 4 on "
            f"{crit}: see the [LIMIT] under Band 4.\n"
            f"  - A response of {cap + 1} to {m - 1} words is below the minimum, but the shortfall alone is never a "
            f"reason to lower the band. Judge {crit} as usual, on how fully the response covers and develops the "
            f"task.\n"
            f"  - Length affects {crit} only. It is never a reason to lower Coherence and Cohesion, Lexical Resource "
            f"or Grammatical Range and Accuracy. The 20-word rule above still applies to all four criteria.\n")


def band4_limit(task):
    """Added to the end of Band 4 of the first criterion (TA/TR)."""
    return f"  - [LIMIT] The response is {capped(task)} words or fewer (60% of the {MINIMUM[task]}-word minimum or less).\n"


def insert_once(text, anchor, addition, where="after"):
    if text.count(anchor) != 1:
        sys.exit(f"Expected exactly one {anchor!r} in v1's prompt, found {text.count(anchor)}: stopped.")
    i = text.index(anchor) + (len(anchor) if where == "after" else 0)
    return text[:i] + addition + text[i:]


def build(prompt, task):
    out = insert_once(prompt, TWENTY_WORDS, length_rule(task))
    # TA/TR is the first criterion block: its Band 4 ends where its Band 3 starts (the first "Band 3:" line)
    rules_end = out.index("<example") if "<example" in out else len(out)
    band3 = out.index("\nBand 3:\n")
    if band3 > rules_end or out.index("\nBand 4:\n") > band3:
        sys.exit("TA/TR Band 4 / Band 3 not where expected: stopped.")
    return out[:band3 + 1] + band4_limit(task) + out[band3 + 1:]


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true", help="print the additions only, write nothing")
    args = ap.parse_args()
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    frozen = data / "frozen" / FROZEN
    if check(frozen):
        sys.exit(f"{FROZEN} has changed: stopped.")
    v1 = json.loads((frozen / "prototype_grader_prompt.json").read_text(encoding="utf-8"))
    if args.show:
        for t in MINIMUM:
            print(f"===== {t}: after \"{TWENTY_WORDS.strip()}\" in HOW TO RATE\n{length_rule(t)}")
            print(f"===== {t}: at the end of {CRITERION[t]} Band 4\n{band4_limit(t)}")
        return

    prompts = {t: build(s, t) for t, s in v1["system_prompts"].items()}
    sha = {t: hashlib.sha256(s.encode()).hexdigest()[:12] for t, s in prompts.items()}
    candidate = {**v1, "version": NAME, "variant_of": f"{v1['version']} (frozen {FROZEN})",
                 "built_by": "src/writing/make_v2_candidate.py", "prompt_sha256": sha, "system_prompts": prompts}
    out = data / "clean" / f"prototype_grader_prompt_{NAME}.json"
    if out.exists():
        sys.exit(f"{out} already exists: not overwritten.")
    out.write_text(json.dumps(candidate, ensure_ascii=False, indent=1), encoding="utf-8")
    readable = data / "clean" / "claude_grading_prompts"
    readable.mkdir(exist_ok=True)
    for t, s in prompts.items():
        (readable / f"{NAME}_{t}.txt").write_text(s, encoding="utf-8")
        print(f"{t}: {len(v1['system_prompts'][t])} -> {len(s)} characters, sha {sha[t]}")
    print(f"Saved {out}")
    problems = check(frozen)
    print(f"{FROZEN}: " + ("unchanged" if not problems else "CHANGED: " + "; ".join(problems)))


if __name__ == "__main__":
    main()
