# REMI RSI Corpus Contract

## Promotion Lifecycle
- `candidate`: Lesson captured after an execution, error, or operator correction.
- `verified`: Repeatable pattern confirmed across checks or bunker state.
- `promoted`: Approved heuristic or prompt rule eligible for recommended adjustments.

## Boundaries
- Code changes require explicit human review (`git diff`) before merge.
- Internal boot checks, news logs, and raw telemetry are excluded from Git commits.
- Recursion depth is capped by `rsi_policy.max_iterations_per_task`.
