.DEFAULT_GOAL := help
.PHONY: help setup format lint test proofs audit check plan compare build clean release-check release reject-patch
export PYTHONDONTWRITEBYTECODE := 1
export RUFF_NO_CACHE := true
help: ## Show the local entry points
	@grep -E '^[a-z-]+:.*##' Makefile
setup: ## Check the development shell
	command -v antt antt-core rustc bazelisk
	test -d "$$RATTLE_ROOT/antt/lib"
	rewrite-in-rattle validate
format: ## Format lab-owned Python
	ruff format --isolated scripts examples repair solver
lint: ## Check Python without editing
	ruff format --isolated --check scripts examples repair solver
	ruff check --isolated scripts examples repair solver
test: ## Replay independent source observations
	python3 scripts/lab.py test
	python3 -m unittest discover -s scripts
proofs: ## Check model proofs and require failure of negative controls
	python3 scripts/lab.py prove
audit: ## Validate ledgers, input snapshots and CLI workspace creation
	sha256sum -c evidence.sha256 --quiet
	python3 scripts/audit.py
check: setup lint test audit proofs feedback ambiguity-smoke queries-smoke sufficiency-smoke depth-smoke inverse-smoke completeness solver-proof adaptive-proof refusal-proof structure-test ## Offline verification in the pinned shell
plan: ## Analyze Bazel configuration only
	python3 scripts/lab.py plan
compare: ## Require the separately bootstrapped compiler
	python3 scripts/lab.py compare
reject-patch: ## Restore the damaged bias and require a failed Rattle return proof
	python3 scripts/reject_patch.py
build: ## Assemble a local source and evidence archive
	python3 scripts/package.py
clean: ## Remove the lab's own package
	test ! -L target
	rm -f target/rattle-lab.tar.gz target/rattle-lab.tar.gz.sha256
release-check: check build ## Replay checks and verify the package
	cd target && sha256sum -c rattle-lab.tar.gz.sha256
release: release-check ## Prepare locally without publication
	@echo 'Local research archive in target/'

.PHONY: feedback experiment
OLLO ?= ../ollo
feedback: ## Replay the public practice case and a false claim
	cmp repair/revision "$$TOOLKIT/guides/revision"
	python3 -m repair.run
experiment: ## Run paired offline search on the pinned Ollo benchmark
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.run --ollo "$(OLLO)"

.PHONY: ambiguity ambiguity-smoke
ambiguity-smoke: ## Exercise an ambiguous public fixture and a false agreement
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.ambiguity
ambiguity: ## Compare feedback with three visible rows on the frozen suite
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.ambiguity --ollo "$(OLLO)"

.PHONY: queries queries-smoke
queries-smoke: ## Audit active queries on the public fixture
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.queries
queries: ## Compare candidate-only selectors on Ollo
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.queries --ollo "$(OLLO)"
.PHONY: query-branches
query-branches: ## Test both query levels for every consistent target in Python
	@python3 -m repair.branches "$(OLLO)"

.PHONY: sufficiency sufficiency-smoke
sufficiency-smoke: ## Prove public three-query recovery and reject a constant answer
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.sufficiency
sufficiency: ## Certify the minimax trees for every consistent Ollo candidate
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.sufficiency --ollo "$(OLLO)"

.PHONY: depth depth-smoke
depth-smoke: ## Replay the public minimum-depth certificate
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.depth
depth: ## Search and certify minimum depth for every ambiguous pool
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.depth --ollo "$(OLLO)"

.PHONY: inverse inverse-smoke
inverse-smoke: ## Check the public inverse repair strategy and reject premature success
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.family
	@python3 -m repair.synthesis
inverse: ## Synthesize repairs on all 240 frozen cases and replay AnTT certificates
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.synthesis --ollo "$(OLLO)"

.PHONY: completeness completeness-suite
completeness: ## Replay general search proofs, closed examples and a restricted-search mutation
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.completeness
completeness-suite: ## Also compare every coordinate preimage on the three-row Ollo suite
	@cmp repair/revision "$$TOOLKIT/guides/revision"
	@python3 -m repair.completeness --ollo "$(OLLO)"

.PHONY: solver-proof solver-compare solver-suite
solver-proof: ## Replay stream and row refinement against Complete.antt
	rewrite-in-rattle manifest solver/proof-manifest.json
	python3 -m solver.model
solver-compare: ## Build Rattle solver, reject mutation and run public controls
	python3 -m solver.build
solver-suite: ## Run the Rattle search on all Ollo traces and negative controls
	python3 -m solver.build --ollo "$(OLLO)"

.PHONY: solver-scale
solver-scale: solver-compare ## Measure full search at supported widths and budgets
	python3 -m solver.scale $(if $(BASELINE),--baseline "$(BASELINE)") >target/solver-scale.json
	@echo 'Timing samples and work counts in target/solver-scale.json'

.PHONY: solver-thousand
solver-thousand: solver-compare ## Measure searches through 1,001 weights
	python3 -m solver.heldout >target/heldout.json
	python3 -m solver.scale --thousand >target/solver-thousand.json
	@echo 'Timing samples and work counts in target/solver-thousand.json'

.PHONY: solver-deep
solver-deep: solver-proof solver-compare ## Replay the 2-2-2-1 single-edit experiment
	ulimit -c 0 && python3 -m solver.deep >target/deep.json
	@echo 'Recovery and grid comparisons in target/deep.json'

.PHONY: adaptive-proof solver-adaptive
adaptive-proof: ## Check a resolved repair and reject two false claims
	python3 -m solver.certificate
solver-adaptive: solver-compare adaptive-proof ## Compare adaptive and random labels on fresh networks
	python3 -m solver.adaptive_trials >target/adaptive.json
	@echo 'Paired evidence in target/adaptive.json'

.PHONY: refusal-proof solver-refusal
refusal-proof: ## Check an impossible repair and reject a premature refusal
	python3 -m solver.refusal_proof
solver-refusal: solver-compare refusal-proof ## Check two-fault challenges against a one-edit budget
	python3 -m solver.refusal >target/refusal.json
	@echo 'Refusal evidence in target/refusal.json'

.PHONY: structure-test solver-structure
target/structure: solver/structure.rs
	mkdir -p target
	rustc --edition 2021 -O $< -o $@
structure-test: target/structure ## Check architecture search and competing-network proof
	rustc --edition 2021 -O --test solver/structure.rs -o target/test-structure
	target/test-structure --nocapture
	python3 -m solver.structure
solver-structure: solver-compare structure-test ## Compare full-architecture challenges to random sampling
	python3 -m solver.structure_trials >target/structure.json
	@echo 'Structural search report in target/structure.json'

.PHONY: verus-setup exhaustion-test
verus-setup: ## Fetch the pinned Linux verifier and check the Rust source
	python3 -B -m solver.exhaustion --fetch
exhaustion-test: ## Verify the second search, mutations and frozen pilot (requires verus-setup)
	python3 -B -m solver.exhaustion_trials

.PHONY: minimum-test
minimum-test: target/structure ## Minimize the frozen repair trace (requires verus-setup)
	python3 -B -u -m solver.minimum

.PHONY: question-test
question-test: target/structure ## Check online and global question budgets (requires verus-setup)
	python3 -B -u -m solver.questions
