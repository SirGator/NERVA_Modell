# Transfer of action forecasts in the Blender viewport

A native directional expectation and a separately learned local brake restored
transfer to camera positions omitted from acquisition under the original
presentation. The same mechanism failed the preregistered joint gate when the
whole viewport was shifted in a fresh Debian guest. Overlapping tonic
receptive fields helped one shifted boundary per start while also suppressing
one valid shifted intermediate movement. The result is a separation between
transfer across camera positions in this display and reliable recognition
of the same controller under a changed optical presentation.

## Experiment

Train only on the four physically acknowledged key/position pairs at the two
camera limits from Model `63088d8bf8efe2021bb392deae34a6146b8924e9`. Replay
eight complete balanced blocks for each of three independent simulated starts.
Learn a general direction expectation from the matching signed native
motion contact. The locally eligible inhibitory predictor strengthens when
that same copy is repeatedly followed by absence of actual motion. It must
spike before the directional response to suppress it. The experiments pair
exact-address and spatially overlapping tonic branches with the same anatomy.
All forecasts close before the next image reaches the scheduler.
[Preregistered protocol](PLAN.md)

The independent physical presentation was a new 12-step QEMU HID session
in a disposable Debian guest running Blender with viewport offset
(-0.03125, +0.015625). There were ten acknowledged keys, eight visibly moving
steps, two blocked keys, and two waits. All four still frames were pixel-exact
pairs. The eight transitions changed 20,867–21,076 screen pixels and displaced
the near and far markers by approximately 50 and 27 pixels. None of the
shifted RGB hashes matched the original archive. The signed tonic packets
changed for all twelve corresponding steps. The scene and physical controller
remained the same. [Shifted impulses and receipts](results/shift.json.gz)

## Findings

| Physical outcome | Exact-address learned | Overlap learned | Frozen overlap |
| --- | ---: | ---: | ---: |
| Original learned boundary | 12 / 12 | 12 / 12 | 6 / 12 |
| Original novel center | 6 / 6 | 6 / 6 | 0 / 6 |
| Original novel intermediate | 12 / 12 | 12 / 12 | 0 / 12 |
| Original physical wait | 6 / 6 | 6 / 6 | 6 / 6 |
| Shifted learned boundary | 6 / 12 | 9 / 12 | 6 / 12 |
| Shifted novel center | 6 / 6 | 6 / 6 | 0 / 6 |
| Shifted novel intermediate | 9 / 12 | 9 / 12 | 0 / 12 |
| Shifted physical wait | 6 / 6 | 6 / 6 | 6 / 6 |

The denominator counts three neural starts using the same physical family.
All arms used 100,823 cells and 197,568 contacts. The pooled arm recruited
up to 1,917 context pool cells on the original panel compared with 1,158 in
the exact-address control. A positive directional forecast occurred at
4,700 µs. A successful native brake fired at 4,350 µs and inhibited the
same forecast, without using the later image. Freezing made the forecasts
silent throughout. On the original presentation, interrupting only the
brake's output restored an incorrect movement prediction on all six blocked
trials while retaining the correct moving directions. This causal control
shows why an always-move rule cannot satisfy the joint gate.

The preregistered secondary comparison for overlap passed because it improved
boundary forecasts by three paired correct outcomes while preserving the number
of correct shifted inner moves. The strict joint gate remained unmet because
the east shifted boundary went unrecognized at every start. Both trained
arms also falsely silenced three of twelve shifted intermediate movements.
Interrupting only the native brake rescued all three of those movements
for each trained variant. The overlap brake's lone correct shifted limit
decision per start was reversed by either interrupting that output or
omitting the tonic. Withholding the next frame left all twelve shifted
boundary forecasts identical. Late native feedback agreed with physical
movement direction or stillness across all 216 intact probes.
No threshold was changed after observing the physical stimuli.
[Exact native replay](results/study.json.gz)

## Why the shifted view remained difficult

For each signed code, count its overlap with west-exclusive trained carriers
minus its overlap with east-exclusive trained carriers. This external
diagnostic uses the model's uniform per-channel width of one or three
horizontal columns and keeps the original unshifted learned endpoints as
references.

| Signed overlap difference | Exact address | Three-column overlap |
| --- | ---: | ---: |
| Original west boundary | +108 | +138 |
| Shifted west boundary | +35 | +65 |
| Shifted west-side interior | +67 | +83 |
| Original east boundary | −97 | −120 |
| Shifted east boundary | −24 | −38 |

The shifted west-side interior drove the width-three limit code more strongly
than the shifted west limit itself. Raising a monotone threshold on that
single cue would suppress the genuine boundary evidence before removing the
false interior veto. The diagnostic is an unweighted count, while the simulator
also applies spatial attenuation. The native interventions measure the actual
effect of the brake. The underlying limitation is that a camera can render
the same static image under different movement limits. New physical motion can
provide independent evidence. This replay did not test exploration, application
transfer, hidden limits, or continuous adaptation after the shift.

## Reproduction

The experimental branch requires NERVA core
`6080dca17177925178b4e64656757a212420207e` in the sibling `NERVA` directory.
From the directory containing this README, use the unshifted fixture from
a checkout of Model `63088d8bf8efe2021bb392deae34a6146b8924e9`.

```bash
dataset='<capture checkout>/research/action_effect/active_blender/debian_viewport/results/viewport.json.gz'
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release
python3 study.py --dataset "$dataset" --shift results/shift.json.gz --verify
```

The independent raw-capture exporter `capture_shift.py` uses that checkout's
research directory on `PYTHONPATH`, the shared Blender guest assets and
the `baby1_sensor` example built at `63088d8`. It first replays the
original raw screens through that executable and requires exact equality
of the published signed receptor impulses. The initial shifted-guest launch
timed out because of the inserted script's indentation. The corrected
launcher bound the same fixed optical transform. A JSON key normalization
error after its completed capture was corrected by exporting the existing
raw archive, with no second physical selection. Private raw frames are excluded
from both result artifacts.
