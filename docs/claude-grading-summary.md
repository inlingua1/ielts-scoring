# Can Claude mark IELTS Writing essays? First test

29 October 2026 · Jamie

## What we tested

Before anyone builds the real app, we wanted to know whether an AI can already mark IELTS Writing like an examiner. We did not train anything. Claude (Opus 5.5) was given:

- the official IELTS Writing band descriptors (May 2023)
- 6 example essays (3 for Task 1, 3 for Task 2), each with its examiner band and the examiner's explanation

It then marked 29 published Cambridge sample essays (13 Task 1, 16 Task 2) whose examiner bands we already know. Claude never saw those bands. Each essay was marked twice, in completely separate sessions, to check whether Claude gives the same mark twice.

## Results

| | First marking | Second marking |
|---|---|---|
| Same band as the examiner | 9 of 29 | 8 of 29 |
| Within half a band of the examiner | **23 of 29 (79%)** | **24 of 29 (83%)** |
| 1 band or more away | 6 of 29 | 5 of 29 |
| Biggest difference | 1.5 bands | 1.5 bands |

- **Claude marks a little too low.** On average it is about a third of a band below the examiner. Every miss of 1 band or more was too low; Claude was never more than half a band too high. It is hardest on the strongest essays: those the examiner gave 7.0 or 7.5 were marked about half a band to one band too low.
- **Claude is consistent.** It gave the same overall band both times for 27 of the 29 essays. The other 2 differed by half a band and 1 band.
- **It tells weak and strong essays apart.** Always guessing "6.0" would be within half a band for only 62% of these essays. Claude's agreement score with the examiner (QWK: 0 = no better than guessing, 1 = perfect) was 0.72–0.76. Our earlier test with a small free model (Qwen) scored 0.45 and gave almost every essay the same mark.
- **Sanity check passed.** Claude marked 9 "very good" answers written by examiners at 7.0 to 9.0 (average 8.0), as expected.
- **Feedback needs work.** The written advice looks sensible and specific. However, Claude usually wrote 4–6 sentences when asked for 2–3.

## Is it accurate enough?

**Promising, but not yet proven.** Claude is within half a band of the examiner about 4 times out of 5, is consistent, and clearly separates weak essays from strong ones. That makes it a reasonable basis for practice feedback labelled as an estimate. It is not yet good enough to give students bands they would rely on without a teacher check, mainly because it under-marks strong essays and because the test was small.

## Limits of this test

- **Small and narrow.** Only 29 essays were marked. The examiner bands range from 3.5 to 7.5, and there is nothing at 8 or above. Only 4 essays were below 5.5, so each band rests on between 1 and 9 essays.
- **Claude may have seen these essays before.** Cambridge sample answers are published and widely shared online, sometimes with their bands, so Claude may have met some of them during its training. Results on our own students' essays could be lower.
- **Overall band only.** Cambridge gives one overall band per essay, not the four criterion bands, so we cannot yet check whether Claude's marks for each criterion are right.
- **Not how the app would run.** This test ran on my own Claude subscription through Claude Code. The finished app cannot run that way. It will need the paid Claude API or a hosted model. At API prices this test would have cost about US$2 for 76 markings (about 3 US cents per marking).
- The rule for rounding the four criterion bands into one overall band is still to be confirmed with teachers.

## What we should test next

1. **Teachers review the biggest misses** (3 essays) and a sample of Claude's feedback.
2. **Test on our own students' essays.** Two teachers mark the same set (with student consent) on all four criteria. This gives a fair test without the "seen online" problem, checks the criterion marks, and shows how closely two teachers agree with each other.
3. **Fix the under-marking of strong essays**, for example by adding a 7.0+ example, and fix the feedback length. Re-check on a small set before the final test.
4. **Add more Cambridge books**, especially essays at band 8 and above and below 5.
5. **Price the API option** against a hosted model for the real app.
6. **Final check:** run once on the held-back test set, which nobody has looked at yet.
