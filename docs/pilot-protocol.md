# Frozen feasibility protocol 1

Before inspecting any outputs, fix the planner and previous policy at
question-planner-v1 (a9a646488f7bb15ef9a73713f59a1ffbc1a02f77).
Use the first ten solver.deep.trials with integer seed 2026122501.
This stratifies planted changes over slots 0 through 9. Retain all cases,
including behaviorally invisible damage. No retries for slow or hard cases.
This is a development feasibility sample, with no population inference.

Start each arm empty. Compare questions.online, adaptive.decide with the
architecture guard and its same stopping rule with the generated random
permutation replacing queries. No label until queried. Cap at 32 calls,
45 wall seconds per arm including the fast search. Preserve the existing
per-search timeout. Record partial traces, failures and unresolved cases.
Compare counts only on jointly resolved cases. The planner may spend CPU
without calling the oracle. Measure elapsed time, CPU and peak process RSS.
Use up to three simultaneous cases or arms locally.

Compare every proposed behavior to the target on all 289 inputs before
counting parity. Count false proposals separately. Require AnTT agreement,
independent Verus-checked exhaustion and Rattle comparison for fully
checked repairs. Report unchanged cases separately, since the deep
executable searches edits. Record verification costs separately from
planning. Reuse one verified checker build. Keep incomplete checks visible.

For each finished planner run, separately attempt a global optimum with
the frozen optimizer seeded by its witnesses, dropping the opening constraint.
Allow 30 seconds per case for optimization and the independent finite
lower-bound check. Require independent exhaustion for an exact optimum.
Report unknown if incomplete. Count abstentions separately from timeouts.
Only one-edit targets are sampled. This cannot estimate refusal quality
on impossible repairs. No tuning, new seed, publication or larger run.
