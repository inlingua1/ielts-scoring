"""
Compare one or more finished claude_cli_grader.py runs side by side on the same essays (a fair comparison).

  - Same essays: the candidate essays graded in every run, each run's grading next to the others.
  - Former Cambridge examples: the 6 essays that were examples in the cli-v1 run (so not graded there),
    shown separately for each run that graded them.
  - LR and GRA bands per grading for the essays the examiner gave 6.5-7.5 (printed only, not saved).
  - Scorecard per run (shared scorecard: accuracy per band, band 9.0 included), for all candidate essays the run
    graded (with --same-essays: only those graded in every run), then Cambridge and school essays separately;
    plus how many band 9 essays were graded 8 or above.
  - Model answer check for every run.

Per grading: exact, within half a band, off by 1 band or more, average difference, bias at 6.5 and above, QWK;
half-band essays graded flat (the examiner gave x.5, so the examiner's criterion bands differed, but all four of
the grading's criterion bands are the same); consistency (same 4 bands on both gradings) per run file; API-equivalent cost per grading (all its sessions, model
answers included, from the run's sessions log); recovered answers (JSON unreadable, bands taken from its start,
feedback missing; all sessions); how many essays the examiner put at each band.

Run from the project folder, with (.venv) active (oldest run first):
    python src/writing/compare_claude_runs.py "<DATA_DIR>/clean/claude_grading_<a>.xlsx" ["<DATA_DIR>/clean/claude_grading_<b>.xlsx" ...]
Writes results/claude_cli_compare_<date-time>.json (totals only: no essay text, no essay IDs).
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT
from claude_cli_grader import CAMBRIDGE_EXAMPLES
from compare_claude_grading import runs_of
from school_examples import graded_samples

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "shared" can be imported
from shared.model_answer_check import format_model_answer_check, model_answer_check  # noqa: E402
from shared.scorecard import _qwk, format_scorecard, scorecard, task_band  # noqa: E402
from shared.split import split_of  # noqa: E402

HIGH = 6.5  # "bias at 6.5 and above": essays the examiner gave 6.5 or more
FORMER_EXAMPLES = [e for t in CAMBRIDGE_EXAMPLES.values() for e in t]


def load(path):
    grades = pd.read_excel(path, sheet_name="grades")
    settings = dict(pd.read_excel(path, sheet_name="settings").values)
    n = int(settings["runs"])
    runs = {r.essay_id: runs_of(r._asdict(), n) for r in grades.itertuples()}
    kinds = dict(zip(grades.essay_id, grades.script_type))
    cost, recovered = [0.0] * n, [0] * n
    for line in Path(str(path).replace(".xlsx", "_sessions.jsonl")).read_text(encoding="utf-8").splitlines():
        s = json.loads(line)
        if "run" in s:
            cost[s["run"] - 1] += s.get("cost_usd") or 0
            recovered[s["run"] - 1] += bool(s.get("recovered"))
    return settings, n, runs, kinds, cost, recovered


def metrics(true, pred):
    true, pred = np.array(true), np.array(pred)
    d = pred - true
    high = true >= HIGH
    return {"n": len(d), "exact": int((d == 0).sum()), "within_half": int((np.abs(d) <= 0.5).sum()),
            "off_1_or_more": int((np.abs(d) >= 1).sum()), "average_difference": float(d.mean()),
            "n_high": int(high.sum()), "bias_high": float(d[high].mean()) if high.any() else None,
            "qwk": _qwk(list(true), list(pred))}


def consistency(runs, ids):
    done = [runs[e] for e in ids if all(runs[e])]
    return {"n": len(done), "same": sum(all(r == rs[0] for r in rs) for rs in done)}


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", help="claude_grading_<stamp>.xlsx files, oldest first")
    ap.add_argument("--same-essays", action="store_true",
                    help="scorecards on the essays graded in every run only (e.g. when a run left out its examples)")
    args = ap.parse_args()

    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx").assign(source="CAMBRIDGE")
    school = graded_samples(data)  # train + tune only
    df = pd.concat([df, school[["essay_id", "question_id", "overall_band", "source"]]]).set_index("essay_id")
    loaded = []
    for f in args.files:
        settings, n, runs, kinds, cost, recovered = load(f)
        unknown = [e for e in runs if e not in df.index]
        if unknown:
            sys.exit(f"{Path(f).name} has essays that are not in the train or tune data: {unknown}")
        test = [e for e in runs if split_of(df.loc[e, "question_id"]) == "test"]
        if test:
            sys.exit(f"{Path(f).name} has test-set essays, which must not be compared: {test}")
        loaded.append({"file": Path(f).name, "label": f"{settings['prompt_version']} {Path(f).stem[-13:]}",
                       "settings": settings, "n": n, "runs": runs, "kinds": kinds, "cost": cost, "recovered": recovered})

    cand = lambda kinds: {e for e, k in kinds.items() if k == "CANDIDATE"}
    same = sorted(set.intersection(*(cand(r["kinds"]) for r in loaded)))
    same = [e for e in same if all(all(r["runs"][e]) for r in loaded)]
    band = lambda e: float(df.loc[e, "overall_band"])
    half = [e for e in same if band(e) % 1 == 0.5]

    cols, table = [], {}
    for r in loaded:
        for i in range(r["n"]):
            col = f"{r['label']} run {i + 1}"
            cols.append(col)
            table[col] = metrics([band(e) for e in same], [task_band(r["runs"][e][i]) for e in same])
            table[col]["cost_usd"] = r["cost"][i]
            table[col]["recovered"] = r["recovered"][i]
            table[col]["half_band_flat"] = sum(len(set(r["runs"][e][i].values())) == 1 for e in half)
    cons = {r["label"]: consistency(r["runs"], same) for r in loaded}

    pct = lambda k, m: f"{m[k]} ({m[k] / m['n']:.0%})"
    sign = lambda x: "n/a" if x is None else f"{x:+.2f}"
    rows = [("Exact match", lambda m: pct("exact", m)),
            ("Within half a band", lambda m: pct("within_half", m)),
            ("Off by 1 band or more", lambda m: pct("off_1_or_more", m)),
            ("Average difference", lambda m: sign(m["average_difference"])),
            (f"Bias at {HIGH}+ (n={table[cols[0]]['n_high']})", lambda m: sign(m["bias_high"])),
            ("QWK", lambda m: "n/a" if m["qwk"] is None else f"{m['qwk']:.2f}"),
            (f"Half-band essays graded flat (of {len(half)})", lambda m: str(m["half_band_flat"])),
            ("Recovered answers (all sessions)", lambda m: str(m["recovered"])),
            ("Cost, all sessions (API-eq.)", lambda m: f"${m['cost_usd']:.2f}")]
    w = max(len(c) for c in cols) + 2
    print(f"=== Same {len(same)} essays graded in every run (+ = Claude higher than the examiner) ===")
    print(f"{'':<30}" + "".join(f"{c:>{w}}" for c in cols))
    for name, f in rows:
        print(f"{name:<30}" + "".join(f"{f(table[c]):>{w}}" for c in cols))
    per_band = pd.Series([band(e) for e in same]).apply(int).value_counts().sort_index()
    print("Essays per examiner band (whole band): " + ", ".join(f"{b}: {per_band.get(b, 0)}" for b in range(4, 10))
          + f"; below 4: {per_band[per_band.index < 4].sum()}")
    print("Consistency (same 4 bands on both runs):")
    for k, v in cons.items():
        print(f"  {k}: {v['same']} of {v['n']} ({v['same'] / v['n']:.0%})")

    top = [e for e in same if 6.5 <= band(e) <= 7.5]
    print(f"\n=== LR and GRA for the {len(top)} essays the examiner gave 6.5-7.5 (gradings: LR/GRA, overall) ===")
    print(f"{'':<26}{'examiner':>9}" + "".join(f"{r['label']:>{max(30, len(r['label']) + 2)}}" for r in loaded))
    for e in sorted(top, key=lambda e: (band(e), e)):
        cells = [" | ".join(f"{x['LR']}/{x['GRA']} {task_band(x)}" for x in r["runs"][e]) for r in loaded]
        print(f"{e:<26}{band(e):>9}" + "".join(f"{c:>{max(30, len(r['label']) + 2)}}" for c, r in zip(cells, loaded)))
    for r in loaded:
        avg = {c: np.mean([x[c] for e in top for x in r["runs"][e]]) for c in ("LR", "GRA")}
        print(f"  {r['label']}: average LR {avg['LR']:.2f}, GRA {avg['GRA']:.2f}")

    former_out = {}
    for r in loaded:
        former = [e for e in FORMER_EXAMPLES if e in r["runs"]]
        if not former:
            continue
        print(f"\n=== Former Cambridge example essays graded in {r['label']} ===")
        for e in former:
            bands = [task_band(x) if x else None for x in r["runs"][e]]
            print(f"  {e:<20} examiner {band(e)}   Claude " + " | ".join(str(b) for b in bands))
        done = [e for e in former if all(r["runs"][e])]
        per_run = [metrics([band(e) for e in done], [task_band(r["runs"][e][i]) for e in done]) for i in range(r["n"])]
        for i, m in enumerate(per_run, start=1):
            print(f"  Run {i}: exact {m['exact']}, within half a band {m['within_half']}, 1+ off {m['off_1_or_more']} "
                  f"of {m['n']}; average difference {sign(m['average_difference'])}")
        c = consistency(r["runs"], former)
        print(f"  Consistency: {c['same']} of {c['n']}")
        former_out[r["label"]] = {"n": len(former), "per_run": per_run, "consistency": c}

    cards = {}
    for r in loaded:
        graded_ids = same if args.same_essays else sorted(cand(r["kinds"]))
        cards[r["label"]] = {}
        for group, src in (("all", None), ("cambridge", "CAMBRIDGE"), ("school", "SCHOOL")):
            ids = [e for e in graded_ids if src is None or df.loc[e, "source"] == src]
            if not ids:
                continue
            card = scorecard([{"essay_id": e, "examiner_band": band(e), "runs": r["runs"][e]} for e in ids])
            nines = [e for e in ids if band(e) == 9.0 and all(r["runs"][e])]
            card["band_9_graded_8_or_above"] = {"n": len(nines), "per_run": [
                sum(task_band(r["runs"][e][i]) >= 8.0 for e in nines) for i in range(r["n"])]}
            cards[r["label"]][group] = card
            print(f"\n=== Scorecard {r['label']}: {group} candidate essays ({len(ids)}) ===")
            print(format_scorecard(card))
            if nines:
                print(f"Band 9 essays graded 8 or above (of {len(nines)}): "
                      + " | ".join(f"run {i + 1}: {k}" for i, k in enumerate(card["band_9_graded_8_or_above"]["per_run"])))
                for e in nines:
                    print(f"  {e:<24} examiner 9.0   Claude "
                          + " | ".join(str(task_band(x)) for x in r["runs"][e]))

    checks = {}
    for r in loaded:
        models = [{"essay_id": e, "runs": r["runs"][e]} for e, k in r["kinds"].items() if k == "MODEL_ANSWER"]
        checks[r["label"]], check_rows = model_answer_check(models)
        print(f"\n=== {r['label']} ===\n" + format_model_answer_check(checks[r["label"]], check_rows))

    out = ROOT / "results" / f"claude_cli_compare_{datetime.now().strftime('%Y%m%d-%H%M')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"runs": [{"file": r["file"], "label": r["label"], "settings": r["settings"]}
                                        for r in loaded],
                               "same_essays": {"n": len(same), "per_run": table, "consistency": cons},
                               "former_cambridge_examples": former_out,
                               "scorecards": cards,
                               "model_answer_check": checks}, indent=2, default=str))
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
