#!/usr/bin/env python3
"""tui_eval_humaneval.py — Phase 2 (HumanEval), per EVAL_HARNESS_SPEC.md's
build order: "HumanEval or MBPP are smallest/easiest to wire locally...
prove the full loop on it before adding the rest."

Uses the VERIFIED dataset id from the spec's own "VERIFIED DATASET SOURCES"
section: `load_dataset('openai/openai_humaneval', split='test')` — NOT the
wrong guessed id ('Sofron/Sofron_humaneval') the live TUI session used
earlier, which does not exist on the Hub.

Two conditions, both real, both graded the same way:
  --mode solo         Sofron's own v7 weights alone, no teacher call.
  --mode combination  GLM-5.2 + DeepSeek (paid routes only — same as
                      benchmark-live.md's already-tested pattern; the free
                      nemotron/qwen routes are skipped, they were rate-
                      limited last checked) gathered in PARALLEL as advisory
                      candidates, then v7 synthesizes its own final answer
                      from them (same shape as tui_council.SYNTHESIS_PROMPT
                      / council_reason, just restricted to paid advisors and
                      run directly rather than through council() so the free
                      routes are never attempted first).
  --mode both         runs solo AND combination on the SAME sampled problems
                      (one shared sample), for a real side-by-side.

Every attempt (either condition) is graded with the REAL
`code_exec_verifier.run_ok()` oracle (LOCKED — import only, never edited)
using HumanEval's own official protocol: execute
`completion + test_field + "\\ncheck(entry_point)"` and check it exits 0.
Never self-graded, never eyeballed. Every attempt is logged through
tui_eval_log.EvalLogger (the Phase 1 reproducibility spine) as one JSONL
record, tagged with its condition.

Must run from a script located under 13_tui/ (this file) — verified
empirically (2026-07-13) that Python resolves sys.path[0] to the SCRIPT's
own directory, not the process cwd, so this is safe even when invoked via
run_shell with cwd=project-root, despite the shadow `datasets/` folder that
sits at the project root (see EVAL_HARNESS_SPEC.md's own warning about it).

This is a REAL, public benchmark (HumanEval has an official grader and a
public leaderboard) — NOT the same thing as the `benchmark-live` skill's
internal solo-vs-combination A/B check (that one uses internal,
never-public data and must never be called a benchmark). This script's
numbers ARE a real benchmark result, on a real subset of a real public set.
Always state exactly how many of the 164 problems were actually attempted.

Usage:
  python -X utf8 tui_eval_humaneval.py [--limit N] [--seed S] [--mode solo|combination|both]
  --limit: how many problems to actually attempt (default 10; the full set
           is 164 — a real run against all of them is expensive, one or more
           real network round-trips per problem, so a real SUBSET is the
           honest default; say so explicitly in any report, never imply a
           subset run is a full-set score).
  --seed:  fix the sample for reproducing one specific prior run; omit for
           a genuinely fresh random subset each invocation.
"""
import argparse
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "05_brain" / "verifier"))   # LOCKED module dir, import only
sys.path.insert(0, str(HERE))

import code_exec_verifier   # noqa: E402  (LOCKED — read-only import, never edit)
import tui_council          # noqa: E402
import tui_eval_log         # noqa: E402

DATASET_ID = "openai/openai_humaneval"   # the VERIFIED id from EVAL_HARNESS_SPEC.md

# paid-only teacher routes for the combination condition (same routes/keys
# tui_council.py already defines — reused directly, NOT via council()/
# council_reason(), so the free nemotron/qwen routes are never attempted)
PAID_TEACHER_ROUTES = [
    (tui_council.NV_URL, tui_council.NV_KEY, tui_council.GLM_MODEL, "glm-5.2"),
    (tui_council.DS_URL, tui_council.DS_KEY, "deepseek-chat", "deepseek"),
]

COMPLETE_PROMPT = """Complete the following Python function. Return ONLY the
complete function code (including its signature and docstring), no
explanation, no markdown fences, no extra text before or after the code.

{prompt}"""

SYNTH_PROMPT = """You are Sofron, synthesizing a final answer to a coding
problem. Advisory experts were asked the SAME problem below; they are
ADVISORY ONLY — use your own expertise as the foundation, borrow anything
useful, ignore anything wrong, never lower your own quality to match them.
If an expert is absent, ignore that slot.

PROBLEM:
{prompt}

EXPERT GLM-5.2 ADVISORY ATTEMPT:
{cand_glm}

EXPERT DEEPSEEK ADVISORY ATTEMPT:
{cand_deepseek}

Write your own best COMPLETE function (signature + docstring + body).
Return ONLY the code, no explanation, no markdown fences."""


def solve_solo(prompt_text: str):
    """SOLO condition: Sofron's own v7 weights, no teacher call at all.
    Returns (completion_text, elapsed_seconds, error_or_None)."""
    t0 = time.time()
    try:
        out = tui_council._post(
            tui_council.OWN_BRAIN_URL, "none", tui_council.OWN_BRAIN_MODEL,
            [{"role": "user", "content": COMPLETE_PROMPT.format(prompt=prompt_text)}],
            max_tokens=800, temperature=0.2, timeout=120)
        return out, time.time() - t0, None
    except Exception as e:
        return "", time.time() - t0, "%s: %s" % (type(e).__name__, e)


def _gather_paid_advisors(prompt_text: str, timeout=45):
    """GLM-5.2 + DeepSeek in parallel, paid routes ONLY. Returns
    {label: completion_text} for whichever responded; a route that's
    unreachable/rate-limited is simply absent from the dict (reported by
    the caller, never silently treated as a pass or fail)."""
    msgs = [{"role": "user", "content": COMPLETE_PROMPT.format(prompt=prompt_text)}]
    out, errs = {}, {}
    with ThreadPoolExecutor(max_workers=len(PAID_TEACHER_ROUTES)) as ex:
        futs = {}
        for url, key, model, label in PAID_TEACHER_ROUTES:
            if not key:
                errs[label] = "no API key configured"
                continue
            futs[ex.submit(tui_council._post, url, key, model, msgs, 800, 0.2, timeout)] = label
        for fut in as_completed(futs, timeout=timeout + 5):
            label = futs[fut]
            try:
                out[label] = fut.result()
            except Exception as e:
                errs[label] = "%s: %s" % (type(e).__name__, e)
    return out, errs


def solve_combination(prompt_text: str):
    """COMBINATION condition: GLM-5.2 + DeepSeek gathered in parallel as
    advisors (paid routes only), then v7 synthesizes its own final answer.
    Returns (completion_text, elapsed_seconds, error_or_None, advisor_status)
    where advisor_status = {"glm-5.2": "ok"|"<error>", "deepseek": ...}."""
    t0 = time.time()
    candidates, errs = _gather_paid_advisors(prompt_text)
    advisor_status = {}
    for _, _, _, label in PAID_TEACHER_ROUTES:
        advisor_status[label] = "ok" if label in candidates else errs.get(label, "no response")

    synth = SYNTH_PROMPT.format(
        prompt=prompt_text,
        cand_glm=candidates.get("glm-5.2", "(not available: %s)" % errs.get("glm-5.2", "?")),
        cand_deepseek=candidates.get("deepseek", "(not available: %s)" % errs.get("deepseek", "?")))
    try:
        out = tui_council._post(
            tui_council.OWN_BRAIN_URL, "none", tui_council.OWN_BRAIN_MODEL,
            [{"role": "user", "content": synth}], max_tokens=800, temperature=0.2, timeout=120)
        return out, time.time() - t0, None, advisor_status
    except Exception as e:
        return "", time.time() - t0, "%s: %s" % (type(e).__name__, e), advisor_status


def _attempt_one(row, condition):
    task_id, entry_point = row["task_id"], row["entry_point"]
    prompt_text, test_code = row["prompt"], row["test"]
    full_tests = test_code + "\ncheck(%s)\n" % entry_point

    advisor_status = None
    if condition == "solo":
        completion, secs, err = solve_solo(prompt_text)
    else:
        completion, secs, err, advisor_status = solve_combination(prompt_text)
    passed = False if err else code_exec_verifier.run_ok(completion, full_tests, timeout=8)
    return {"task_id": task_id, "entry_point": entry_point, "prompt": prompt_text,
           "completion": completion, "runtime_s": round(secs, 2), "error": err,
           "passed": passed, "advisor_status": advisor_status}


def run(limit=10, seed=None, out_dir=None, mode="solo"):
    from datasets import load_dataset   # real HF datasets pkg; see module docstring re: shadowing
    ds = load_dataset(DATASET_ID, split="test")
    total = len(ds)

    rng = random.Random(seed)   # seed=None -> Random() seeds from urandom/time: genuinely fresh
    indices = rng.sample(range(total), limit) if limit < total else list(range(total))

    conditions = ["solo", "combination"] if mode == "both" else [mode]
    logger = tui_eval_log.EvalLogger("humaneval_" + mode, out_dir=out_dir, random_seed=seed)
    all_results = {c: [] for c in conditions}

    print("HumanEval run: dataset=%s (real, %d problems total), attempting %d, "
         "mode=%s, seed=%r" % (DATASET_ID, total, len(indices), mode, seed))
    print("log file: %s\n" % logger.path)

    for n, idx in enumerate(indices, 1):
        row = ds[idx]
        for cond in conditions:
            r = _attempt_one(row, cond)
            logger.log_task(
                prompt=r["prompt"], retrieved_evidence="", intermediate_reasoning=None,
                final_answer=r["completion"], runtime_s=r["runtime_s"],
                tool_calls=[{"name": "v7_%s_completion" % cond,
                            "args": {"model": tui_council.OWN_BRAIN_MODEL, "task_id": r["task_id"],
                                    "advisor_status": r["advisor_status"]},
                            "result": ("error: %s" % r["error"]) if r["error"]
                                      else ("%d chars" % len(r["completion"]))}],
                extra={"task_id": r["task_id"], "entry_point": r["entry_point"],
                      "dataset_id": DATASET_ID, "dataset_index": idx, "condition": cond,
                      "passed": r["passed"], "error": r["error"],
                      "advisor_status": r["advisor_status"]})
            all_results[cond].append(r)
            status = "PASS" if r["passed"] else ("ERROR" if r["error"] else "FAIL")
            adv = (" advisors=%s" % r["advisor_status"]) if r["advisor_status"] else ""
            print("[%d/%d] %-8s %-14s %-24s %-6s (%.1fs)%s%s" % (
                n, len(indices), cond, r["task_id"], r["entry_point"], status,
                r["runtime_s"], (" -- %s" % r["error"]) if r["error"] else "", adv))

    print()
    for cond in conditions:
        results = all_results[cond]
        n_pass = sum(1 for r in results if r["passed"])
        n_err = sum(1 for r in results if r["error"])
        print("=== %s: %d/%d passed (%d attempted of %d total in %s; %d errored) ==="
             % (cond.upper(), n_pass, len(results), len(results), total, DATASET_ID, n_err))
    print("This is a real subset run, NOT the full 164-problem set — say so explicitly "
         "in any report of these numbers.")
    return all_results, logger.path


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--mode", choices=["solo", "combination", "both"], default="solo")
    p.add_argument("--out-dir", default=None)
    args = p.parse_args()
    run(limit=args.limit, seed=args.seed, out_dir=args.out_dir, mode=args.mode)
