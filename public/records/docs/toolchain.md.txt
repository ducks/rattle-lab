# Execution and trust boundaries

Pinned Rattle and AnTT revision 3237c1496bb7566637d2bacf51c67d8c984d4e56.
In nix develop, RATTLE_ROOT is the immutable source tree and TOOLKIT
is the pinned toolkit. Read $TOOLKIT/guides/trust.md and
$RATTLE_ROOT/rattle/docs/THREAT_MODEL.md before running experiments.
Use trusted inputs only. No shared proof caches, axioms, development-only
verdicts or proof-disabling switches are used by the lab.

The harness runs antt check src on a temporary project with native nat
and a fresh cache. antt-core --allow-native-ext nat CACHE replays all
positive terms. Separate fresh caches check wrong statements. Both rely
on the statement being the intended one. Trust includes the harness,
oracles, elaboration, native arithmetic and Rust builds. The runner passes
commands as argument lists. It never executes manifest text.

## Full experiment

The toolkit flake supplies the checkers, compiler sources and Bazelisk.
It does not provide build/rattle. Obtain a disposable, trusted checkout
of the exact revision and follow $TOOLKIT/docs/toolchain.md outside the
Nix shell to bootstrap it. Use the upstream nightly and musl instructions.
The compiler may take hours. Do not edit sources during a run. Back in
the lab shell, set BOOTSTRAPPED_ROOT to the absolute checkout directory
containing rattle, antt and x86-model. Keep RATTLE_ROOT unchanged.

```sh
make plan
python3 scripts/lab.py compare search
make compare
```

The harness checks checkout HEAD, which cannot rule out dirty files or
untrusted compiler binaries. It uses the external module pattern in
rattle/tests/outside, a fresh Bazel output base, whole binary builds and
exact output bytes, successful exit and empty stderr. An analysis pass
validates only the configured targets. See docs/bazel.log. The compiler was bootstrapped in GitHub Actions run 50668649956 of ducks/rewrite-in-rattle. Search initially required an explicit loop invariant and a decreasing
measure. See docs/repair.md for the checked repair.
Read the actual compiler goals before naming them or editing proofs.
Never remove the sortedness requirement or relax first-match behavior.

Before any promotion inspect elaborated types, generated MIR obligations,
skipped modules, imported assumptions, raw build output and each linked
target. Review trusted frontend lowering, driver, bootstrap, Bazel,
compiler binaries, musl, x86 and Linux models. Stack or heap exhaustion,
external memory changes, starvation, timing, foreign calls and deployment
are outside these model claims. Keep original implementations for rollback.


## Compiler used in the first experiment

The downloaded experimental-compiler came from
https://github.com/ducks/rewrite-in-rattle/actions/runs/50668649956.
The recorded SHA-256 of its rattle executable was
f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0.
A matching checksum identifies bytes only. Trust the producer and the
checkout separately. The temporary Actions artifact expires. To reproduce
later, follow the upstream bootstrap in the pinned source and record any
different binary identity. The toolkit run checked its own foundation
examples separately. It supplies no verdict about these lab inputs.

For this local checkout the disposable checkout and compiler reside under
target/upstream, outside the versioned and packaged lab sources. With that
directory present, run from the root inside nix develop:

```sh
export BOOTSTRAPPED_ROOT="$PWD/target/upstream"
export TMPDIR="$PWD/target"
make compare
```

Allow disk space for Bazel outputs. The harness runs three jobs with a
fresh output base. When some targets fail, only successful target-completion
events permit execution. Any failed build or comparison fails the overall
command. Keep detailed transcripts and the input snapshot together.

## Shared local package

With a sibling toolkit containing the optional compiler package, import
the trusted compiler there as documented in its docs/toolchain.md, then
run from this lab.

```sh
export BOOTSTRAPPED_ROOT="$(nix build ../rewrite-in-rattle#compiler --no-link --print-out-paths)"
nix develop -c make compare
```

The lab keeps its existing published toolkit pin. It checks the Nix
package's revision suffix and imported executable digest separately.
Use a trusted package producer. These checks cannot authenticate the
surrounding source tree. The package replay matched all 1,432 observations.
