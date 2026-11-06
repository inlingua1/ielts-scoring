# Can Claude mark IELTS Writing essays? Final results

6 November 2026 · Jamie

## In short

Claude (Anthropic's AI, the Opus 5.5 model) can give a useful estimate of an IELTS Writing band, but not one students should rely on without a teacher check. On published Cambridge essays it is within half a band of the examiner about 4 times out of 5, and it clearly tells weak essays from strong ones. Its main weakness is the 6.0–7.0 range, where it can't reliably tell the bands apart and tends to mark strong essays too low. I recommend building it into the app as a labelled estimate, with the safeguards below.

## What we tested and how

We did not train an AI. We gave Claude the official IELTS Writing band descriptors (May 2023) and 4 example essays per task marked by our teachers, then asked it to mark essays whose bands we already knew. It never saw those bands.

- **Essays used:**
  - 56 candidate essays from 13 Cambridge IELTS books, with the examiner's band (Academic Task 1 and Task 2, bands 3.5 to 7.5);
  - 8 essays from our school, with our teachers' bands (including 5 at band 9);
  - 10 "very good" answers written by examiners, as a sanity check: Claude should mark these 7.0 or above.
- **Practice set and test set:** the essays were split in advance. 54 essays (47 Cambridge, 7 school) were used for all the experiments. The other 10 (9 Cambridge, 1 school) were locked away as a **test set**, never looked at, and marked only once, at the very end, with the final version. This checks that we didn't just tune the grader to suit the practice essays.
- **Every essay was marked twice**, in separate sessions, to check that Claude gives the same mark twice.
- **Experiments:** we changed one thing at a time and kept a change only if it beat the current version on both markings by more than the normal run-to-run difference (about 3 essays). We tried:
  - telling Claude to judge each of the 4 criteria on its own: **kept** (it stopped giving the same band for all four criteria);
  - asking it to list evidence before scoring, explaining what bands 7 and 8 still allow, telling it to check the next band up, and showing it pairs of 6.0 and 7.0 essays: no improvement;
  - adding a fixed correction to its bands afterwards: no improvement;
  - a cheaper Claude model (Sonnet 5.5): about half the cost, but clearly less accurate;
  - fewer example essays: slightly worse, and saved nothing;
  - marking each essay 3 times and taking the middle mark: no more accurate, 3 times the cost.

## The final grader and its accuracy

**Final version:** Claude Opus 5.5, the official descriptors summarised in our own words, 4 teacher-marked examples per task, the rule to judge each criterion on its own, and one marking per essay.

| | Practice set (54 essays) | Test set (10 essays) |
|---|---|---|
| Within half a band, Cambridge essays | **81–83%** (47 essays) | 78% (7 of 9) |
| Within half a band, all essays | 70–72% (school essays pull this down, see below) | **80% (8 of 10)** |
| Same band as the examiner or teacher | 33% | 30–40% |
| Agreement score (QWK: 0 = guessing, 1 = perfect), Cambridge | 0.80–0.81 | 0.42 |
| "Always guess the most common band" would get | 53% within half a band (Cambridge) | 70% within half a band |
| Same overall band both times | about 5 in 6 essays | |
| Examiners' "very good" answers | all 7.0 or above (average 8.2) | 7.5 and 8.0 |

**How to read the test set.** The test result is in line with the practice set, but it is too small to prove much on its own. Only 10 essays, and 5 of them were band 6.5. Simply guessing "6.5" every time would already be within half a band for 7 of the 10, so Claude's 8 of 10 is not enough to show it beats guessing. The low agreement score (0.42) also comes from the small set: two misses out of nine move it a lot. The stronger evidence is the 54-essay practice set, where Claude's 81–83% compares with 53% for guessing. On the test set, the essays it missed were the same kinds it missed in practice: a band 7.0 essay marked 1.5 bands too low, and a band 4.5 essay marked 1 band too high.

## What it does well

- **Tells weak and strong essays apart.** It separates bands 3.5 to 5.5 well and recognises 7.5 essays fairly well.
- **Mostly close to the examiner.** About 4 in 5 Cambridge essays are within half a band, and its average is only about 0.2 of a band below the examiner.
- **Consistent.** About 5 in 6 essays get the same overall band when marked a second time; the rest differ by half a band, occasionally one band.
- **Passes the sanity check.** Every examiner "very good" answer was marked 7.0 or above.
- **Reliable to run.** No marking failed in the final runs.

## Its limits

- **Bands 6.0, 6.5 and 7.0 blur together.** On average Claude gives examiner 6.0, 6.5 and 7.0 essays almost the same band (about 6.0–6.3). So when Claude says 6.0, the examiner's band could be anywhere from 5.5 to 7.0. None of our fixes changed this.
- **Strong essays are marked low.** Examiner 7.0 essays come out about 0.7 of a band low on average, and sometimes 1.5 bands low.
- **Our school's band 9 essays are marked about 2 bands lower** (around 7.0), and none of the 5 reached 8. Our band 7 essays were about 1.5 bands lower. We can't yet tell whether Claude is too harsh or the teacher marks are generous: a second teacher is marking these essays without seeing the first marks, and we are waiting for that.
- **Little evidence at bands 4.0–4.5 and none at 8–9.** Only 4 of the essays we tested are at 4.0–4.5 (and the 4.5 in the test set was marked a band too high), and the Cambridge books have no essays at 8 or above. Accuracy at these bands is unknown, and band 4–4.5 is within our students' range.
- **Claude may have seen the Cambridge essays before.** They are published online, so results on our own students' essays could be lower.
- **Overall band only.** Cambridge gives one band per essay, so we have not yet checked Claude's marks for each of the 4 criteria.

## Recommended safeguards for the app

1. **Show a band range for middle bands.** When Claude's estimate is in the 6.0–7.0 area, show a range (for example "about 6.0–7.0") rather than a single band, since it can't reliably separate these bands.
2. **Teacher review for essays graded 6.0 or above.** This is where the blur and the under-marking happen, and where many of our students' target bands are.
3. **Same essay, same result.** Save each result and return it if the identical text is submitted again, so a student never gets two different bands for the same essay (otherwise about 1 in 6 would).
4. Keep labelling every band as an estimate, never an official IELTS score.

## Cost and what the app needs

- **About US$0.08 per essay** on Opus 5.5 at current API prices, before prompt caching (a discount for reusing the same instructions, which should lower this). A full Writing test has 2 essays, so about $0.16; 1,000 essays would be about $80.
- **The app needs the paid Claude API and a server.** All testing ran on my own Claude subscription, which an app can't use. A server is needed to keep the API key secret, send essays to Claude, and save results (needed for safeguard 3).

## Next steps

1. **Your decision:** whether to go ahead with Claude-based Writing marking in the app, as a labelled estimate with the safeguards above.
2. **Second teacher marking** of the school essays, to settle whether the band 9 gap is Claude or the marking.
3. **Test on our own students' essays:** two teachers mark the same set (with student consent) on all 4 criteria. This checks the criterion marks, avoids the "seen online" problem, and shows how closely two teachers agree with each other.
4. **More essays at bands 4.0–4.5 and 8–9.**
5. **Agree with teachers** the accuracy target and the rule for rounding the 4 criterion bands into one band.
6. **Developer:** set up the paid API, server and result saving; independently re-check the results; teachers review a sample of Claude's written feedback before students see it.
