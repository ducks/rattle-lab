# How many extra queries are necessary?

After three initial observations, a deterministic agent can recover the
grid behavior of every candidate in these pools with at most **two**
additional output labels. The agent receives no rejection bit or other
information. Its second input can depend on the first answer.

| Split | One query required | Two required | Candidate assignments |
| --- | ---: | ---: | ---: |
| Practice | 40 | 7 | 953 |
| Evaluation | 39 | 11 | 1,891 |
| Total | 79 | 18 | 2,844 |

Depth is the worst case within a pool. Each pool gets its own tree.
A known target can be easier. Distinct weights may implement identical
behavior on the 289 points and do not need to be separated.

## Why lookahead helps

The earlier minimax policy minimizes the largest immediate group. A
smaller group can still be hard to separate with the last question.
The new search computes each candidate's complete prediction vector
and groups identical vectors. It uses only candidate predictions.

1. If all predictions agree everywhere, return a representative.
2. If any column separates all distinct vectors, query that input.
3. Otherwise try each first input. Group the vectors by their answers.
   For every nontrivial group find a column separating its vectors.
   Keep the first root for which all branches succeed.

For the 413-candidate evaluation pool where minimax needed a third
query, Python counted 23 usable first inputs. The count is a search
diagnostic. AnTT checks the selected tree. The previous collision in
docs/sufficiency.md still applies to the original strategy.

## Evidence for the minimum

The generated AnTT Tree type limits the number of nested Step records
to the chosen depth. For every original tuple, including redundant
encodings, the proof checks that the tree given this tuple's replies
recovers a function agreeing at every grid point. Short branches ignore
unused answers. See repair/DepthPublic.antt for a complete public example.

For a one-query pool the checker also validates two candidates differing
at a concrete point. A fixed answer with no label cannot match both.
For a two-query pool it checks a collection of pairs. Every pair differs
somewhere. The closed theorem blocked checks all 289 possible first
inputs and establishes that at least one of those pairs agrees there.
Consequently any deterministic one-query policy sees identical information
for two targets requiring different behavior. The reduction from these
checked finite facts to the lower bound is a mathematical argument here.
There is no formal quantification over arbitrary agent programs.

## Replay

From nix develop in the lab, run make depth-smoke for the public fixture.
Run make depth OLLO=../ollo with the pinned Ollo commit available locally.
Both require a specific rejection when a single-query tree is incorrectly
claimed sufficient for the public case. Compare the full output against
repair/depth.json except for runtime. The SHA-256 covers generated positive
AnTT project sources in benchmark order. Each project passes through
antt check src and antt-core replay with native naturals.

The same trust boundary as the three-query study applies. Python owns
candidate enumeration, filtering, translation to terms and coverage
accounting. The bounds assume reliable labels, a target in the enumerated
pool and queries on the specified grid. They do not establish exact weight
recovery, correctness of the Python search program, or a guarantee about
new networks or compiled executables.
