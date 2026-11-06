"""
Experiment B (median of 3), from three claude_cli_grader.py runs with the identical setup (2 gradings each), the
first being the H baseline run. No new gradings here: this only reads the finished runs.

Two independent medians of 3 per essay, each taking one grading from every run file:
    median A = grading 1 of files 1, 2 and 3
    median B = grading 2 of files 1, 2 and 3
Each criterion band is the median of its 3 gradings (the middle value, so still a whole band); the overall band
follows from the four criteria as usual. An essay with a failed grading among its 3 has no median.

Reports, next to H's single gradings (file 1, gradings 1 and 2):
  - the shared scorecard for medians A and B: all, Cambridge and school candidate essays, accuracy per band;
  - consistency (same 4 bands; same overall band): median A vs B, against H grading 1 vs 2, and the average over
    all 15 pairs of the 6 single gradings;
  - cost per essay for the app: the average cost of one grading of a candidate essay (from the sessions logs), and
    3 times that for a median of 3;
  - the model answer check for the medians.
Exits if the run files differ in model, effort, prompts, examples or format.

Run from the project folder, with (.venv) active (H run first):
    python src/writing/median_of_3.py "<DATA_DIR>/clean/claude_grading_20261103-1015.xlsx" "<new run 1>.xlsx" "<new run 2>.xlsx"
Writes results/median_of_3_<date-time>.json (totals only: no essay text, no essay IDs).
"""
import argparse
import itertools
import json
import os
import statistics
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT
from compare_claude_runs import load
from school_examples import graded_samples

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.model_answer_check import format_model_answer_check, model_answer_check  # noqa: E402
from shared.scorecard import CRITERIA, format_scorecard, scorecard, task_band  # noqa: E402

SAME_SETUP = ("model", "effort", "prompt_version", "prompt_sha256", "examples_set", "prompt_file", "message_format",
              "with_school", "runs")


def median_bands(gradings):
    """Criterion-by-criterion median of 3 gradings, or None if one is missing."""
    if not all(gradings):
        return None
    return {c: int(statistics.median(g[c] for g in gradings)) for c in CRITERIA}


def agreement(pairs):
    """(same 4 bands, same overall band, pairs compared) over (bands, bands) pairs where both exist."""
    done = [(a, b) for a, b in pairs if a and b]
    return (sum(a == b for a, b in done), sum(task_band(a) == task_band(b) for a, b in done), len(done))


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs=3, help="the H run first, then the two new runs (claude_grading_<stamp>.xlsx)")
    args = ap.parse_args()

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx").assign(source="CAMBRIDGE")
    school = graded_samples(data)  # train + tune only
    df = pd.concat([df, school[["essay_id", "question_id", "overall_band", "source"]]]).set_index("essay_id")

    loaded = [dict(zip(("settings", "n", "runs", "kinds", "cost", "recovered"), load(f)), file=Path(f).name)
              for f in args.files]
    for r in loaded[1:]:
        diff = [k for k in SAME_SETUP if str(r["settings"].get(k)) != str(loaded[0]["settings"].get(k))]
        if diff:
            sys.exit(f"{r['file']} differs from {loaded[0]['file']} in: {', '.join(diff)}")
    if any(r["n"] != 2 for r in loaded):
        sys.exit("Each run file must hold 2 gradings per essay.")
    ids = sorted(set.intersection(*({e for e in r["runs"]} for r in loaded)))
    cand = [e for e in ids if loaded[0]["kinds"][e] == "CANDIDATE"]
    models = [e for e in ids if loaded[0]["kinds"][e] == "MODEL_ANSWER"]

    six = {e: [r["runs"][e][i] for r in loaded for i in range(2)] for e in ids}  # file 1 g1, g2, file 2 g1, g2, ...
    med = {e: [median_bands(six[e][0::2]), median_bands(six[e][1::2])] for e in ids}  # A: gradings 1, B: gradings 2
    single = {e: six[e][:2] for e in ids}  # H's own two gradings

    band = lambda e: float(df.loc[e, "overall_band"])
    cards = {}
    for name, runs in (("H single gradings", single), ("Median of 3 (A, B)", med)):
        cards[name] = {}
        for group, src in (("all", None), ("cambridge", "CAMBRIDGE"), ("school", "SCHOOL")):
            group_ids = [e for e in cand if src is None or df.loc[e, "source"] == src]
            card = scorecard([{"essay_id": e, "examiner_band": band(e), "runs": runs[e]} for e in group_ids])
            cards[name][group] = card
            print(f"\n=== {name}: {group} candidate essays ({len(group_ids)}) ===")
            print(format_scorecard(card))

    h_pair = agreement([tuple(single[e]) for e in cand])
    m_pair = agreement([tuple(med[e]) for e in cand])
    all_pairs = [agreement([(six[e][i], six[e][j]) for e in cand]) for i, j in itertools.combinations(range(6), 2)]
    pairs_avg = tuple(float(np.mean([p[k] for p in all_pairs])) for k in range(3))
    print(f"\n=== Consistency, {len(cand)} candidate essays (same 4 bands | same overall band) ===")
    print(f"  H grading 1 vs grading 2:          {h_pair[0]} | {h_pair[1]} of {h_pair[2]}")
    print(f"  Median A vs median B:              {m_pair[0]} | {m_pair[1]} of {m_pair[2]}")
    print(f"  Any 2 single gradings (15 pairs):  {pairs_avg[0]:.1f} | {pairs_avg[1]:.1f} of {pairs_avg[2]:.0f} on average")

    costs = []
    for r, f in zip(loaded, args.files):
        for line in Path(str(f).replace(".xlsx", "_sessions.jsonl")).read_text(encoding="utf-8").splitlines():
            s = json.loads(line)
            if "run" in s and r["kinds"].get(s["essay_id"]) == "CANDIDATE":
                costs.append(s.get("cost_usd") or 0)
    per_grading = float(np.mean(costs))
    print(f"\n=== Cost per essay for the app (API-equivalent, from {len(costs)} candidate gradings) ===")
    print(f"  One grading: ${per_grading:.3f}   median of 3: ${3 * per_grading:.3f}")

    check, check_rows = model_answer_check([{"essay_id": e, "runs": med[e]} for e in models])
    print("\n=== Median of 3 (A, B) ===\n" + format_model_answer_check(check, check_rows))

    out = ROOT / "results" / f"median_of_3_{datetime.now().strftime('%Y%m%d-%H%M')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({
        "runs": [{"file": r["file"], "settings": r["settings"]} for r in loaded],
        "medians": "A = grading 1 of each file, B = grading 2 of each file; criterion-by-criterion median of 3",
        "scorecards": cards,
        "consistency": {"h_single": dict(zip(("same_4", "same_overall", "n"), h_pair)),
                        "medians": dict(zip(("same_4", "same_overall", "n"), m_pair)),
                        "single_pairs_average": dict(zip(("same_4", "same_overall", "n"), pairs_avg))},
        "cost_per_essay_usd": {"one_grading": per_grading, "median_of_3": 3 * per_grading,
                               "candidate_gradings_counted": len(costs)},
        "model_answer_check_medians": check}, indent=2, default=str))
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
