#!/usr/bin/env python3
"""resume_humaneval.py — sibling driver, NOT an edit of tui_eval_humaneval.py.

Purpose: the full 164-problem `python -X utf8 tui_eval_humaneval.py --limit 164
--mode both` run was killed unexpectedly partway through (external kill of the
python process, not a crash inside the harness, not initiated by this script or
by the harness's own logic — confirmed via zero internal errors logged up to
the point of death). tui_eval_humaneval.py has no resume/checkpoint feature of
its own (see its run(), which always samples/iterates fresh), so this sibling
script reuses its exact functions (_attempt_one, DATASET_ID, PAID_TEACHER_ROUTES
via import) and:
  1. Reads the existing JSONL log to find which (dataset_index, condition)
     pairs are already done.
  2. Iterates the SAME 164 indices in the SAME order the original run used
     (list(range(total)) when limit>=total, per tui_eval_humaneval.run()).
  3. Skips already-done pairs; runs _attempt_one() for everything remaining,
     using the identical grading path (code_exec_verifier.run_ok(), same
     prompts, same synthesis logic — imported directly, not reimplemented).
  4. APPENDS to the SAME existing JSONL file (EvalLogger writes with mode "a"),
     so the full 164-problem run stays one continuous, honest record instead
     of being split across files or restarted from scratch.

Never touches code_exec_verifier.py, never touches the remote v7 server
process, never changes networking/firewall config beyond what the original
run already required (the local SSH tunnel to reach v7).
"""
import sys, json, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "05_brain" / "verifier"))
sys.path.insert(0, str(HERE))

import code_exec_verifier   # noqa: E402  (LOCKED — import only, never edited)
import tui_council          # noqa: E402
import tui_eval_log         # noqa: E402
import tui_eval_humaneval as H  # noqa: E402  (reuse its exact logic, no reimplementation)

EXISTING_LOG = ROOT / "04_logs" / "eval_runs" / "humaneval_both-20260714-004416.jsonl"


def already_done(path):
    done = set()
    if not path.is_file():
        return done
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            done.add((r["dataset_index"], r["condition"]))
    return done


def main():
    from datasets import load_dataset
    ds = load_dataset(H.DATASET_ID, split="test")
    total = len(ds)
    indices = list(range(total))
    conditions = ["solo", "combination"]

    done = already_done(EXISTING_LOG)
    print("resume driver: found %d already-logged attempts in %s" % (len(done), EXISTING_LOG))

    logger = tui_eval_log.EvalLogger("humaneval_both", out_dir=str(EXISTING_LOG.parent))
    logger.path = EXISTING_LOG   # APPEND to the same run file, not a new one

    remaining_total = sum(1 for idx in indices for c in conditions if (idx, c) not in done)
    print("remaining attempts to run: %d\n" % remaining_total)

    n_done_so_far = len(done)
    for idx in indices:
        row = ds[idx]
        for cond in conditions:
            if (idx, cond) in done:
                continue
            r = H._attempt_one(row, cond)
            logger.log_task(
                prompt=r["prompt"], retrieved_evidence="", intermediate_reasoning=None,
                final_answer=r["completion"], runtime_s=r["runtime_s"],
                tool_calls=[{"name": "v7_%s_completion" % cond,
                            "args": {"model": tui_council.OWN_BRAIN_MODEL, "task_id": r["task_id"],
                                    "advisor_status": r["advisor_status"]},
                            "result": ("error: %s" % r["error"]) if r["error"]
                                      else ("%d chars" % len(r["completion"]))}],
                extra={"task_id": r["task_id"], "entry_point": r["entry_point"],
                      "dataset_id": H.DATASET_ID, "dataset_index": idx, "condition": cond,
                      "passed": r["passed"], "error": r["error"],
                      "advisor_status": r["advisor_status"]})
            n_done_so_far += 1
            status = "PASS" if r["passed"] else ("ERROR" if r["error"] else "FAIL")
            adv = (" advisors=%s" % r["advisor_status"]) if r["advisor_status"] else ""
            print("[resume %d/%d total] %-8s %-14s %-24s %-6s (%.1fs)%s%s" % (
                n_done_so_far, total * 2, cond, r["task_id"], r["entry_point"], status,
                r["runtime_s"], (" -- %s" % r["error"]) if r["error"] else "", adv))

    print("\nresume driver done. Full log now at:", EXISTING_LOG)


if __name__ == "__main__":
    main()
