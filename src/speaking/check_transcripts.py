"""
Flags places in the Speaking transcripts where Whisper may have gone wrong. Reads DATA_DIR/transcripts/<id>.json
(written by transcribe.py) and changes nothing in them.

Per recording it lists:
  - gaps of 3 seconds or more between two words inside a candidate turn (Whisper may have skipped speech: in the
    hand check of 17 Nov 2026 it skipped a stretch of spk04_p2 Part 2);
  - words with Whisper confidence below 10% (in the same check, two invented one-word "sentences" had 0%).
A flag is only a place to listen to; a long gap can be a real pause.

The report is printed and saved as DATA_DIR/transcripts/transcript_flags.txt (rewritten each run).

Run from the project folder, with (.venv) active:
    python src/speaking/check_transcripts.py                 # all transcripts
    python src/speaking/check_transcripts.py --only spk04_p2  # one transcript
"""
import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from transcribe import ROOT, add_word, clock

MIN_GAP_S = 3.0
MAX_CONFIDENCE = 0.10
CONTEXT = 4  # words shown on each side of a flag


def text(words):
    parts = []
    for w in words:
        add_word(parts, w) if parts else parts.append(w["word"])
    return " ".join(parts)


def flags(words):
    out = []
    for i, (a, b) in enumerate(zip(words, words[1:])):
        gap = b["start"] - a["end"]
        if a["speaker"] == b["speaker"] == "Candidate" and gap >= MIN_GAP_S:
            out.append((a["end"], f"gap {gap:.1f}s in a candidate turn",
                        f"{text(words[max(0, i - CONTEXT + 1):i + 1])} [...] {text(words[i + 1:i + 1 + CONTEXT])}"))
    for i, w in enumerate(words):
        if w["probability"] < MAX_CONFIDENCE:
            out.append((w["start"], f"confidence {w['probability']:.0%} ({w['speaker']})",
                        f"{text(words[max(0, i - CONTEXT):i])} [{w['word'].strip()}] "
                        f"{text(words[i + 1:i + 1 + CONTEXT])}".strip()))
    return sorted(out)


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", metavar="ID", help="transcripts to check, e.g. spk04_p2 (default: all)")
    args = ap.parse_args()
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    out = data / "transcripts"
    files = sorted(p for p in out.glob("spk??_p?.json") if not args.only or p.stem in args.only)
    if not files:
        sys.exit(f"No transcripts found in {out}")
    lines = [f"Transcript flags: gaps of {MIN_GAP_S:.0f} s or more inside a candidate turn, and words with "
             f"confidence below {MAX_CONFIDENCE:.0%}. Times are minutes:seconds from the start of the recording.", ""]
    for p in files:
        found = flags(json.loads(p.read_text(encoding="utf-8"))["words"])
        gaps = sum(f[1].startswith("gap") for f in found)
        lines.append(f"{p.stem}: {gaps} long gaps, {len(found) - gaps} low-confidence words")
        lines += [f"  [{clock(t)}] {what}: {text}" for t, what, text in found]
        lines.append("")
    report = "\n".join(lines)
    print(report)
    (out / "transcript_flags.txt").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
