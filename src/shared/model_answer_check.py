"""
Sanity check on examiner-written model answers ("prepared by an examiner as an example of a very good answer").
They have no band, are never used for training and are never in the scorecard (project brief). Each one is scored
like a candidate essay and flagged if any run gives an overall task band below FLAG_BELOW.

Input: one dict per model answer
    {"essay_id", "runs": [scores_run1, ...]}  # each {"TR_TA": int, "CC": int, "LR": int, "GRA": int} or None if it failed
"""
import numpy as np

from .scorecard import task_band

FLAG_BELOW = 7.0


def model_answer_check(answers):
    """Returns (summary, rows). The summary has no essay ids, so it can go in the results .json."""
    rows = []
    for a in answers:
        bands = [task_band(r) if r else None for r in a["runs"]]
        scored = [b for b in bands if b is not None]
        rows.append({"essay_id": a["essay_id"], "bands": bands,
                     "failed": len(scored) < len(bands), "flagged": any(b < FLAG_BELOW for b in scored)})
    scored = [b for r in rows for b in r["bands"] if b is not None]
    summary = {"n_answers": len(rows), "n_failed": sum(r["failed"] for r in rows), "flag_below": FLAG_BELOW,
               "n_flagged": sum(r["flagged"] for r in rows),
               "lowest_band": min(scored) if scored else None,
               "average_band": round(float(np.mean(scored)), 2) if scored else None}
    return summary, rows


def format_model_answer_check(summary, rows):
    """Plain-text version for the terminal, printed after the scorecard."""
    lines = ["Model answer check (examiner-written 'very good answers': no band, not in the scorecard)"]
    if not rows:
        lines.append("  No model answers in this set.")
        return "\n".join(lines)
    for r in rows:
        shown = " | ".join("failed" if b is None else str(b) for b in r["bands"])
        lines.append(f"  {r['essay_id']:<20} model {shown}" + (f"   <-- below {FLAG_BELOW}" if r["flagged"] else ""))
    lines.append(f"  Flagged (any run below {FLAG_BELOW}): {summary['n_flagged']} of {summary['n_answers']}"
                 f"   lowest {summary['lowest_band']}, average {summary['average_band']}"
                 + (f"   (failed: {summary['n_failed']})" if summary["n_failed"] else ""))
    return "\n".join(lines)
