# Sofron on HumanEval — real, verified, FULL 164-problem run complete

**Status: FULL 164-PROBLEM SET, both conditions, complete.** This is the
authoritative result — every problem in the official `openai/openai_humaneval`
test split, both solo and combination conditions, real execution-graded
(never self-graded), logged in one continuous JSONL file. The section below,
"Real results (final aggregate across every run tonight, deduplicated by
problem)", documents the PARTIAL sample that preceded this run — kept as
historical context, superseded by the full-run section further down.

## FULL 164-PROBLEM RUN — final, authoritative results (2026-07-14)

**Final tally** (log: `04_logs/eval_runs/humaneval_both-20260714-004416.jsonl`,
via `tui_eval_report.py`):

| Condition | Attempted | Passed | Failed | Errored | Pass rate (over completed) | Avg time |
|---|---|---|---|---|---|---|
| solo | 164 | 146 | 18 | 0 | **89.0%** (146/164) | 22.3s |
| combination | 164 | 148 | 16 | 0 | **90.2%** (148/164) | 28.7s |

Zero errored/excluded attempts in either condition across all 328 real
attempts — every problem ran to a real completion and was graded by the
unmodified, LOCKED `code_exec_verifier.run_ok()` oracle throughout.

**Teacher-route responsiveness (combination condition, 164 calls each):**
- DeepSeek: 160/164 calls succeeded (97.6%)
- GLM-5.2: 107/164 calls succeeded (65.2%) — see rate-limit anomaly below

**Solo vs. combination, problem-by-problem (corrects the earlier partial-sample
framing below, which over-generalized from a 22-problem sample):**

| Outcome | Count |
|---|---|
| Both conditions passed | 140 |
| Both conditions failed | 10 |
| Combination passed, solo failed (combination's edge) | 8 |
| Solo passed, combination failed (solo's edge) | 6 |

Combination passed HumanEval/10, /65, /83, /91, /125, /129, /134, /163 where
solo failed. Solo passed HumanEval/24, /54, /59, /75, /77, /108 where
combination failed. Both failed HumanEval/0, /1, /32, /38, /50, /115, /127,
/132, /145, /160.

**Honest correction to the earlier partial-sample claim**: the 22-problem
subset run earlier tonight showed combination beating solo with no
counterexamples (100% vs 86.5%), which read as "combination always wins."
At full scale that does NOT hold: combination wins on 8 problems, **loses
on 6**, and the two conditions agree (both pass or both fail) on 150 of 164
problems (91.5%). Combination is a real, modest net positive (+2 problems,
90.2% vs 89.0%) — not a uniform, always-wins advantage. This is exactly the
kind of correction the small sample warned about, and it happened.

### Anomalies and honesty disclosures for this run

1. **~5.2 hour unexplained pause between HumanEval/77 and /78.** The initial
   `tui_eval_humaneval.py --limit 164 --mode both` process (and, separately,
   its local SSH tunnel to the v7 box) was killed unexpectedly at 155/328
   attempts logged (01:40:44) — not a crash inside the harness or the
   verifier (zero internal errors up to that point), and not a v7/tunnel
   problem (v7 was independently confirmed healthy and reachable both before
   and after). The cause of the kill itself was never identified. The run
   was resumed at 06:51:35 via a new sibling script, `resume_humaneval.py`
   (reuses `tui_eval_humaneval.py`'s exact `_attempt_one`/dataset-load/logger
   functions unmodified, does not reimplement grading, appends to the same
   JSONL file after skipping already-completed (problem, condition) pairs).
   Verified zero duplicate or skipped records afterward.
2. **A second, shorter unexplained process kill at 273/328** (07:50:55),
   same signature (zero internal errors, external kill, cause unidentified).
   Recovery this time took about a minute — same resume script, relaunched,
   correctly detected 273 done / 55 remaining, finished cleanly to 328/328
   with no further interruption.
   True active compute time across both completed segments: **~2.36 hours**
   (total wall-clock span from first to last record was 7.55 hours, but
   ~5.2h of that was the first pause and ~1min the second — neither pause
   reflects real compute or grading time).
3. **GLM-5.2 advisor rate-limiting** (combination condition only; DeepSeek
   unaffected throughout). HTTP 429 on 57 of 164 combination calls, in two
   contiguous windows: HumanEval indices 29-56 and 107-135. Combination
   still completed and was graded normally in every one of these cases —
   v7 synthesized from DeepSeek alone per the harness's designed fallback
   behavior (a missing/failed advisor is never silently treated as a pass
   or fail). This means roughly a third of the combination condition ran as
   "v7 + DeepSeek only" rather than the intended "v7 + GLM-5.2 + DeepSeek."
4. **HumanEval/0 solo verifier false-negative (found and root-caused, NOT
   fixed).** The live run graded HumanEval/0 solo as FAIL. Pulling the
   byte-exact logged completion and test string and re-running them through
   the same unmodified `code_exec_verifier.run_ok()` (confirmed same file,
   no shadow copy) returns PASS, consistently, 6/6 repeated calls, 0.06s
   each — no flakiness once re-checked. Root cause: `run_ok()`'s `except
   Exception: return False` silently collapses any exception, including
   `subprocess.TimeoutExpired`, into an indistinguishable-from-wrong-answer
   FAIL. This one attempt happened during a narrow window of heavy local
   system load (SSH tunnel + dataset fetch + monitoring processes all
   starting at once), consistent with a transient subprocess-spawn timeout,
   not a persistent bug. **`code_exec_verifier.py` was NOT edited** — it is
   LOCKED, import-only, and stays that way regardless of this finding. The
   logged FAIL for HumanEval/0 solo was NOT retroactively changed to PASS —
   altering a real logged result after the fact would itself be a form of
   fabrication this project's honesty rules forbid. It stands as logged,
   with this caveat attached: the true solo result on this one problem is
   ambiguous (possible false negative), not a confirmed positive.

### What this means for a real leaderboard entry

The full 164-problem run is done — the "step 1" blocker from the original
partial-sample section below is cleared. Submitting anywhere (Papers With
Code, GitHub, any public leaderboard) is a separate decision outside this
run's scope; see "What's needed for a real leaderboard entry" below for what
that would still require (a public writeup location, an honest framing of
scale/positioning). The numbers above are real and stable enough to quote:
**89.0% solo / 90.2% combination pass@1 on the full official 164-problem
HumanEval test set**, with the caveats above disclosed alongside them.

---

## Partial-sample run (historical — superseded by the full run above)

**Status: PARTIAL VERIFICATION SAMPLE, not a full-set leaderboard number.**
Everything below is real (actually executed and graded), but a subset. Standard
HumanEval pass@1 comparisons on public leaderboards are computed over the full
164-problem set — a partial sample below that isn't directly comparable to other
leaderboard entries and should not be submitted as-is. This section is kept as
historical context; the full 164-problem run above is now the authoritative
result.

## Method

- **Dataset**: `openai/openai_humaneval` (HuggingFace Hub, verified loadable,
  164 problems, official `test`/`entry_point` fields).
- **Sampling**: fresh random sample each run, no fixed seed (unless explicitly
  reproducing one run).
- **Grading**: real execution. Model completion + the problem's own `test` code
  + `check(entry_point)` is run in an isolated subprocess; exit code 0 = pass.
  Never self-graded, never eyeballed.
- **Two conditions**:
  - **solo** — Sofron's own model weights alone, no external help.
  - **combination** — GLM-5.2 and DeepSeek gathered in parallel as advisory
    candidates on the same problem, then Sofron synthesizes its own final
    answer from their input (never defers blindly — uses its own judgment as
    the foundation, borrows only what's useful).
- **Reproducibility**: every attempt is logged as one JSON record (prompt,
  completion, runtime, git commit, software versions, hardware) —
  `13_tui/tui_eval_log.py` / `13_tui/tui_eval_humaneval.py`.

## Real results (final aggregate across every run tonight, deduplicated by problem)

| Condition | Unique problems attempted | Passed | Failed | Errored (excluded from rate) | Pass rate | Avg time |
|---|---|---|---|---|---|---|
| solo | 40 | 32 | 5 | 3 (timeout) | **86.5%** (32/37) | 36.3s |
| combination | 22 | 21 | 0 | 1 (timeout) | **100.0%** (21/21) | 44.7s |

Last full clean run (20 problems, both conditions, same shared sample, both
teacher routes responding on every problem): **solo 17/20 (1 shared timeout
excluded → 89.5% of completed), combination 19/20 (same timeout excluded →
100.0% of completed)**. Combination beat solo on multiple specific problems
in this run (e.g. HumanEval/163, HumanEval/134 — solo failed both, combination
passed both), consistent across runs, not a one-off.

## Honesty notes

- 3 solo attempts and 1 combination attempt timed out (120s+) and are excluded
  from the pass rate, not counted as failures — per this project's rule of
  never turning "couldn't attempt" into a fabricated fail or pass.
- Combination's 100.0% (21/21 completed) is a genuinely strong real signal,
  but the sample (22 problems) is still small relative to the full 164-problem
  set — a full run could reveal a lower true rate. Don't treat 100% as
  guaranteed to hold at scale.
- 86.5% solo / 100.0% combination on these subsets are real, promising
  signals, but NOT the same claim as "X% on HumanEval" — that requires the
  full 164-problem run. Small-sample pass rates can swing once the full set
  is run; don't treat these numbers as final.
- The combination condition consistently outperformed solo on shared problems
  across multiple runs tonight (not just one lucky run) — real evidence for
  the "combination beats solo" architecture thesis, on top of the numeric
  result itself.

## What's needed for a real, submittable leaderboard entry

1. **Run the full 164-problem set**, both conditions, to completion — this is
   real compute time (network round-trips per problem), realistically 1-2+
   hours end to end, not something to rush or subset for the actual number.
2. **Pick a target**: the lowest-barrier real option is self-reporting on
   Papers With Code's HumanEval leaderboard page with a link to a public
   writeup/repo (no live execution needed on their end — just a real,
   verifiable number and a citable source). A more prestigious but heavier
   option is an independently-run TerminalBench 2.x submission, which
   requires exposing the v7 endpoint publicly (a real security/cost decision,
   not done without explicit sign-off) — see prior discussion.
3. **Publish the writeup itself somewhere public** (a GitHub repo, even just
   this file) so there's something concrete to link from the leaderboard
   entry — self-reported numbers with no public source aren't accepted.
4. **Be honest about scale**: Sofron combines free/paid teacher models with
   its own weights; it is not a frontier proprietary model. A strong, honest,
   verifiable placement is realistic. "#1 on the leaderboard" against
   GPT-5.x/Opus/Gemini-class models is not — say that plainly rather than
   promise it.
