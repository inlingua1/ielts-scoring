"""
Speaking step 1: transcription only (no grading). Turns each recording in DATA_DIR/recordings/ (spkNN_p1.mp4 and
spkNN_p2.mp4, examiner and candidate together) into a verbatim transcript with word timings and speaker labels.

For each recording:
  1. the audio is read from the mp4 (16 kHz mono, as Whisper needs) and saved as DATA_DIR/audio/<id>.wav;
  2. faster-whisper large-v3 transcribes it on this computer (no cloud service), with word timings. Whisper tends
     to tidy speech, so every 30 s window gets a prompt full of fillers, repeats and false starts (FILLER_PROMPT,
     which nudges it to keep them) and its silence filter is off (it can cut quiet "um"s). Nothing is corrected
     afterwards;
  3. each word gets a speaker, using a voice model (SpeechBrain ECAPA) that turns a stretch of speech into a voice
     fingerprint. Per student, using all their recordings together (Part 1 has plenty of examiner speech):
       a. the speech is cut into chunks at gaps of 0.3 s or more; the chunks' fingerprints are split into 2 groups
          and the group that talks more is the Candidate. Each group's average fingerprint is that voice's profile;
       b. every word is labelled with the profile its surroundings (1.5 s windows) sound closer to. Switches shorter
          than 1 s between two stretches of the other voice are treated as mistakes.
     Each word's voice_score (closer to Candidate > 0 > closer to Examiner) is saved: near 0 means unsure.
     Spot-check the labels; fix a wrong file in DATA_DIR/transcripts/speaker_fixes.json (below) and run again;
  4. pauses of 1 second or more between words inside a candidate turn are marked, e.g. [pause 1.4s]. Whisper's word
     timings can be a few tenths of a second off, so a pause close to 1 second may be marked or missed wrongly.

Writes to DATA_DIR/transcripts/ (never into the repository):
    <id>.json                 settings, timing, words (text, start, end, probability, speaker, voice_score), turns
    <id>.txt                  readable transcript, one turn per paragraph with its start time
    <spkNN>_combined.txt      Part 1 then Part 2 for one student
    excerpts/<id>_excerpt.wav and .txt   with --excerpts: up to 2 minutes of the candidate's Part 2 long turn

speaker_fixes.json (optional), per recording: swap the two labels, and/or set the speaker for spans in seconds:
    {"spk03_p1": {"swap": true}, "spk05_p2": {"spans": [[12.0, 15.5, "Examiner"]]}}

Whisper runs once per recording; later runs reuse the saved words (--redo transcribes again) and only redo the
speaker labels, pauses and text files (for every saved recording of the students processed). A recording that
can't be read (e.g. an incomplete copy) is skipped and reported.

Run from the project folder, with (.venv) active:
    python src/speaking/transcribe.py                                  # all recordings
    python src/speaking/transcribe.py --only spk03_p2                  # one recording
    python src/speaking/transcribe.py --excerpts spk02 spk04 spk06     # all recordings, then the excerpts
"""
import argparse
import json
import os
import re
import sys
import time
import wave
from datetime import datetime
from pathlib import Path

import numpy as np
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]

MODEL = "large-v3"
COMPUTE_TYPE = "int8"  # fastest on a laptop processor; small accuracy cost against float32
SR = 16000
FILLER_PROMPT = "Um, well, uh, I- I think, er, it's, it's quite- I mean, it is, um, really good. Hmm."
# The filler prompt goes in as "hotwords", which faster-whisper puts in front of every 30 s window. With
# initial_prompt it would only reach the first window, and feeding back the previous text (condition_on_previous_text)
# let a run of "uh, uh, uh" copy itself forward (test on spk03_p2, 13 Nov 2026).
WHISPER_SETTINGS = {"language": "en", "word_timestamps": True, "vad_filter": False, "hotwords": FILLER_PROMPT,
                    "temperature": 0.0, "beam_size": 5, "condition_on_previous_text": False}
VOICE_MODEL = "speechbrain/spkrec-ecapa-voxceleb"
CHUNK_GAP_S = 0.3  # speech is cut into chunks at gaps this long, to find the two voices
WINDOW_S, HOP_S = 1.5, 0.25  # windows that label each word
MIN_SWITCH_S = 1.0  # shorter switches between two stretches of the other voice are relabelled
MIN_PAUSE_S = 1.0
EXCERPT_S = 120
NAME = re.compile(r"^(spk\d\d)_(p[12])\b")
PART_NAMES = {"p1": "Part 1", "p2": "Part 2"}
VOICE_SETTINGS = {"voice_model": VOICE_MODEL, "voice_groups": "KMeans, 2 groups, per student (all recordings)",
                  "chunk_gap_s": CHUNK_GAP_S, "window_s": WINDOW_S, "hop_s": HOP_S, "min_switch_s": MIN_SWITCH_S,
                  "min_pause_s": MIN_PAUSE_S}


def recordings(data):
    """{id: path}, e.g. {"spk02_p1": .../spk02_p1.mp4.mp4}."""
    found = {}
    for p in sorted((data / "recordings").iterdir()):
        m = NAME.match(p.name)
        if m and ".mp4" in p.name.lower():
            found[f"{m.group(1)}_{m.group(2)}"] = p
    return found


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def write_wav(path, audio):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())


def load_audio(src, wav):
    """16 kHz mono audio, from the saved .wav if there is one, else from the mp4 (then saved)."""
    if wav.exists():
        return read_wav(wav)
    import av  # faster_whisper.decode_audio doesn't work with av 19, so the audio is read here
    resampler, chunks = av.AudioResampler(format="s16", layout="mono", rate=SR), []
    with av.open(str(src)) as container:
        for frame in container.decode(audio=0):
            chunks += [f.to_ndarray().ravel() for f in resampler.resample(frame)]
    chunks += [f.to_ndarray().ravel() for f in resampler.resample(None)]
    audio = np.concatenate(chunks).astype(np.float32) / 32768
    write_wav(wav, audio)
    return audio


def transcribe(model, audio):
    segments, _ = model.transcribe(audio, **WHISPER_SETTINGS)
    # space_before: False when Whisper writes the word joined to the one before ("Mm" + "-hmm", "p" + ".m.")
    return [{"word": w.word.strip(), "space_before": w.word.startswith(" "), "start": round(w.start, 2),
             "end": round(w.end, 2), "probability": round(w.probability, 3)}
            for s in segments for w in s.words if w.word.strip()]


def fingerprints(encoder, segments):
    """Voice fingerprints (unit length), one per audio segment; same-length segments go in batches of 32."""
    import torch
    out = []
    same_length = len({len(s) for s in segments}) == 1
    step = 32 if same_length else 1
    for i in range(0, len(segments), step):
        with torch.no_grad():
            out.append(encoder.encode_batch(torch.from_numpy(np.stack(segments[i:i + step]))).squeeze(1).numpy())
    out = np.concatenate(out)
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def voice_profiles(encoder, recs):
    """({"Candidate": profile, "Examiner": profile}, their similarity) for one student. recs: {id: (audio, words)}."""
    from sklearn.cluster import KMeans
    chunks = []  # (audio, start, end)
    for audio, words in recs.values():
        first = words[0]
        for prev, w in zip(words, words[1:] + [None]):
            if w is None or w["start"] - prev["end"] >= CHUNK_GAP_S:
                chunks.append((audio, first["start"], prev["end"]))
                first = w
    emb = fingerprints(encoder, [a[int(s * SR):int(max(e, s + 0.5) * SR)] for a, s, e in chunks])
    length = np.array([e - s for _, s, e in chunks])
    groups = KMeans(n_clusters=2, n_init=10, random_state=0).fit_predict(emb, sample_weight=np.maximum(length, 0.3))
    candidate = int(np.argmax([length[groups == g].sum() for g in (0, 1)]))
    profiles = {}
    for name, g in (("Candidate", candidate), ("Examiner", 1 - candidate)):
        long_enough = (groups == g) & (length >= 1.0)  # short chunks give unreliable fingerprints
        p = emb[long_enough if long_enough.any() else groups == g].mean(axis=0)
        profiles[name] = p / np.linalg.norm(p)
    return profiles, round(float(profiles["Candidate"] @ profiles["Examiner"]), 2)


def label_words(encoder, audio, words, profiles, fixes):
    """Adds "speaker" and "voice_score" to each word; returns the share of speaking time per speaker."""
    starts = np.arange(0, len(audio) / SR - WINDOW_S, HOP_S)
    spans = np.array([(w["start"], w["end"]) for w in words])
    starts = np.array([t for t in starts if ((spans[:, 0] < t + WINDOW_S) & (spans[:, 1] > t)).any()])
    n = int(WINDOW_S * SR)
    emb = fingerprints(encoder, [audio[int(t * SR):int(t * SR) + n] for t in starts])
    score = emb @ profiles["Candidate"] - emb @ profiles["Examiner"]
    centres = starts + WINDOW_S / 2
    for w in words:
        mid = (w["start"] + w["end"]) / 2
        covering = (starts <= mid) & (mid < starts + WINDOW_S)
        w["voice_score"] = round(float(score[covering].mean() if covering.any()
                                       else score[np.abs(centres - mid).argmin()]), 3)
        w["speaker"] = "Candidate" if w["voice_score"] > 0 else "Examiner"
    for _ in range(2):  # short switches: relabel, twice in case one fix creates another
        runs = []  # [first word, last word] of each stretch of one speaker
        for i, w in enumerate(words):
            if runs and words[runs[-1][1]]["speaker"] == w["speaker"]:
                runs[-1][1] = i
            else:
                runs.append([i, i])
        for k in range(1, len(runs) - 1):
            a, b = runs[k]
            before, after = words[runs[k - 1][1]]["speaker"], words[runs[k + 1][0]]["speaker"]
            if words[b]["end"] - words[a]["start"] < MIN_SWITCH_S and before == after:
                for w in words[a:b + 1]:
                    w["speaker"] = before
    if fixes.get("swap"):
        for w in words:
            w["speaker"] = "Examiner" if w["speaker"] == "Candidate" else "Candidate"
    for start, end, speaker in fixes.get("spans", []):
        for w in words:
            if start <= (w["start"] + w["end"]) / 2 < end:
                w["speaker"] = speaker
    talk = {s: sum(w["end"] - w["start"] for w in words if w["speaker"] == s) for s in ("Candidate", "Examiner")}
    return {s: round(t / sum(talk.values()), 3) for s, t in talk.items()}


def add_word(parts, w):
    if parts and not w.get("space_before", True):
        parts[-1] += w["word"]
    else:
        parts.append(w["word"])


def turns(words):
    out = []
    for w in words:
        if out and out[-1]["speaker"] == w["speaker"]:
            out[-1]["words"].append(w)
        else:
            out.append({"speaker": w["speaker"], "words": [w]})
    return [{"speaker": t["speaker"], "start": t["words"][0]["start"], "end": t["words"][-1]["end"],
             "text": turn_text(t["words"], t["speaker"] == "Candidate")} for t in out]


def turn_text(words, mark_pauses):
    parts = [words[0]["word"]]
    for prev, w in zip(words, words[1:]):
        gap = w["start"] - prev["end"]
        if mark_pauses and gap >= MIN_PAUSE_S:
            parts.append(f"[pause {gap:.1f}s]")
        add_word(parts, w)
    return " ".join(parts)


def clock(s):
    return f"{int(s // 60):02d}:{int(s % 60):02d}"


def readable(result):
    return "\n\n".join(f"[{clock(t['start'])}] {t['speaker']}: {t['text']}" for t in result["turns"])


def header(rec_id, result):
    s = result["settings"]
    return (f"{rec_id[:5]} {PART_NAMES[rec_id[6:]]}: {s['source_file']} ({s['duration_s'] / 60:.1f} min)\n"
            f"Verbatim transcript by faster-whisper {MODEL} on this computer. Speakers labelled automatically "
            f"(Candidate {s['speaker_share']['Candidate']:.0%} of speaking time): spot-check them.\n"
            f"Times are minutes:seconds from the start of the recording. [pause N.Ns] = a gap of "
            f"{MIN_PAUSE_S:.0f} s or more inside a candidate turn.")


def excerpt(rec_id, result, audio, out_dir):
    """Up to EXCERPT_S seconds from the start of the candidate's longest turn: .wav and matching .txt."""
    cand = [t for t in result["turns"] if t["speaker"] == "Candidate"]
    if not cand:
        return f"{rec_id}: no candidate turn found"
    turn = max(cand, key=lambda t: t["end"] - t["start"])
    words = [w for w in result["words"] if turn["start"] <= w["start"] and w["end"] <= turn["end"]
             and w["end"] <= turn["start"] + EXCERPT_S]
    start, end = max(0.0, words[0]["start"] - 0.3), words[-1]["end"] + 0.3
    write_wav(out_dir / f"{rec_id}_excerpt.wav", audio[int(start * SR):int(end * SR)])
    lines, line = [], []  # one line per sentence, timed from the start of the excerpt
    for prev, w in zip([None] + words, words):
        if not line:
            line.append(f"[{clock(w['start'] - start)}]")
        if prev and w["start"] - prev["end"] >= MIN_PAUSE_S:
            line.append(f"[pause {w['start'] - prev['end']:.1f}s]")
        add_word(line, w)
        if w["word"].endswith((".", "?", "!")):
            lines.append(" ".join(line))
            line = []
    if line:
        lines.append(" ".join(line))
    note = ("the whole long turn" if words[-1]["end"] >= turn["end"] - 0.01
            else f"the first {EXCERPT_S // 60} minutes of the long turn")
    text = (f"{rec_id} excerpt for hand-checking: {note}, {end - start:.0f} s, from {clock(start)} to {clock(end)} "
            f"in the recording ({result['settings']['source_file']}).\n"
            f"Audio: {rec_id}_excerpt.wav. Times are from the start of the excerpt.\n\n" + "\n".join(lines) + "\n")
    (out_dir / f"{rec_id}_excerpt.txt").write_text(text, encoding="utf-8")
    return f"{rec_id}: {end - start:.0f} s excerpt ({note})"


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", metavar="ID", help="recordings to process, e.g. spk03_p2 (default: all)")
    ap.add_argument("--redo", action="store_true", help="transcribe again even if words are saved")
    ap.add_argument("--excerpts", nargs="+", metavar="STUDENT", help="students to cut Part 2 excerpts for, e.g. spk02")
    args = ap.parse_args()
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    out, audio_dir = data / "transcripts", data / "audio"
    out.mkdir(exist_ok=True)
    audio_dir.mkdir(exist_ok=True)
    found = recordings(data)
    if args.only and set(args.only) - set(found):
        sys.exit(f"Not found in {data / 'recordings'}: {sorted(set(args.only) - set(found))}")
    todo = [k for k in found if not args.only or k in args.only]
    fixes_file = out / "speaker_fixes.json"
    fixes = json.loads(fixes_file.read_text(encoding="utf-8")) if fixes_file.exists() else {}

    import av
    import faster_whisper
    import torch
    from speechbrain.inference.speaker import EncoderClassifier
    from speechbrain.utils.fetching import LocalStrategy
    torch.set_num_threads(os.cpu_count())
    encoder = EncoderClassifier.from_hparams(source=VOICE_MODEL, run_opts={"device": "cpu"},
                                             savedir=str(Path.home() / ".cache" / "speechbrain" / "spkrec-ecapa-voxceleb"),
                                             local_strategy=LocalStrategy.COPY)
    model, skipped, audio_of = None, {}, {}
    for student in sorted({k[:5] for k in todo}):
        recs, settings_of = {}, {}  # every recording of this student with words: {id: (audio, words)}
        for rec_id in (k for k in found if k[:5] == student):
            json_path = out / f"{rec_id}.json"
            saved = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else None
            if rec_id not in todo and not saved:
                continue
            try:
                audio = load_audio(found[rec_id], audio_dir / f"{rec_id}.wav")
            except (av.error.FFmpegError, OSError) as e:  # e.g. an incomplete copy of the mp4
                skipped[rec_id] = f"can't read {found[rec_id].name}: {type(e).__name__}: {e}"
                print(f"SKIPPED {rec_id}: {skipped[rec_id]}")
                continue
            audio_of[rec_id] = audio
            if saved and not (args.redo and rec_id in todo):
                words = [{k: w[k] for k in ("word", "space_before", "start", "end", "probability") if k in w}
                         for w in saved["words"]]
                settings = {k: v for k, v in saved["settings"].items() if k not in VOICE_SETTINGS}
                print(f"{rec_id}: reusing saved words ({len(words)})")
            else:
                if model is None:
                    model = faster_whisper.WhisperModel(MODEL, device="cpu", compute_type=COMPUTE_TYPE)
                started = time.time()
                words = transcribe(model, audio)
                seconds = time.time() - started
                settings = {"date": datetime.now().isoformat(timespec="seconds"), "source_file": found[rec_id].name,
                            "duration_s": round(len(audio) / SR, 1), "model": MODEL, "compute_type": COMPUTE_TYPE,
                            "faster_whisper_version": faster_whisper.__version__, "whisper_settings": WHISPER_SETTINGS,
                            "transcription_seconds": round(seconds, 1),
                            "seconds_per_audio_second": round(seconds / (len(audio) / SR), 2)}
                print(f"{rec_id}: {len(words)} words, {len(audio) / SR / 60:.1f} min of audio transcribed in "
                      f"{seconds / 60:.1f} min")
            if words:
                recs[rec_id], settings_of[rec_id] = (audio, words), settings
        if not recs:
            continue
        profiles, similarity = voice_profiles(encoder, recs)
        print(f"{student}: voice profiles from {', '.join(recs)} (similarity {similarity})")
        for rec_id, (audio, words) in recs.items():
            share = label_words(encoder, audio, words, profiles, fixes.get(rec_id, {}))
            settings = {**settings_of[rec_id], **VOICE_SETTINGS, "profiles_from": list(recs),
                        "profile_similarity": similarity, "speaker_share": share,
                        "speaker_fixes": fixes.get(rec_id)}
            result = {"settings": settings, "words": words, "turns": turns(words)}
            (out / f"{rec_id}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
            (out / f"{rec_id}.txt").write_text(header(rec_id, result) + "\n\n" + readable(result) + "\n",
                                               encoding="utf-8")
            print(f"  {rec_id}: Candidate {share['Candidate']:.0%}, Examiner {share['Examiner']:.0%} of speaking "
                  f"time; {sum(t['speaker'] == 'Candidate' for t in result['turns'])} candidate turns")

    for student in sorted({k[:5] for k in found}):
        parts = []
        for part in ("p1", "p2"):
            rec_id = f"{student}_{part}"
            title = (f"---------- {PART_NAMES[part].upper()} "
                     f"({found[rec_id].name if rec_id in found else 'no recording'}) ----------")
            j = out / f"{rec_id}.json"
            body = (readable(json.loads(j.read_text(encoding="utf-8"))) if j.exists()
                    else f"Not transcribed: {skipped.get(rec_id, 'recording missing or not processed yet')}")
            parts.append(f"{title}\n\n{body}")
        (out / f"{student}_combined.txt").write_text(
            f"==================== {student} ====================\n"
            f"Verbatim transcripts by faster-whisper {MODEL}; speakers labelled automatically (spot-check them). "
            f"Times are from the start of each recording.\n\n" + "\n\n\n".join(parts) + "\n", encoding="utf-8")

    for student in args.excerpts or []:
        rec_id = f"{student}_p2"
        j = out / f"{rec_id}.json"
        if not j.exists():
            print(f"No excerpt for {student}: {rec_id} not transcribed")
            continue
        (out / "excerpts").mkdir(exist_ok=True)
        audio = audio_of.get(rec_id)
        if audio is None:
            audio = read_wav(audio_dir / f"{rec_id}.wav")
        print("Excerpt", excerpt(rec_id, json.loads(j.read_text(encoding="utf-8")), audio, out / "excerpts"))
    if skipped:
        print(f"\nSkipped {len(skipped)}: " + "; ".join(f"{k} ({v})" for k, v in skipped.items()))


if __name__ == "__main__":
    main()
