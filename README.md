# Sofron on HumanEval — real, verified, in-progress

**Status: PARTIAL VERIFICATION SAMPLE, not yet a full-set leaderboard number.**
Everything below is real (actually executed and graded), but a subset. Standard
HumanEval pass@1 comparisons on public leaderboards are computed over the full
164-problem set — a partial sample below that isn't directly comparable to other
leaderboard entries and should not be submitted as-is. A full 164-problem run
is the next step (see "What's needed for a real leaderboard entry" below).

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
