# Hybrid 1 protocol

Freeze after the three development timeouts from seed 2026122501.
Use the first 100 trials from solver.deep.trials(2026122502), paired
between hybrid and previous architecture policy. Keep the generator's
cyclic damage slot, including invisible changes. No exclusions or retries.

Spend up to six seconds predicting the previous policy's confirmation
sequence and shortening it by deletion and exact cover. On interruption,
use the shortest complete sequence retained so far. Fall back to asking
the previous policy directly if no complete plan exists within time or
the 32-call limit. Keep every actual opening answer. Stop on contradiction.
Apply the previous architecture stopping rule before any proposal.
Each arm starts empty with 32 calls and 45 wall seconds. Use five
workers, then up to four verification workers and one shared Verus build.
All other per-stage timeouts follow the pilot harness.

Primary outcomes are independently checked completions and total calls
on pairs checked by both arms. Report all limits and errors, false
proposals against the target grid, hybrid path, time and resource costs.
Count keeps separately from repairs. For keeps require AnTT and independent
architecture exhaustion. Repairs additionally require the existing Rattle
executable to select the same edit. Report enumeration of the 289 inputs
separately from formal evidence. No claims about exact minima or impossible
repairs. Do not change the policy during the evaluation.
