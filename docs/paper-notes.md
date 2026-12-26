# Writing a first paper from rattle-lab

Working notes for a short research report. The literature search is preliminary.

## Start with a puzzle

Suppose you know which weight broke. Every possible way of fixing it
predicts the same answer on one particular input. Is it worth spending
one of your few calls to the original network on that input?

In [case 82](mandatory.md), every one of the six replacements predicts
−1 at (−3, 8). Yet a legal rival of the original gives −4 there and
matches the other 288 answers. If the verifier must rule out every
network of that shape, it has to ask. If the verifier trusts the damage
description, that question cannot distinguish any of the six repairs.

**Research question.** Given a damaged network, which inputs are required
to certify every plausible original against a broader class of rivals?

## Read with a pencil

1. Watch [Simon Peyton Jones on writing research papers](https://simon.peytonjones.org/great-research-paper/).
   Write the one idea a reader should remember. Try explaining the puzzle
   above without naming a tool. Then explain why the tools matter.
2. Read [Lozin et al., ALT 2017](https://proceedings.mlr.press/v76/lozin17a.html),
   particularly Definition 8 in the PDF. Mark the problem, definition,
   prior result and contribution in different colors. They study Boolean
   threshold functions. Their essential point is our unavoidable input.
   Check which arguments use Boolean outputs before borrowing them.
3. Read [Anthony, Specifying Sets](https://epubs.siam.org/doi/10.1137/1.9780898718539.ch8).
   Compare the neural network testing motivation to our question.
   A specifying set identifies a target behavior among the functions
   under consideration. Its minimum size and the number of individually
   essential points can differ.
4. Review the draft against the [NeurIPS checklist](https://neurips.cc/public/guides/PaperChecklist)
   for scope, assumptions, uncertainty and computational cost. Use
   [CAV artifact guidance](https://conferences.i-cav.org/2026/artifacts/)
   to design a short smoke test and a complete replay for an outside reader.
   These are useful review standards. Venue selection is still open.

## Shape the argument

**Possible title** — Which Tests Are Unavoidable When Certifying a Repaired Integer Network?

**Introduction.** Open with the puzzle. Define a question as a call to
the healthy network for one exact output. Explain when such calls are
expensive. State the bounded setting and results on the first page.

**Related work.** Credit essential points and specifying sets. Follow
citations backward and forward. Search for teaching dimension with side
information, exact learning with membership queries, checking tests for
faulty circuits, and neural network repair certificates. For each paper
record the target class, rival class, prior knowledge, query type, cost
metric and evidence. Check for prior treatment of the two classes below
before claiming originality.

**Problem and method.** Let H contain all allowed network behaviors and
P contain the plausible originals within one weight edit of the damaged
copy, including zero edits. For each f in P let E(f,H) contain the inputs
where some g in H differs from f at that input alone. The questions
guaranteed essential before seeing labels form the intersection of E(f,H)
over f in P. Give the short proof in both directions. Explain how a
rival proves necessity and a sufficient transcript omitting a point
proves dispensability. One sufficient set alone cannot identify E.

**Results.** Put this evidence table before the engineering details.

| Claim | Evidence | Boundary |
| --- | --- | --- |
| The pilot needs nine answers with the target known | [Minimum search](questions.md) | Offline optimum for one target |
| Four pilot inputs are essential | [Rivals and two sufficient sets](mandatory.md) | Another plausible original can skip all four |
| Case 82 has exactly one common essential input | [95 claims including 91 for case 82, plus sufficiency checks](../solver/mandatory.log) | Two retrospective cases give no population frequency |
| The executable agreed with the Python solver | [190 full-grid requests](mandatory.md) | Repeated behaviors occur. Compilation remains trusted |

**Discussion.** Separate AnTT model checks, the Verus-checked search,
the hand argument connecting them and Rattle executable comparisons.
State the grid, integer weight range, architecture and cost of local
computation. Explain why an empty intersection still allows a large
minimum test count. Report timeouts and counterexamples.

**Abstract.** Write this last. Give the question, assumptions, method,
one quantitative result and the main limit. Remove any claim a reader
cannot trace to a proof, measurement or citation.

## Before making a policy claim

Freeze a general discovery procedure with a local compute limit. The
current replay includes case-specific choices. Compare the existing
hybrid with a version that asks certified common essential inputs first
on identical fresh cases. Keep reference limits and acceptance checks
equal. Record how often discovery succeeds, reference calls, elapsed
time including planning, memory, cap hits and unresolved runs. Distinguish
a certified empty intersection from search failure. Report paired outcomes
and uncertainty across cases. A required question can already appear
in the baseline, so asking it early may save zero calls.

Keep a versioned command and expected output for each table. Ask a
reader to reproduce one result from a clean checkout before submission.

## A repeatable way to research and write

Start with the [first literature review](literature-review.md). Keep
the papers that weaken our proposed claims in the bibliography. They
clarify what an informed reader will already know.

### Read one paper three times

Adapt [S. Keshav's three-pass method](https://cs.uwaterloo.ca/~brecht/courses/Perf-Eval-Shared/readings/keshav-paper-reading.pdf).

1. Skim the title, abstract, headings and conclusion. Write one sentence
   about what the author promises. Decide which of our claims it affects.
2. Read the definitions, figures, experimental setup and limitations.
   Record which inputs the algorithm sees, which questions it can ask,
   what counts as a correct answer and who pays for computation.
3. For the closest papers, reconstruct a proof or an experiment without
   copying it. Change one assumption and identify the first step that
   breaks. Compare your reconstruction with the authors' argument.

For each close paper save its stable link, relevant definition or page,
the result in your own words, the exact overlap, the remaining difference,
and one objection a reviewer could raise. Mark abstract-only screening.
Follow both cited and citing work. Record negative searches too.

### Draft one claim at a time

Try this exercise with a blank page before looking at our existing prose.

* Write the strongest sentence the evidence supports.
* Describe an observation that would make it false.
* Point to the exact check that rules that observation out.
* State what remains possible even after the check succeeds.

For case 82 the claim is that one input is essential across the repair
pool. A sufficient transcript for even one candidate omitting that input
would refute it. Every candidate has a checked rival differing there
alone. To establish uniqueness we additionally need the two sufficient
sets whose only shared input is that one. None of this tells us the
fraction of networks with a common essential point.

### Decide what counts as evidence before measuring

The [SIGPLAN empirical guidelines](https://www.sigplan.org/Resources/EmpiricalEvaluation/)
are a useful review of claim scope and benchmark choice. Follow the
[Center for Open Science guidance](https://www.cos.io/initiatives/prereg)
on separating exploratory work from planned tests. Our existing local
protocols are a useful start. Describe their actual timing and storage
accurately. A local file alone provides no independent timestamp.

Before collecting a new sample, save the algorithm revision, sampling
rule, stopping rule, hardware budget, baseline and outcome definitions.
Choose one primary question. For example, does replanning increase
the fraction of fresh cases independently certified within the same
32-call and wall-time limits? Report paired successes, losses and ties,
with failures broken down by cause. Show query counts and planning
time separately. Do not count only the cases both policies solve
when estimating the overall completion rate.

### Run a mock review

Give one reader the first page and ask what they think we proved.
Give another reader the artifact and ask them to recover one table.
A misunderstanding points to a sentence to rewrite. A missing command
points to an artifact gap. Revisit the abstract after both reviews.
