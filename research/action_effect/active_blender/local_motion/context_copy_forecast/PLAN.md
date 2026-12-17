# Context-dependent prediction at the Blender viewport limits

Register this protocol before collecting native forecasts. The source branch is Model
`8fdd820548318a5fa1a6d5d01339463922b3b074`, the NERVA core is
`6080dca17177925178b4e64656757a212420207e`, and the separately published physical
fixture is Model `63088d8bf8efe2021bb392deae34a6146b8924e9`,
`research/action_effect/active_blender/debian_viewport/results/viewport.json.gz`.
The analysis program requires its path as `--dataset`.

## Physical exposures

Use steps 4, 5, 9 and 10 (one-based) of recorded session 0 for acquisition:
both confirmed keys at each camera endpoint. One key moves, the other is physically
blocked. Steps 4 and 5 share effective signed tonic packets despite distinct RGB
hashes, and steps 9 and 10 share the same RGB hash. Both endpoints together have
1,041 common signed carriers, with 108 and 97 exclusive carriers respectively.
Verify all repeats against session 1. Treat the two sessions as duplicates of one
effective scene/trajectory family. No tuning or selection by a neural response.

Use all 12 original session-0 steps as the primary measurement panel. Test known
ends (4, 5, 9, 10), novel center (2, 7), novel intermediate current views
(3, 6, 8, 11) and physical wait (1, 12) separately. No retinal region or carrier is
masked or selected by the outer runner. The host receives ordered signed receptor
pulses for both frames and the acknowledged generic motor port. Keyboard names,
pose, scene, movement status and correct forecast are external bookkeeping only.

## Native graph

Extend a clone of the published 32 × 20 local motion graph and its signed
opponent sum with a duplicate native tonic afferent lane. For normal exposures
the two pre-image lanes get identical raw signed pulses. Within the context
lane every address gets the same graph structure, with excitatory/inhibitory
gating twins at the same position. The retinal latch and a genuine local motor
copy each send subthreshold excitation and agree at 4,100 µs. Their native
coincidence projects to both prediction signs at 4,350 µs. Positions have a
small seed-dependent jitter, identical within each twin. Initial excitation
and fixed mirror inhibition are both 1/64.

Use a separately named experimental rule with the published distinction between
real sensory confirmation and expiry. The actual signed sum contact arrives
near 12,800 µs. A native collateral of the same copy closes the local eligibility
window at 17,000 µs, while eligible tone × copy arrivals must precede that closure
within 13,000 µs and actual observation must follow the eligible arrival in that
window. Add 1/512 to a locally confirmed contact, subtract 1/512 if it expires
without confirmation, and clamp to [0, 1/32]. The release spike for closure is
bookkeeping and is outside the prediction and physical observation windows.
Keep original `PairStdp` and stock motor-only host untouched. Its soft
bounds and next-arrival commitment differ from this centered, at-close variant.
No external loss, observed-sign injection or optimizer computes a weight step.

For a route with one positive and one absent result per balanced block,
the symmetric rule gives common carriers zero net ideal weight change over the
block before clipping. Eight same-sign updates are enough to use most of the
relative margin from 97–108 exclusive carriers, under ordinary graph attenuation.
During a block, finite ordering can temporarily move more than 1,000 common
contacts together. Report every block-end common-current residue, its largest
within-block weight excursion as measured at the active contact set, and final
common/exclusive deviations. Saturation or a mismatched physical observation
could break cancellation. These are external diagnostics.

## Arms, gates and replay

Use seed starts 94091, 94092 and 94093. Independently jitter the same geometry
recipe and randomize order within each of eight complete four-exposure blocks.
Link observations identically in all native arms. For each seed run trained and
frozen at matched geometry, impulses, exposure order and cell/contact budgets.
Each test forks final weight state and freezes plasticity. For the four endpoint
probes include paired interventions: substitute only the authentic opposite-end
tonic in the early context lane, cut that tonic lane, and withhold the physical
after-frame. The original signed motion lane still receives physically paired RGB
except when the after-frame is withheld. No probe alters authoritative state.

Predeclare a strict complete endpoint panel as correct native polarity on both
moving probes, silence on both blocked probes, and silence on both physical
waits. Success requires at least two of three trained complete panels and at
least two additional complete panels versus frozen. At least two trained
panels must also invert the movement/silence decision for all four same-motor
tonic swaps, obey tonic-cut silence and preserve all four predictions when the
after-frame is withheld. The early forecast window ends at 8,000 µs,
before the after-frame enters the event scheduler. Later sensory observations
must agree with the physical direction or silence in all 12 original panel
rows for each reported usable start. Record any mismatch or false direction.
Report center and intermediate transfer exact counts as secondary, without
using them for hyperparameter choice. No hypothesis about novel scene transfer.

Run the unmodified action-only executable on the same receptor pairs as a
distinct, non-budget-matched reference, using 16 windows over four balanced
exposure blocks because its input contract requires 16. The published stock
score on a different 96-row movement/limit archive was 50/96 and is context
for its action-only ceiling, not a result of this experiment.

Preserve detailed pair-level JSON traces, training local weight summaries, exact
dataset/binary/source identities and reproducible commands. Compare a fresh full
replay with the saved result. Seeds are simulation starts, and repeated
acquisition windows are replay of the same physical family, not new samples.
