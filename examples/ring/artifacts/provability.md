# 06 proof boundary

The model addresses empty0/1, full0/1, start0/1, append0/1, drain0/1, shift0/1 in Property.antt and generated fixture claims.
Each equation gives all fields for symbolic cells and input. The head selects the oldest cell. append1 places the new tail in slot zero without losing the oldest. shift1 emits the oldest and wraps the head. Read the twelve equations as a complete transition table.

Capacity fixed at two. FIFO follows by inspecting the one-step equations. No mechanized trace induction, aliasing or executable memory safety claim. The implementation check covers run under its contract. See verification.md for observed binary parity and remaining limits.
