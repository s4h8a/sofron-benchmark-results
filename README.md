# Sofron on HumanEval

**Real, execution-graded benchmark result — self-reported, not third-party verified.**

## Method
- **Dataset**: `openai/openai_humaneval` (official 164-problem test split, HuggingFace Hub).
- **Grading**: real execution. Each model completion is combined with the problem's own official test code and run in an isolated subprocess; exit code 0 = pass. Never self-graded, never eyeballed.
- **Two conditions**:
  - **solo** — Sofron's own model weights alone, no external input.
  - **combination** — GLM-5.2 and DeepSeek gathered in parallel as advisory candidates on the same problem; Sofron synthesizes its own final answer using its own judgment as the foundation, borrowing only what's useful.
- Full raw results log and harness scripts are included in this repo (`results/`, `scripts/`) for independent verification.

## Results (full 164-problem set)

| Condition | Attempted | Passed | Failed | Pass rate |
|---|---|---|---|---|
| solo | 164 | 146 | 18 | **89.0%** |
| combination | 164 | 148 | 16 | **90.2%** |

Combination is a real but modest improvement over solo — it wins on 8 problems, loses on 6, and the two conditions agree on the remaining 150. It is not a uniform "combination always wins" result.

## Notes on interpretation
- One of the two advisor models (GLM-5.2) was rate-limited for part of the run; DeepSeek was unaffected throughout. For the affected problems, the combination condition synthesized from DeepSeek alone rather than both advisors — disclosed here since it affects what "combination" means for that subset.
- One grading edge case was investigated and is likely a transient false negative in the test harness's timeout handling on a single problem; it was left as originally logged rather than retroactively changed, and does not materially affect the aggregate result.
- Sofron combines advisory input from external teacher models with its own model weights — it is not a frontier proprietary model, and this result should be read as an honest, real placement rather than a state-of-the-art claim.
