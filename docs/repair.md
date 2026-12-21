# Search proof repair

The first whole-program build accepted five targets. It stopped on search
with nine open obligations for run and twelve caller obligations for the
128- and 1025-element fixtures. The default tactic had no loop invariant
or decreasing measure. It could not discharge universal sortedness facts
for the larger literals. None of those inputs was removed.

The revised specification keeps the caller requirement in a computable
form. ordered p xs checks the first element against p and continues with
the previous element as the next floor. For natural entries, zero is a
valid initial floor. monotone proves this condition implies the original
all-pairs property. completeOrder proves the converse given the floor.
Those two directions protect against accepting unsorted inputs or silently
excluding valid ones.

The measure is hi minus lo. The loop invariant places the mathematical
cut in the closed interval [lo, hi], and bounds hi by the slice length.
cutBound supplies initialization. cutLaw specializes the inductive
partition theorem to a slice probe. A probe below the key forces the cut
to its right. Otherwise the cut is at or to its left. The interval closes
at exactly one position. The final equality test distinguishes absence
from a match. The key proof question is whether the compiler can connect
these lemmas to its generated facts about element access.

The revised target passed with with_elements, cutBound and cutLaw in
the default tactic. All 191 observations matched, including the twelve
initially troublesome callers. See docs/first-build.log for the original
goal names and the search artifacts for the successful verdict.
