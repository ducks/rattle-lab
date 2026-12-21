# Assumptions

Trust the adapters for bisect_left and linear scan, the declared domain, claim generator,
Python, pinned Nix and Rust builds, AnTT elaboration and kernels, and
native nat. Every replay uses fresh caches. The concrete loop needs generated invariant, decreasing measure and slice-access proofs. The model uses a total index function.

For a binary additionally review the upstream threat model, MIR lowering,
driver, bootstrap, Bazel, CPU and Linux assumptions per docs/toolchain.md.
