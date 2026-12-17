# Fixed-state camera forecasts in independent Blender scenes

The previously acquired native forecasts generalized to every evaluated
opportunity in the independent brighter Blender scene. Two failures per
start remained in the mirrored, moved and resized scene. Exact-address and
overlapping tonic connectivity scored equally in both independent families.
The weights came solely from the previously archived acquisition, with
identical training trace and no plasticity during these probes.
[Preregistered evaluation](PLAN.md) · [Native results](results/evaluation.json.gz)

The test uses the independently published Model `9e65914` physical archive.
All 80 Blender observations were checked, then identical effective trials were
reduced to the 15 unique scene/pose/command combinations per family. Three
seeded network starts replayed the same unique opportunities. The two
sessions in each family repeat camera behaviour and effective tonic packets
and are treated as repeated captures. There are two independent scene
families, neither used for calibration or training. The same 100,823 cells and
197,568 contacts were used in every graph arm.

| Scene | Exact-address learned | Overlap learned | Frozen overlap |
| --- | ---: | ---: | ---: |
| Light scene | 45 / 45 | 45 / 45 | 21 / 45 |
| Mirror scene | 39 / 45 | 39 / 45 | 21 / 45 |
| Complete light-scene panels | 3 / 3 | 3 / 3 | 0 / 3 |
| Complete mirror-scene panels | 0 / 3 | 0 / 3 | 0 / 3 |

The light family passed the preregistered family gate. The mirror family
failed it, so the two-family gate remained unmet.

For each learned variant, both families reached 18/18 correct interior
movements, 3/3 inward movements at each limit and 15/15 waits. There was no
false silence or wrong direction on a physically moving trial. In the light
scene, the learned native brake silenced 3/3 outward keys at the west limit
and 3/3 at the east limit. Removing only its outgoing synapses converted
all six blocked-key successes to false movement forecasts, preserving the
correct moving directions. In the mirror scene, both outward keys were
wrong at every start. Neither triggered a brake spike, even though the
later native motion observation was silent. The prior-only results were
39/45 in both scenes. The active context rule therefore transfers to one
independent appearance family with both physical limits recognized. It
provides no additional blockade over the generic learned movement
expectation in the other family.

The later motion pathway matched all 270 intact observations across the
two families, three starts and three graph arms. All exact training
traces matched the primary archive. Cutting the outgoing inhibitory path
preserved the same observed upstream veto spikes. These causal results
isolate the usefulness of the early veto when it recognizes a context.
They do not demonstrate adaptation to a previously unknown limit.

## Reproduction

From the directory containing this README, `dataset` points to the original
`viewport.json.gz` at Model `63088d8bf8efe2021bb392deae34a6146b8924e9` and
`families` points to
`research/action_effect/active_blender/debian_viewport/transfer/results/observations.json.gz`
at Model `9e65914`. Use the same NERVA core
`6080dca17177925178b4e64656757a212420207e` described in the pilot.

```bash
dataset='<original capture checkout>/research/action_effect/active_blender/debian_viewport/results/viewport.json.gz'
families='<independent capture checkout>/research/action_effect/active_blender/debian_viewport/transfer/results/observations.json.gz'
CARGO_TARGET_DIR="$(realpath ../target)" cargo build --offline --locked --release --manifest-path ../Cargo.toml
python3 study.py --dataset "$dataset" --families "$families" --verify
```

Public archived impulses and the pinned Rust executable suffice to
reproduce the native results.
