# Replicate three-edit tie-breaking

Repeat the [tie-break protocol](tiebreak-protocol.md) unchanged except
for fresh seeds and twice the panel size. Use the first 96 nonconstant
17×17 behaviors per panel from Python Random seeds 2026122616 and
2026122617. Exclude all earlier cohorts through tiebreak and duplicates
within and between panels. For zero-based row i within panel k (0 or 1),
call the frozen tiebreak predictor with index 1000*(k+1)+i. This leaves
separate seed ranges for the three random draws and both panels.

Primary success requires strictly greater total tie-averaged signed
savings in each panel. Report the same controls, ceilings, paired
counts and secondary frozen picks. As a sensitivity check only, remove
the largest paired tie-averaged improvement separately in each panel
and report the remaining change. Keep all rows in the primary analysis.
Freeze choices, protocol and scoring code by local checksum before
discovery. Cross-check all positive sets and replay all original suites
and both frozen choices against every vector. No tuning or significance
claim.
