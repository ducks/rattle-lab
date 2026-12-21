# Feasibility before porting

Downstream of rewrite-in-rattle 300d0bc, retaining its four foundation examples there. Its workspace, skill graph, ARF v2 and manifest schema suffice. The upstream run 50668649956 is in progress at assessment. The pinned Nix output supplies AnTT and antt-core, no compiler. Use separate proof, source comparison and linked binary gates. See the toolkit's guides/trust.md. Upstream research preview only.

| Order | Contract and proposed representation | Checkable model | Open implementation boundary |
|---|---|---|---|
| 05 search | Nondecreasing u8 slice. Return matching index or length precisely on absence. | Induct over interval fuel with a monotone index function and a surviving witness. | Slice access, loop invariant, termination and overflow. |
| 06 ring | Two physical slots, head, count. Append at tail, pop front, reject full/empty with no writes. | Prove logical queue refinement for arbitrary payloads by six structural states. | Memory safety and layout of the value transitions. |
| 09 network | Ollo practice w1-e1-000, x,y in [-8,8]. | Shift coordinates by 8. Model cost 2 minus output as a natural. Check activation, arithmetic range and all outputs. | Representation conversion and generated code. |
| 07 ledger | Two distinct u32 accounts. Transfer only available funds that fit at destination. | Natural arithmetic, guard before addition, unchanged rejection. | Machine arithmetic and transactional integration. |
| 08 capability | Ollo tool_schemas_with_worker projects claux.worker visibility. | Conjunction of grant and availability. Revoke removes grant. Check all states. | Projection excludes execution, durable grants and operator approval. |
| 10 patch | Replace hidden bias -3 by -1, budget one, same topology. | Freeze both arrays. Check edit distance, all affected and unaffected outputs against an independent piecewise contract. | Association with a deployed binary and general network repair. |

Inspect Ollo commit 433223b371b13bfec29abcb5da53c54f78f92d82, tests/repair_lab.py and src/agent.rs. Use practice data only. No provider calls. Do not use a model verdict for implementation or compilation. Retain failed obligations and minimize counterexamples.
