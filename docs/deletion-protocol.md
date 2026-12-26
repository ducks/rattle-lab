# Removing the exact cover step

Use the first 30 pairs from solver.deep.trials(2026122503), two changes
per parameter slot, including invisible changes. Keep each generated
case. Run the frozen hybrid and a control stopping at the end of its
reverse deletion pass. Both use the same six-second planning deadline,
32 real answers, 45-second total deadline and full architecture guard.
Alternate which arm starts first. Run four separate worker processes
at a time. The measurements include scheduling noise.

Record whether each arm reached the final search. Only the hybrid calls
the optimizer. The control uses the existing interruption path to return
the best complete plan at the optimizer boundary. Neither arm may use
target weights. No verification step is optional. Check all proposals
as in the hybrid protocol with the same gates for repairs and keeps.
No retries. Primary measurements are checked completion and paired
question counts. Compare compute costs separately. Do not attribute a
difference before the optimizer boundary to the optimizer.
