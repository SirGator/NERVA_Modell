# Causal timing of native four-port motor choices

This assay reconstructs the recorded native states of the four-port Blender
experiment. At each state it tests all 24 assignments of the original
four preparation delays to the existing clock-to-preparation contacts.
The graph has 11,178 cells and 1,208,516 contacts. Candidate geometry,
per-port connections, preceding real action and effect, current tonic
input, weights and all other delays are held fixed in each matched fork.
The 15,000–15,240 µs range is unchanged. The optional JSON Probe field
`preparation_order` is a permutation of the existing delay ranks. Its
only effect is on the discarded diagnostic clone.
[Preregistered protocol](PLAN.md) · [Native traces](results/permutations.json.gz)

## Evidence

Changing only the original preparation delays made both horizontal ports
win at least once in all **32/32 real intact states**. Neither won under the
recorded assignment, which selected Down in 22 states and Up in 10.
Preparation timing changed 546 of 768 intact decisions. A counterfactual
winner can be predicted from the original per-port first-quorum offset
relative to preparation, using the newly assigned delay and the existing
50 µs minimum lead. This calculation matched all 2,304 native decisions.

| Trajectory | Left | Right | Down | Up | Wait | Winner changes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Intact | 222 | 222 | 142 | 182 | 0 | 546 / 768 |
| Recorded outcome cut | 218 | 218 | 146 | 186 | 0 | 550 / 768 |
| Frozen | 192 | 192 | 192 | 192 | 0 | 576 / 768 |

The earliest prepared output won 678 of 768 intact permutations. The
winning port had the second preparation slot in the other 90. Its lead
over the next quorum was 80 or 160 µs. A viable horizontal output was
reachable in each state, while Down was reachable in 22 and Up in 27.
All four outputs could win in 17 intact states.

The intact forks preserved exact forecast address support and timestamps
relative to each port's preparation spike in 768/768 cases. Readiness
presence and preparation-relative readiness timing, the preceding copy
and sensory latch outputs, and the learned outcome observations were
also exact in 768/768. In absolute time, the forecast and readiness traces
matched the recorded timing in only 32/768 intact forks. All matched-sign
address sets and opponent spike presence were preserved, while exact
absolute matched-sign and opponent timing held in 262/768 and 678/768,
respectively. Both preregistered gates passed. The mechanism changes the
timing of existing forecast activity as well as the final winner.

At fixed original timing, cutting only the learned outcome output
changed 10/32 intact-state winners. It left the original absolute
forecasts, outcome spikes and weights exact. This isolates the effect
of inhibition separately from the effect of the fixed preparation order.
Every physical proposal and acknowledged feedback was reproduced after
its diagnostic forks, as were all 48 original preparation exposures.
These results establish a cause of the repeated vertical choices in the
recorded graph. A new timing order has no measured physical exploration
outcome in this assay.

The physical intact, cut and frozen trajectories come from the same
network start and one camera scene. The data are 32 successive states per
trajectory, and the 24 complete permutations per state are deterministic
counterfactuals. They are not independent image samples. The same-state
native outcome cut at original timing is a further paired fork on all
32 intact states. The camera did not execute any counterfactual proposal.

## Reproduction

Build the source at this commit using the sibling NERVA source at
`6080dca17177925178b4e64656757a212420207e`. Use the separate physical
fixture at Model `f57dd9a2f4dbd8ccaa49d850cf0d9228f0b0e6ff`.
From the folder containing this README:

```bash
dataset='<physical capture checkout>/research/action_effect/active_blender/debian_viewport/plane/live_choice/results/observations.json.gz'
prep_target="$(mktemp -d)"
CARGO_TARGET_DIR="$prep_target" cargo test --offline --locked --release --manifest-path ../Cargo.toml
CARGO_TARGET_DIR="$prep_target" cargo build --offline --locked --release --manifest-path ../Cargo.toml
python3 study.py --dataset "$dataset" --binary "$prep_target/release/nerva-affordance-opponent" --verify
```

The check compares the stored native diagnostics, exact factual proposals
and receipts, and source identities. The two complete original executions produced
byte-identical archives. Different executable byte-checksums
after rebuilding are printed separately. Three release tests passed,
including rejection of invalid permutations and identity of the original
state after an intervention fork.
