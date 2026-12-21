# 08 proof boundary

The model addresses grant, absent, unknown, readOnly, revoke in Property.antt and generated fixture claims.
Grant implies availability, membership, recognized request and absence of revocation. A query preserves its grant. A revoke clears the grant and denies this and the next request. readOnly extends the argument to repeated queries by reasoning outside the checker.

Visibility of one tool is weaker than execution authority. Grant persistence, approvals and concurrency are outside the projection. The implementation check covers run under its contract. See verification.md for observed binary parity and remaining limits.
