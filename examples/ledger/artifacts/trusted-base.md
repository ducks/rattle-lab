# Assumptions

Trust the adapters for unbounded Python arithmetic and a minimum-spendable oracle, the declared domain, claim generator,
Python, pinned Nix and Rust builds, AnTT elaboration and kernels, and
native nat. Every replay uses fresh caches. Single pure transfer only. No proof of persistence, atomic IO or machine instructions.

For a binary additionally review the upstream threat model, MIR lowering,
driver, bootstrap, Bazel, CPU and Linux assumptions per docs/toolchain.md.
