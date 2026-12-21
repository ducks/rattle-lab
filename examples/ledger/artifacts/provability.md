# 07 proof boundary

The model addresses conserve, bounded, accepted, overdraw, overflow in Property.antt and generated fixture claims.
Conservation holds over natural arithmetic. The bound theorem carries valid u32 inputs to valid outputs. Exact accepted balances and both rejection branches exclude the degenerate always-reject implementation.

Single pure transfer only. No proof of persistence, atomic IO or machine instructions. The implementation check covers run under its contract. See verification.md for observed binary parity and remaining limits.
