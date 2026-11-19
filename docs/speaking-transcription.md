# Speaking step 1: transcription

`src/speaking/transcribe.py` turns the Speaking recordings into verbatim transcripts with word timings and speaker
labels. It does not grade anything.

## Input and output

- **Input:** `DATA_DIR/recordings/spkNN_p1.mp4` and `spkNN_p2.mp4` (6 students, Parts 1 and 2, examiner and
  candidate together).
- **Output** (all in DATA_DIR, never in the repository; `*.mp4`, `*.m4a` and `transcripts/` are also in .gitignore):
  - `DATA_DIR/audio/<id>.wav`: the audio taken from the mp4 (16 kHz mono);
  - `DATA_DIR/transcripts/<id>.json`: settings, timing, every word with its start and end time, Whisper's
    confidence and the speaker, and the turns;
  - `DATA_DIR/transcripts/<id>.txt`: readable transcript, one turn per paragraph with its start time;
  - `DATA_DIR/transcripts/<spkNN>_combined.txt`: Part 1 then Part 2 for one student;
  - `DATA_DIR/transcripts/excerpts/`: with `--excerpts`, up to 2 minutes of the candidate's Part 2 long turn (audio
    and matching text) for checking by hand.

## Whisper model and settings

- **faster-whisper** (a faster way of running OpenAI's Whisper; MIT licence, usable commercially) with the
  **large-v3** model, on this computer's processor (`compute_type` int8). No cloud service.
- **Verbatim:** Whisper tends to drop "um", "uh" and repeats. To keep them as far as possible:
  - a sentence full of fillers, repeats and false starts
    ("Um, well, uh, I- I think, er, it's, it's quite- I mean, it is, um, really good. Hmm.") is given to Whisper
    before every 30-second window (`hotwords`), which nudges it to write speech the same way;
  - Whisper is not fed its own previous text (`condition_on_previous_text=False`). In the first test (spk03 Part 2,
    with the sentence as `initial_prompt` and previous text fed back) Whisper got stuck writing "uh" about 90 times
    and lost 14 seconds of real speech; with these settings the loop was gone and the speech came back;
  - the silence filter (`vad_filter`) is off, as it can cut quiet fillers;
  - nothing is corrected or tidied afterwards.
  Whisper may still miss some fillers; the hand-checked excerpts will show how many.
- Other settings: `language="en"`, `word_timestamps=True`, `temperature=0` (same output on every run),
  `beam_size=5`.
- Speed on this laptop (Intel i7-1355U, no graphics card): about 3 to 4 minutes of processing per minute of audio
  (the first full run, 11 recordings, 37 minutes of audio, took about 2 hours 40 minutes).
- CrisperWhisper was not used: its licence does not allow commercial use (checked 10 Nov 2026).

## Speaker labels (Examiner / Candidate)

No account or token is needed. A voice model (SpeechBrain `spkrec-ecapa-voxceleb`) turns a stretch of speech into
a voice fingerprint. Per student, using Part 1 and Part 2 together (Part 1 has plenty of examiner speech):

1. the speech is cut into chunks at gaps of 0.3 s or more. The chunks' fingerprints are split into two groups, and
   the group that talks more is the **Candidate**. Each group's average fingerprint is that voice's profile;
2. each word is labelled with the profile that the 1.5 seconds around it sound closer to. Switches shorter than
   1 second between two stretches of the other voice are treated as mistakes.

Each word's `voice_score` is saved in the JSON: above 0 is closer to the candidate, below 0 to the examiner, and
near 0 means unsure.

A first, simpler version (two groups of 1.5-second windows, one recording at a time) failed on spk03 Part 2: with
so little examiner speech, it split the candidate's own voice in two and the labels flipped every few seconds.

**Limits:** a word or two at the edge of a turn can land on the wrong side (e.g. the examiner's "Perfect." at the
end of an answer), and an examiner's "Mm-hmm" during the candidate's talk is usually labelled Candidate. Short
misfires inside a long turn can still happen. The labels are automatic, so spot-check them. To fix a recording, add it to
`DATA_DIR/transcripts/speaker_fixes.json` and run the script again (Whisper is not run again):

```json
{"spk03_p1": {"swap": true}, "spk05_p2": {"spans": [[12.0, 15.5, "Examiner"]]}}
```

## Pauses

Gaps of 1 second or more between two words inside a candidate turn are marked, e.g. `[pause 1.4s]`.

**Limit:** the gap is measured from Whisper's word timings, which can be a few tenths of a second off (a word's end
often runs into the silence after it). So a pause close to 1 second may be marked or missed wrongly, and pause
lengths are approximate.

## Hand check of the excerpts (17 Nov 2026)

The three Part 2 excerpts (spk02, spk04, spk06; 711 words in all, about 6 minutes) were corrected by ear and compared
word by word with Whisper's output. The corrected files are kept in `DATA_DIR/transcripts/excerpts/checked/`
(never overwritten), and the full list is in `DATA_DIR/transcripts/excerpts/check_results.md`.

| Excerpt | Words checked | a. made more correct | b. misheard | c. filler / repeat / false start | d. speaker |
|---|---|---|---|---|---|
| spk02_p2 | 166 | 1 | 1 | 0 | 0 |
| spk04_p2 | 218 | 0 | 1 | 2 | 0 |
| spk06_p2 | 327 | 0 | 1 | 0 | 0 |
| **Total** | **711** | **1** | **3** | **2** | **0** |

a = Whisper made the speech more correct than what was said; b = wrong word, a word added that nobody said, or real
words left out; c = filler, repeat or false start missing or added; d = speaker label. One spelling-only change was
listed but not counted.

- Two of the three b's were one-word "sentences" Whisper invented, about 0.1 s long with 0% confidence.
- One b and both c's came from one stretch of speech that Whisper skipped completely.
- The excerpts only contain words labelled Candidate, so this check can't find examiner words that are missing
  from them.

## Flags for skipped or invented words

The grader will be tested on Whisper's uncorrected output, as the app would produce it, so the transcripts are not
corrected. `src/speaking/check_transcripts.py` only flags places to listen to, per recording. It reads the saved
JSONs, never changes them, and saves its report as `DATA_DIR/transcripts/transcript_flags.txt`:

- **Gaps of 3 seconds or more between two words inside a candidate turn** (Whisper may have skipped speech).
- **Words with Whisper confidence below 10%.**

First run (19 Nov 2026, 12 recordings):

- **4 long gaps.** These include the 4.5 s gap where the hand check found skipped speech (spk04_p2). They also
  include a 25 s gap in spk01_p1 Part 1 at 02:53–03:18, where the audio is at normal speech level throughout, so
  about 25 s of the candidate's speech is probably missing from that transcript.
- **153 low-confidence words.** About 117 are real fillers, back-channels or the "-" of a false start; Whisper is
  often unsure of these, so this flag is noisy. It does catch the two words found invented in the hand check (both
  0%). It also catches "Thanks for watching!" at the end of spk04_p2, a phrase Whisper is known to invent on near
  silence.

## Running it

```
python src/speaking/transcribe.py                                  # all recordings
python src/speaking/transcribe.py --only spk03_p2                  # one recording
python src/speaking/transcribe.py --excerpts spk02 spk04 spk06     # all recordings, then the excerpts
python src/speaking/transcribe.py --redo                           # transcribe again even if words are saved
python src/speaking/check_transcripts.py                           # flag long gaps and low-confidence words
```

A recording that can't be read (for example an incomplete copy) is skipped and reported.
