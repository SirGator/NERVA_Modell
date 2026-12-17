# Context-dependent visual forecasts at camera limits

A local NERVA contact rule learned whether the same acknowledged key would
produce a leftward or rightward retinal shift or leave the view unchanged,
depending on which familiar camera endpoint supplied the preceding image.
Native prediction spiked at 4,350 µs. The next frame was admitted after 8,000 µs.
All novel moving-view probes were silent. The acquisition therefore demonstrated
conditioned recall at the two learned camera views in one scene family.

## Matched outcomes

| Exact outcomes | Trained | Frozen | Stock action-only |
| --- | ---: | ---: | ---: |
| Learned boundaries | 12 / 12 | 6 / 12 | 6 / 12 |
| Novel center | 0 / 6 | 0 / 6 | 0 / 6 |
| Novel intermediate views | 0 / 12 | 0 / 12 | 0 / 12 |
| Physical waits | 6 / 6 | 6 / 6 | 6 / 6 |
| Complete paired boundary panels | 3 / 3 | 0 / 3 | 0 / 3 |

Each count combines three seeded graph starts and exposures from one real
Blender-in-Debian trajectory family. The frozen and stock arms remained silent
on all probes, so their six correct boundary decisions are the physically
blocked actions. The stock host is a historical reference with 16 balanced
acquisition windows. Both contextual arms ran 32 identical windows per seed
and used 96,981 cells and 201,606 contacts, compared with 73,941 cells and
132,514 contacts in the stock graph.

Replacing only the early contextual tonic with the authentic opposite-end
tonic inverted the prediction on 12 of 12 same-key boundary forks. Removing
the tonic made all 12 forecasts silent. Withholding the next frame left all
12 forecasts intact and removed late directional feedback. The original
signed native motion counts and delivered observations agreed with the real
motion or stillness on all intact probes in both contextual arms. The strict
native causal gate passed in 3 of 3 starts.

## Local mechanism and failure to generalize

The context inputs share 1,041 carriers at the two ends. All addresses receive
the same initial wiring. Fixed mirror inhibition cancels the initial drive, and
a tone × motor coincidence makes only recently active excitation eligible for
a small adjustment when the native copy's temporal window closes. The source of
confirmation is the unmodified signed motion pathway, and physical stillness
permits the window to expire without it. See the [preregistered protocol](PLAN.md)
for graph timing, weight bounds and the comparison to the stock next-arrival
rule. The same 56,528 plastic updates were recorded per trained run and no local
updates were recorded during probe forks.

For the motion sign associated with each motor port, all 1,041 shared weights
returned exactly to their inhibitory mirrors after every complete block. Within
a block their total signed weight deviation reached ±1,041 increments, an
unattenuated net drive of ±2.033. The opposite sign, never confirmed for that
port, drove shared contacts down to their lower bound after four blocks. Exact
cancellation here depends on the balanced observations, the symmetric dyadic
updates and the fixed mirror. Recovery after reordering or an imbalanced physical
trajectory was outside this assay.

At the end of acquisition the unattenuated direction-selective drives were
1.688 and 1.516 for the corresponding moving endpoints. At the novel center
and intermediate poses the strongest positive matched directional drive was
0.766 under a native spike threshold of 1. The native probes were silent at
all those novel poses even though their later optical shifts reached the
observation contacts. These computed weight sums diagnose this replay.
They do not estimate transfer to a second scene family. No autonomous action
selection was attempted in this assay.

## Reproduction

The model branch uses the NERVA core
`6080dca17177925178b4e64656757a212420207e` in the sibling `NERVA` directory.
The required capture fixture is available at Model
`63088d8bf8efe2021bb392deae34a6146b8924e9` in a separate checkout.
From the directory containing this README:

```bash
dataset='<capture checkout>/research/action_effect/active_blender/debian_viewport/results/viewport.json.gz'
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path ../copy_forecast/Cargo.toml
python3 study.py --dataset "$dataset" --verify
```

Reproduction verifies the physical fixture checksum and the exact native
observations, local updates, scores and source identities. Different executable
hashes after a rebuild are reported separately. Use `--output` with a fresh
destination to write a second archive. The archived run used Rust 1.100.1
and Python 3.14.10. Full results are in [study.json.gz](results/study.json.gz).
