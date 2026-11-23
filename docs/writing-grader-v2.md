# Writing grader v2 (frozen 23 Nov 2026)

An exact copy of v2-candidate-A2 (see [writing-batch1.md](writing-batch1.md)), kept so that its results always
describe exactly what is in use. It replaces [Writing grader v1](writing-grader-v1.md), which stays frozen as it was.

**Rule: never edit it.** Any change, however small, becomes **Writing grader v3**, saved in its own folder and tested
again before use. The results below belong to v2 only.

## Where it lives

`DATA_DIR/frozen/writing_grader_v2/` (outside the repository, because the examples are student essays):

| File | SHA-256 |
|---|---|
| `examples/T1_band4.5_01.txt` | `9b472b6dc56fe1e616aa26de3e6cb8e5eae4c5d45360501aa260bb1caf4c393e` |
| `examples/T1_band5.5_01.txt` | `c9dfa4a7848253abd100e0943b8c9ba64f5369b2a5b696d8de566db1163be8d6` |
| `examples/T1_band7.0_01.txt` | `f6d319b9d910be794ad185cebe46ff4083aded976392e8a066172628087a82bf` |
| `examples/T1_band8.0_01.txt` | `c1869aff8cd8c1bc26d7aeeb9e36e56079b65ebce588af8aae547bf970fcddc0` |
| `examples/T2_band4.0_01.txt` | `0c863dcd7fd7707efa60ce37dbfd2a9da12ac6945d30360f9a5574482d2b6789` |
| `examples/T2_band5.5_01.txt` | `ea2da36d4edb1b71fc49eb078e8b8f4cd2e565069392e6bebc119275332475d9` |
| `examples/T2_band7.0_01.txt` | `4947bbcb954eec795808153aaa1f34627d62da18148748058c91add8871f7ff3` |
| `examples/T2_band8.0_01.txt` | `c6ed00abd23da402e8cccab21ddf7d3cf31d2c17339525dcdff48919a839481a` |
| `prototype_grader_prompt.json` (the prompt file the grader runs from) | `96873a6d7d88e18c96207801cda243db6bcfe73e867502311246c68d8a687cca` |
| `system_prompt_T1_ACADEMIC.txt` (readable copy of the Task 1 prompt) | `792a7989617669b652be49128225e458b16090da1588b670e892baba93c87eb0` |
| `system_prompt_T2.txt` (readable copy of the Task 2 prompt) | `f491649720af420a7a6c5c626973fad1380df92fa110be203812e3f92b5bfbc7` |
| `manifest.json` (settings, file hashes, changes from v1, validation) | `42d588331619be8fe5ae9f6a3b6780a526a2f708f87d62dc03f42e7150efc37c` |

The prompt hashes used in the results files (`792a79896176` for Task 1, `f491649720af` for Task 2) are the first
12 characters of the two system prompt hashes above.

## What v2 is

v1 with one change, a minimum-length rule for TA/TR, in both prompts:

- After the 20-words rule in HOW TO RATE: the minimum is 150 words (Task 1) / 250 (Task 2). At 60% of the minimum or
  less (90 / 150 words or fewer) TA/TR can score no higher than Band 4. A shortfall within 10% of the minimum
  (135–149 / 225–249 words) alone is never a reason to lower TA/TR. In between there is no length rule: TA/TR is
  judged from the band criteria, as in v1. Length affects TA/TR only, never CC, LR or GRA; the 20-words rule is
  unchanged.
- At the end of TA/TR Band 4: "[LIMIT] The response is 90 (Task 1) / 150 (Task 2) words or fewer (60% of the
  minimum or less)."

Everything else is v1's: prompt H with the same 4 school examples per task, Claude Opus 5.5 (`claude-opus-5-5`) at
high effort, one grading per essay, sent in message format as the prototype page sends it, temperature not set.
Code: `src/writing/claude_cli_grader.py` (unchanged since v1). Claude Code **2.1.322** for every v2 result so far.

**Why:** on Batch 1, v1 had no minimum-length rule, so very short essays kept TA/TR 5 where the teacher gave 4, and
small shortfalls cost strong essays a band. The 60% and 10% lines were set by the owner and the teacher after seeing
Batch 1. Candidate A (no penalty anywhere above 60%) and candidate B (A2 plus a band-below check on CC, LR and GRA)
were tried and not chosen.

## Results it was chosen on (not an independent test)

- **Batch 1** (19 school essays; the set the change was designed on), run `batch1_v2-candidate-A2_20261120-1602`:
  QWK 0.91 / 0.89; SMD overall +0.15 (0.146) / +0.08; band groups 4.0–5.5 +0.46 / +0.46, 6.0–6.5 +0.40 / +0.40,
  7.0–7.5 +0.16 / +0.00, 8.0–9.0 −0.26 / −0.33; within half a band 89% / 84%; same overall band in both runs 79%.
  The pass mark was not met (band groups).
- **Original practice set** (54 essays, train + tune), run `claude_grading_20261120-1635`: QWK 0.68 / 0.68; within
  half a band 70% / 72%; average difference −0.40 / −0.42; same overall band 81% (v1 on the same Claude Code
  version: 83%); no model answer below 7.0.

## Independent test: Batch 2 (23 Nov 2026)

Batch 2 (19 school essays it had never seen), graded once with this frozen copy against the pass mark in
[writing-batch1.md](writing-batch1.md) (commit 124e838); details in [writing-batch2.md](writing-batch2.md). Run
`batch2_v2_20261123-1037`, Claude Code 2.1.322: QWK 0.86 / 0.87; SMD overall +0.06 / +0.08; band groups 4.0–5.5
+0.25 / +0.25, 6.0–6.5 +0.93 / +0.93 (2 essays: too small to judge, a reading added after the results),
7.0–7.5 +0.15 / +0.22, 8.0–9.0 −0.50 / −0.50; within half a band 74% / 79%; same overall band in both runs 84%; no
model answer below 7.0. **Pass mark not met** (band groups), with or without the 6.0–6.5 group. Release summary:
[writing-grader-v2-release-summary.md](writing-grader-v2-release-summary.md).

## Checking it is unchanged

```
python src/shared/check_frozen_grader.py                                   # every frozen grader (v1 and v2)
python src/shared/check_frozen_grader.py --name writing_grader_v2
python src/shared/check_frozen_grader.py --name writing_grader_v2 --prompt-file <the app's copy of the prompt file>
```
