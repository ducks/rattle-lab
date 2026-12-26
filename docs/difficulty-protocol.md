# Predicting the 32-question cap

Development data are the hybrid arms of the earlier 100- and 30-case
experiments. Thresholds were selected after inspecting these cases.
The fresh set is the first 60 solver.deep.trials(2026122504), cycling
through all 15 damage slots four times. Retain every case. No tuning,
reordering, replacement or early stop based on predictions.

Predict before requesting any healthy labels. The only feature source
is the damaged network evaluated locally on all 289 inputs. Primary
warning rule: at most ten distinct outputs and the modal output occurs
at least 145 times. Compare constant-only, majority-only and never warn.
As a separate early update, apply the same primary rule to the provisional
one-edit behavior immediately before the hybrid starts planning. Count
the opening labels and keep these predictions separate from zero-call
predictions. Save predictions before measuring outcomes. Neither forecast
controls execution or verification.

Run the frozen hybrid with the same 6-second planning limit, 32 questions
and 45-second overall limit. Four planning workers, four checking workers.
A positive outcome means another question was needed after 32 real calls.
An answer established on call 32 counts as resolved. Only independently
checked decisions are negatives. List any errors, timeouts, failed checks
or other unresolved outcomes separately. Report counts, precision, recall,
false alarms and the residual risk without a warning. Report proposal
parity and proof gates separately. No inference of impossibility or minimal
query counts from a forecast. No throughput claims from wall-clock results.
