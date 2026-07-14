#!/usr/bin/env python3
"""tui_eval_report.py — Phase 5-lite report generator: reads a JSONL run
file written by tui_eval_log.EvalLogger (via tui_eval_humaneval.py) and
emits, for EACH condition present (solo / combination) SEPARATELY: pass
rate, average time to solve, a per-problem breakdown, and which teacher
routes actually responded. Per EVAL_HARNESS_SPEC.md's own honesty rule
("if a benchmark can't run locally yet ... say so explicitly in the report
— never fabricate or estimate a score"), anything that errored is listed
explicitly and excluded from the pass rate, never silently folded into a
pass or fail count.

Usage:
  python -X utf8 tui_eval_report.py <path-to-run.jsonl>
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def load_records(path):
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return records


def _condition_section(cond, records):
    lines = [f"--- condition: {cond} ---"]
    ok = [r for r in records if r.get("passed") and not r.get("error")]
    failed = [r for r in records if not r.get("passed") and not r.get("error")]
    errored = [r for r in records if r.get("error")]

    lines.append("attempted: %d" % len(records))
    lines.append("passed:    %d" % len(ok))
    lines.append("failed:    %d (ran to completion, did not pass tests)" % len(failed))
    lines.append("errored:   %d (could NOT be attempted/completed — NOT counted as pass "
                 "or fail)" % len(errored))
    denom = len(ok) + len(failed)
    if denom:
        lines.append("pass rate over completed attempts: %d/%d (%.1f%%)"
                     % (len(ok), denom, 100.0 * len(ok) / denom))
    else:
        lines.append("pass rate: N/A — no attempt completed without error")

    total_time = sum(r.get("runtime_s", 0) or 0 for r in records)
    avg_time = total_time / len(records) if records else 0
    lines.append("average time to solve: %.1fs" % avg_time)

    # teacher-route responsiveness, only present for the combination condition
    adv_counts = Counter()
    for r in records:
        status = r.get("advisor_status")
        if isinstance(status, dict):
            for label, val in status.items():
                adv_counts[(label, val == "ok")] += 1
    if adv_counts:
        by_label = defaultdict(lambda: [0, 0])   # label -> [ok, total]
        for (label, was_ok), n in adv_counts.items():
            by_label[label][1] += n
            if was_ok:
                by_label[label][0] += n
        lines.append("teacher routes responded:")
        for label, (n_ok, n_total) in sorted(by_label.items()):
            lines.append("  %s: %d/%d calls succeeded" % (label, n_ok, n_total))

    if errored:
        lines.append("HONESTY NOTE: %d attempt(s) in this condition could not run — "
                     "excluded from the pass rate above, per "
                     "EVAL_HARNESS_SPEC.md's 'never fabricate or estimate a score' rule."
                     % len(errored))

    lines.append("per-problem breakdown:")
    for r in records:
        tid = r.get("task_id", "?")
        ep = r.get("entry_point", "?")
        rt = r.get("runtime_s", "?")
        if r.get("error"):
            mark = "ERROR"
        elif r.get("passed"):
            mark = "PASS "
        else:
            mark = "FAIL "
        detail = (" -- %s" % r["error"]) if r.get("error") else ""
        lines.append("  [%s] %-16s %-24s %6ss%s" % (mark, tid, ep, rt, detail))
    return "\n".join(lines)


def build_report(path):
    records = load_records(path)
    if not records:
        return "No records found in %s — nothing was run, or the file is empty/corrupt." % path

    dataset_ids = sorted({r.get("dataset_id", "?") for r in records})
    by_condition = defaultdict(list)
    for r in records:
        by_condition[r.get("condition", "solo")].append(r)

    header = [
        "=== Eval run report (from %s) ===" % path,
        "dataset(s): %s" % ", ".join(dataset_ids),
        "software version: %s" % records[0].get("software_version"),
        "hardware: %s" % records[0].get("hardware"),
        "random_seed: %r" % records[0].get("random_seed"),
        "",
    ]
    sections = [_condition_section(cond, recs) for cond, recs in sorted(by_condition.items())]
    return "\n".join(header) + "\n\n".join(sections)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run_jsonl")
    args = p.parse_args()
    print(build_report(Path(args.run_jsonl)))
