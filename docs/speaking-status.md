# Speaking: status (paused 19 Nov 2026)

Speaking work is paused while the Writing grader is finished. This note is where to pick it up. Details of the
method and settings are in [speaking-transcription.md](speaking-transcription.md).

## Done

- **Transcription of all 12 recordings** (6 students, Parts 1 and 2): verbatim, with word timings, Examiner /
  Candidate labels and pause marks. faster-whisper large-v3 on this computer; voice labels with SpeechBrain.
  spk01_p2 was re-copied (the first copy was incomplete) and transcribed on 17 Nov 2026.
  Commit `29aab6a`.
- **Hand check of three Part 2 excerpts** (spk02, spk04, spk06; 711 words, checked by ear): 1 made more correct,
  3 misheard, 2 fillers (filler / repeat / false start), 0 speaker labels. Counts in
  speaking-transcription.md; the full list stays with the data. Commit `4e77d7c`.
- **Transcript check script** `src/speaking/check_transcripts.py`: flags gaps of 3 s or more inside a candidate
  turn and words with confidence below 10%, per recording, without changing the transcripts. Commit `26b92f4`.

## Known issues

- **spk01_p1, 02:53–03:18:** Whisper wrote no words for 25 seconds, but the audio is at normal speech level
  throughout, so about 25 s of the candidate's speech is probably missing from the transcript.
- **spk04_p2, the end:** "Thanks for watching!" was invented by Whisper (a known Whisper habit on near silence),
  labelled Examiner.
- **Speaker labels still to spot-check:** spk05_p1 first (only 65% labelled Candidate, lower than the others),
  then spk01_p2. Fixes go in `DATA_DIR/transcripts/speaker_fixes.json`.

## Decided but not built

- a. Show gaps where the audio is at speech level as `[untranscribed speech Xs]`, not as pauses.
- b. Re-transcribe spk01_p1 02:50–03:20 on its own, to see whether the missing words come back.
- c. Confidence flag: only flag 0% words that aren't fillers (the current 10% flag is noisy: about 117 of its 153
  flags are real fillers, back-channels or false starts).

## Decision

The grader is tested on Whisper's uncorrected output, as the app would produce it. Transcripts are never corrected
by hand, and there is no word-fix file.

## Next

1. Bands for the 6 students.
2. Then the Speaking grader prompt.

## Where the data is

Everything is in the `ielts-data/` folder named by DATA_DIR in `.env`, outside the repository and never committed:

- `DATA_DIR/recordings/`: the 12 recordings (`spkNN_p1`, `spkNN_p2`);
- `DATA_DIR/audio/`: the audio taken from them (16 kHz wav);
- `DATA_DIR/transcripts/`: `<id>.json`, `<id>.txt`, `<spkNN>_combined.txt`, `speaker_fixes.json` (when made),
  `transcript_flags.txt`;
- `DATA_DIR/transcripts/excerpts/`: the three excerpts (wav and txt), `check_results.md` (full hand-check list),
  and `checked/` (the hand-corrected excerpts; never overwrite).

## Commands

From the project folder, with (.venv) active:

```
python src/speaking/transcribe.py                                  # all recordings (reuses saved words)
python src/speaking/transcribe.py --only spk01_p2                  # one recording
python src/speaking/transcribe.py --redo                           # transcribe again even if words are saved
python src/speaking/transcribe.py --excerpts spk02 spk04 spk06     # also cut the excerpts (overwrites
                                                                   # excerpts/*.txt, never excerpts/checked/)
python src/speaking/check_transcripts.py                           # flag long gaps and low-confidence words
```

After editing `speaker_fixes.json`, run `transcribe.py --only <id>` again: only the labels and text files are
redone, not Whisper.
