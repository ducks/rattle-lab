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
	ruff format --isolated scripts examples repair solver controlled
lint: ## Check Python without editing
	ruff format --isolated --check scripts examples repair solver controlled
	ruff check --isolated scripts examples repair solver controlled
test: ## Replay independent source observations
	python3 scripts/lab.py test
	python3 -m unittest discover -s scripts
proofs: ## Check model proofs and require failure of negative controls
	python3 scripts/lab.py prove
audit: ## Validate ledgers, input snapshots and CLI workspace creation
	sha256sum -c evidence.sha256 --quiet
	python3 scripts/audit.py
check: controlled-check setup lint test audit proofs feedback ambiguity-smoke queries-smoke sufficiency-smoke depth-smoke inverse-smoke completeness solver-proof adaptive-proof refusal-proof structure-test ## Offline verification in the pinned shell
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

.PHONY: pilot pilot-test pilot-inputs
pilot-inputs: ## Check pinned pilot inputs against the pre-evaluation snapshot
	sha256sum -c solver/pilot-protocol.sha256
	sha256sum -c solver/pilot-frozen.sha256 --quiet
pilot-test: pilot-inputs ## Audit the recorded feasibility run without rerunning search
	python3 -m solver.pilot_report solver/pilot.json
pilot: pilot-inputs target/structure ## Rerun all ten cases (requires verus-setup and solver-compare)
	test -x target/solver-build/bazel-bin/solver/solver
	python3 -m solver.pilot
	python3 -m solver.pilot_check
	python3 -m solver.pilot_report target/pilot/results.json

.PHONY: hybrid hybrid-test hybrid-inputs
hybrid-inputs: pilot-inputs ## Check the hybrid policy, trial harness and protocol
	sha256sum -c solver/hybrid-frozen.sha256
hybrid-test: hybrid-inputs ## Audit the saved development and 100-case results
	python3 -m unittest scripts.test_hybrid
	python3 -m solver.hybrid_report solver/hybrid.json
hybrid: hybrid-inputs target/structure ## Rerun 100 paired trials (requires verus-setup and solver-compare)
	test -x target/solver-build/bazel-bin/solver/solver
	python3 -m solver.hybrid_trials fresh
	python3 -m solver.hybrid_report target/hybrid/results.json

.PHONY: deletion deletion-test spikes spikes-compare
deletion-test: hybrid-inputs ## Audit the frozen paired comparison without proof reruns
	sha256sum -c solver/deletion-frozen.sha256
	python3 -m solver.deletion_report solver/deletion.json
deletion: hybrid-inputs target/structure ## Replay 30 pairs with and without exact cover
	sha256sum -c solver/deletion-frozen.sha256
	test -x target/solver-build/bazel-bin/solver/solver
	python3 -m solver.deletion
	python3 -m solver.deletion_report target/deletion/results.json
spikes: ## Replay single-point rivals with AnTT and its core checker
	python3 -m solver.spikes
spikes-compare: ## Recover the rival networks with the Rattle binary from solver-compare
	python3 -m solver.spike_compare

.PHONY: difficulty-inputs difficulty-test difficulty-pair difficulty
difficulty-inputs: hybrid-inputs ## Check forecast protocol, code and development data
	sha256sum -c solver/difficulty-frozen.sha256
difficulty-test: difficulty-inputs ## Audit recorded predictions, proof bindings and held-out results
	python3 -m solver.difficulty_report solver/difficulty.json
difficulty-pair: ## Replay the ambiguous damaged-network example with AnTT
	python3 -m solver.difficulty_pair
difficulty: difficulty-inputs target/structure ## Run the 60-case blind forecast (requires verus-setup and solver-compare)
	test -x target/solver-build/bazel-bin/solver/solver
	python3 -m solver.difficulty
	python3 -m solver.difficulty_report target/difficulty/results.json

.PHONY: mandatory mandatory-discover mandatory-compare
mandatory: ## Check mandatory questions with AnTT and architecture exhaustion (requires verus-setup)
	python3 -m solver.mandatory
mandatory-discover: target/structure ## Rediscover the question certificates without reference calls
	python3 -m solver.mandatory --discover >target/mandatory.json
	cmp solver/mandatory.json target/mandatory.json
mandatory-compare: ## Compare full grids through the Rattle binary from solver-compare
	python3 -m solver.mandatory --compare

.PHONY: threshold
threshold: ## Reproduce Zamaraeva Example 5 and check the finite model in AnTT
	python3 -m solver.threshold

.PHONY: grid-comparison grid-discover grid-exhaust
grid-comparison: ## Replay matched grid counts and AnTT model evaluations
	python3 -m solver.grid_comparison
grid-discover: target/structure ## Recompute matched-grid certificates
	python3 -m solver.grid_comparison --discover >target/grid-comparison.json
	cmp solver/grid-comparison.json target/grid-comparison.json
grid-exhaust: ## Verify specialized Rust checkers and replay sufficiency (requires verus-setup)
	python3 -m solver.grid_comparison --exhaust

.PHONY: saturation saturation-exhaust saturation-discover
saturation: ## Replay grid growth, lower bounds and AnTT model evaluations
	python3 -m solver.saturation
saturation-exhaust: ## Independently check growing-grid sufficiency (requires verus-setup)
	python3 -m solver.saturation --exhaust
saturation-discover: ## Repeat the full growing-grid rival search
	mkdir -p target
	python3 -m solver.saturation --discover >target/saturation.json
	cmp solver/saturation.json target/saturation.json

.PHONY: plateau plateau-discover plateau-inputs
target/plateau: solver/plateau.rs
	mkdir -p target
	tmp=$$(mktemp target/plateau.XXXXXX) && rustc --edition 2021 -O $< -o "$$tmp" && mv "$$tmp" $@
plateau-inputs: ## Check pre-sweep forecasts and the separate follow-up rule
	sha256sum -c solver/plateau-frozen.sha256
	sha256sum -c solver/plateau-second.sha256
	sha256sum -c solver/plateau-stress.sha256
plateau: plateau-inputs target/plateau ## Score forecasts, exhaust ternary suites and check target models
	python3 -m solver.plateau --verify
plateau-discover: plateau-inputs target/plateau ## Regenerate all three batches and compare certificates
	python3 -m solver.plateau --discover

.PHONY: plateau-transfer
plateau-transfer: plateau-inputs target/plateau ## Test retained suites directly on the largest square
	python3 -m solver.plateau_transfer

.PHONY: site-build site-preview site-test site-browser
site-build: ## Build the static Moist Research project
	PYTHONPATH=. python3 site/build.py
site-preview: site-build ## Serve /rattle/ on loopback
	python3 -m http.server 8080 --bind 127.0.0.1 --directory target/site
site-test: site-build ## Validate project links and evidence
	python3 site/check.py
site-browser: site-test ## Capture responsive screenshots with Playwright
	node site/browser.mjs

.PHONY: site-archive
site-archive: site-test ## Assemble a local Zola archive with the reviewed Rattle mount
	python3 site/archive.py

.PHONY: interval
interval: plateau-inputs target/plateau ## Prove the interval rule and replay first-tie transfers
	python3 -m solver.interval

.PHONY: interval-swap
interval-swap: plateau-inputs target/plateau ## Check the seven-rival packing and every single swap on stress 0
	python3 -m solver.interval_swap

.PHONY: minimum-change
minimum-change: plateau-inputs target/plateau ## Replay the minimum number of new questions for shrinking suites
	sha256sum -c solver/minimum-change-frozen.sha256
	python3 -m solver.minimum_change
	python3 -m solver.minimum_audit

.PHONY: boundary
boundary: plateau-inputs target/plateau ## Separate outside inputs from choice of early tests
	sha256sum -c solver/minimum-change-frozen.sha256
	python3 -m solver.boundary
	python3 -m solver.boundary_pair

target/pair-layers: solver/pair_layers.rs solver/plateau.rs
	mkdir -p target
	rustc --edition 2021 -O $< -o $@

.PHONY: pair-forecast
pair-forecast: target/pair-layers target/plateau ## Score frozen outside questions and replay successful shorter suites
	sha256sum -c solver/pair-frozen.sha256
	python3 -m solver.pair_predict
	python3 -m solver.pair_score
	python3 -m solver.pair_audit

.PHONY: group-forecast
group-forecast: target/pair-layers ## Score group, pair and individual rules on two frozen panels
	sha256sum -c solver/group-frozen.sha256
	python3 -m solver.group_predict
	python3 -m solver.group_score
	python3 -m solver.group_audit

.PHONY: switch-forecast
switch-forecast: target/pair-layers target/plateau ## Replay the strict-positive switch and matched random routing control
	sha256sum -c solver/switch-frozen.sha256
	python3 -m solver.switch_predict
	python3 -m solver.switch_score
	python3 -m solver.switch_audit

.PHONY: net-savings
net-savings: target/pair-layers target/plateau ## Recompute signed savings for 240 points per target and replay selections
	sha256sum -c solver/net-frozen.sha256
	python3 -m solver.net_predict
	python3 -m solver.net_score
	python3 -m solver.net_audit

.PHONY: abstention
abstention: target/pair-layers target/plateau ## Compare skipping with paying for the same guess on two panels
	sha256sum -c solver/abstain-frozen.sha256
	python3 -m solver.abstain_predict
	python3 -m solver.abstain_score
	python3 -m solver.abstain_audit

.PHONY: disagreement
disagreement: target/pair-layers target/plateau ## Test whether local vote disagreement detects costly choices
	sha256sum -c solver/disagreement-frozen.sha256
	python3 -m solver.disagreement_predict
	python3 -m solver.disagreement_score
	python3 -m solver.disagreement_audit

.PHONY: holdout
holdout: target/pair-layers target/plateau ## Test warnings from disjoint three-edit rivals
	sha256sum -c solver/holdout-frozen.sha256
	python3 -m solver.holdout_predict
	python3 -m solver.holdout_score
	python3 -m solver.holdout_audit

.PHONY: tiebreak
tiebreak: target/pair-layers target/plateau ## Resolve local ties using signed three-edit forecasts
	sha256sum -c solver/tiebreak-frozen.sha256
	python3 -m solver.tiebreak_predict
	python3 -u -m solver.tiebreak_score
	python3 -m solver.tiebreak_audit

.PHONY: replication
replication: target/pair-layers target/plateau ## Replicate three-edit tie-breaking on two 96-target panels
	sha256sum -c solver/replication-frozen.sha256
	python3 -m solver.replication_predict
	python3 -u -m solver.replication_score
	python3 -m solver.replication_audit

.PHONY: blend
blend: target/pair-layers target/plateau ## Let three-edit forecasts override a local lead
	sha256sum -c solver/blend-frozen.sha256
	python3 -m solver.blend_predict
	python3 -u -m solver.blend_score
	python3 -m solver.blend_audit

.PHONY: forecast-summary
forecast-summary: ## Recompute the research note's paired bootstrap intervals
	python3 -m solver.forecast_summary

.PHONY: controlled-check controlled-proofs
controlled-check: ## Replay six finite searches and audit the archived evidence
	python3 -m controlled.run check

controlled-proofs: controlled-check ## Recheck all six models and their negative controls
	python3 -c 'from controlled.run import ARCHIVE, locked, models; [models.verify((ARCHIVE / c["id"] / "model.antt").read_text()) for c in locked()]'
