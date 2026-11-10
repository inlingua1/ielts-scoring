# Writing grader v1 (frozen 10 Nov 2026)

An exact copy of the final Writing grader (see "Final Writing grader" in [experiments.md](experiments.md)), kept so
that its results always describe exactly what is in use.

**Rule: never edit it.** Any change, however small (prompt wording, examples, model, effort, how the message is
sent), becomes **Writing grader v2**, saved in its own folder and tested again before use. The results below belong
to v1 only.

## Where it lives

`DATA_DIR/frozen/writing_grader_v1/` (outside the repository, because the examples are student essays):

| File | SHA-256 |
|---|---|
| `prototype_grader_prompt.json` (the prompt file the grader runs from) | `eccc93bff964b480cfc8b175d936937b019165c46a7968ead593c1edd0c0feb9` |
| `system_prompt_T1_ACADEMIC.txt` (readable copy of the Task 1 prompt) | `f83ce63c9f6112834631d887f067f5c79fbfce4d75619cd5f6206e55905734e1` |
| `system_prompt_T2.txt` (readable copy of the Task 2 prompt) | `c7526b3ebe638e629f4d9064fdbeca1776c7d7a11972514645d9a23633d055b4` |
| `examples/T1_band4.5_01.txt` | `9b472b6dc56fe1e616aa26de3e6cb8e5eae4c5d45360501aa260bb1caf4c393e` |
| `examples/T1_band5.5_01.txt` | `c9dfa4a7848253abd100e0943b8c9ba64f5369b2a5b696d8de566db1163be8d6` |
| `examples/T1_band7.0_01.txt` | `f6d319b9d910be794ad185cebe46ff4083aded976392e8a066172628087a82bf` |
| `examples/T1_band8.0_01.txt` | `c1869aff8cd8c1bc26d7aeeb9e36e56079b65ebce588af8aae547bf970fcddc0` |
| `examples/T2_band4.0_01.txt` | `0c863dcd7fd7707efa60ce37dbfd2a9da12ac6945d30360f9a5574482d2b6789` |
| `examples/T2_band5.5_01.txt` | `ea2da36d4edb1b71fc49eb078e8b8f4cd2e565069392e6bebc119275332475d9` |
| `examples/T2_band7.0_01.txt` | `4947bbcb954eec795808153aaa1f34627d62da18148748058c91add8871f7ff3` |
| `examples/T2_band8.0_01.txt` | `c6ed00abd23da402e8cccab21ddf7d3cf31d2c17339525dcdff48919a839481a` |
| `manifest.json` (settings, file hashes, validation) | `c42f4f92ac7132b836e9775fe0b0f03c426b2ccccf663fb2def999cb736d1885` |

The prompt hashes used in the results files (`f83ce63c9f61` for Task 1, `c7526b3ebe63` for Task 2) are the first 12
characters of the two system prompt hashes above.

## What v1 is

- Prompt H (proto-v3-H), with the 4 school (teacher-marked) examples per task inside the prompts.
- Claude Opus 5.5 (`claude-opus-5-5`) at high effort, one grading per essay, sent in message format as the
  prototype page sends it. Code: `src/writing/claude_cli_grader.py` at commit `60f8b60`.
- Temperature is not set: Claude Code has no temperature option, so the model's default is used.
- Claude Code 2.1.318 for the test-set run (2.1.314, 2.1.317 and 2.1.318 for the three practice runs).

## Results it was validated with

- **Test set** (run once, 6 Nov 2026, each essay graded twice): 8 of 10 within half a band on both gradings.
  Run `claude_grading_20261106-1423`, summary `results/test_set_check_20261106-1428.json`.
- **Practice set** (54 essays, train + tune):
  - about 81–83% of Cambridge essays within half a band. Run `claude_grading_20261103-1015`, summary
    `results/claude_cli_compare_20261103-1035.json`;
  - same four criterion scores when graded twice: 37 of 54 (about 2 in 3; the scorecard's "consistency"). Same run
    and summary;
  - same overall band when graded twice: about 5 in 6 (45.3 of 54, averaged over all pairs of 6 gradings per essay
    from 3 runs with the v1 setup: `claude_grading_20261103-1015`, `claude_grading_20261105-2033` and
    `claude_grading_20261106-0931`). Summary `results/median_of_3_20261106-0952.json`.

## Checking it is unchanged

```
python src/shared/check_frozen_grader.py
python src/shared/check_frozen_grader.py --prompt-file <the app's copy of prototype_grader_prompt.json>
```

The first checks every file in the frozen folder against the manifest. The second also checks that another copy of
the prompt file (for example the one built into the app) is identical to v1.
