"""
The scorecard every scoring run reports (CLAUDE.md: Scoring runs):
consistency, within half a band, exact match, QWK, average bias, per band, per criterion, number of essays.

Input: one dict per essay
    {"essay_id", "examiner_band",            # the examiner's task band, e.g. 6.5
     "examiner_criteria": dict or None,      # {"TR_TA": 6, ...} once criterion labels exist
     "runs": [scores_run1, scores_run2, ...]}  # each {"TR_TA": int, "CC": int, "LR": int, "GRA": int} or None if it failed
"""
import math

import numpy as np
from sklearn.metrics import cohen_kappa_score

CRITERIA = ["TR_TA", "CC", "LR", "GRA"]


def task_band(scores):
    """Average of the four criteria, rounded to the nearest half band (x.25 -> x.5, x.75 -> next whole band).
    This is the IELTS overall-band rule; the Writing task rounding rule is still TO CONFIRM with teachers."""
    mean = sum(scores[c] for c in CRITERIA) / 4
    return math.floor(mean * 2 + 0.5) / 2


def _qwk(true, pred):
    """Quadratic weighted kappa on half bands (6.5 -> 13 so every half band is its own category)."""
    t, p = [round(x * 2) for x in true], [round(x * 2) for x in pred]
    if len(set(t) | set(p)) < 2:
        return None
    return float(cohen_kappa_score(t, p, weights="quadratic"))


def _accuracy(true, pred):
    diff = np.array(pred) - np.array(true)
    return {
        "within_half_band": float(np.mean(np.abs(diff) <= 0.5)),
        "exact_match": float(np.mean(diff == 0)),
        "qwk": _qwk(true, pred),
        "average_bias": float(np.mean(diff)),  # + = model too generous, - = too harsh
    }


def scorecard(essays):
    n_runs = max(len(e["runs"]) for e in essays)
    complete = [e for e in essays if len(e["runs"]) == n_runs and all(r is not None for r in e["runs"])]
    card = {"n_essays": len(complete), "n_failed": len(essays) - len(complete), "n_runs": n_runs}
    if not complete:
        return card

    # Consistency: same four bands on every run
    if n_runs > 1:
        card["consistency"] = float(np.mean([all(r == e["runs"][0] for r in e["runs"]) for e in complete]))
        card["consistency_per_criterion"] = {
            c: float(np.mean([len({r[c] for r in e["runs"]}) == 1 for e in complete])) for c in CRITERIA}

    # Accuracy against the examiner's task band, for each run
    true = [e["examiner_band"] for e in complete]
    card["runs"] = []
    for i in range(n_runs):
        pred = [task_band(e["runs"][i]) for e in complete]
        run = _accuracy(true, pred)
        run["per_band"] = {}
        for band in sorted(set(true)):
            idx = [k for k, t in enumerate(true) if t == band]
            sub = _accuracy([true[k] for k in idx], [pred[k] for k in idx])
            run["per_band"][str(band)] = {"n": len(idx), "within_half_band": sub["within_half_band"],
                                          "average_bias": sub["average_bias"]}
        labelled = [e for e in complete if e.get("examiner_criteria")]
        if labelled:
            run["per_criterion"] = {
                c: {"n": len(labelled), **_accuracy([e["examiner_criteria"][c] for e in labelled],
                                                    [e["runs"][i][c] for e in labelled])} for c in CRITERIA}
        else:
            run["per_criterion"] = "not available: no criterion labels yet"
        card["runs"].append(run)
    return card


def format_scorecard(card):
    """Plain-text version for the terminal."""
    pct = lambda x: "n/a" if x is None else f"{x:.0%}"
    num = lambda x: "n/a" if x is None else f"{x:+.2f}" if isinstance(x, float) else str(x)
    lines = [f"Essays scored: {card['n_essays']}  (failed: {card['n_failed']}, runs: {card['n_runs']})"]
    if "consistency" in card:
        per = ", ".join(f"{c} {pct(v)}" for c, v in card["consistency_per_criterion"].items())
        lines.append(f"Consistency (same 4 bands on every run): {pct(card['consistency'])}   [{per}]")
    for i, run in enumerate(card.get("runs", []), start=1):
        lines.append(f"\nRun {i}")
        lines.append(f"  Within half a band: {pct(run['within_half_band'])}")
        lines.append(f"  Exact match:        {pct(run['exact_match'])}")
        qwk = "n/a" if run["qwk"] is None else f"{run['qwk']:.2f}"
        lines.append(f"  QWK:                {qwk}")
        lines.append(f"  Average bias:       {num(run['average_bias'])} bands (+ = too generous)")
        lines.append("  Per band:  " + "; ".join(
            f"{b}: n={v['n']}, within {pct(v['within_half_band'])}, bias {num(v['average_bias'])}"
            for b, v in run["per_band"].items()))
        pc = run["per_criterion"]
        lines.append("  Per criterion: " + (pc if isinstance(pc, str) else "; ".join(
            f"{c}: within {pct(v['within_half_band'])}" for c, v in pc.items())))
    return "\n".join(lines)
