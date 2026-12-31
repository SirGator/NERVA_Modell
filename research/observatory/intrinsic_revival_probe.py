"""Acute removal, transplant and reassignment of revived visual weights on frozen copies."""

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import intrinsic_alignment as alignment
from . import intrinsic_peer as peer
from . import intrinsic_revival as revival
from . import journal
from . import line_information as info
from . import rate_information as rate
from .intrinsic_evidence import check, fingerprint, read

RESULT = Path(__file__).with_name("intrinsic-revival-probe.json.gz")
MODES = ("active", "mute", "restore", "permute")
ARMS = ("C", "E", "Ecount")
TIMING_MODES = ("active", "restore", "displaced", "scaled", "flat")
TIMING_RESULT = Path(__file__).with_name("intrinsic-alignment-probe.json.gz")


def cohort(trial, arm):
    models = trial["summary"]["blocks"][0]["arms"]

    def weights(a):
        return {r[0]: r[-1] for r in models[a]["structure"]["zero_cohort"]}

    w, donor = weights(arm), weights("Ecount")
    check(
        w.keys() == donor.keys()
        and all(v > 0 for v in donor.values())
        and (w == donor if arm == "Ecount" else not any(w.values())),
        "unexpected weight group",
    )
    return [[i, w[i], donor[i]] for i in sorted(w)]


def probe(directory, arm, trial, panel, plan):
    group = cohort(trial, arm)
    request = plan | {"revival": group, "checkpoint": str(directory / arm / "model.nvm")}
    raw = json.loads(
        subprocess.check_output([peer.BINARY], input=journal.compact(request).encode())
    )
    check(
        raw["framework"] == panel["framework"] and len(raw["pairs"]) == len(panel["images"]),
        "unexpected reader or sample count",
    )
    same = "restore" if arm == "Ecount" else "mute"
    controls = plan.get("displaced")
    modes = TIMING_MODES if controls else MODES
    expected = {mode: changes(group, mode, controls) for mode in modes[1:]}
    for pair in raw["pairs"]:
        check(pair["history"] == [0, 0], "active learning")
        for response in pair["responses"]:
            (baseline,) = response["active"]["windows"]
            check(response[same]["windows"] == [baseline], "sham changed behavior")
            for mode in modes[1:]:
                changed = response[mode]
                check(
                    changed["transfer"] == [len(group), expected[mode], 0, 0],
                    "unexpected weight change count",
                )
                (row,) = changed["windows"]
                check(row["visual"] == baseline["visual"], "unequal receptor counts")
    calibration, original = rate.core_readout(raw, panel, "active")
    output = {}
    for mode in modes:
        train, test = rate.core_readout(raw, panel, mode)
        output[mode] = {
            "votes": info.classify(train, test),
            "fixed": info.classify(calibration, test),
            "spikes": test.sum(axis=2).tolist(),
            "abs_change": np.abs(test - original).sum(axis=2).tolist(),
        }
    return output


def changes(group, mode, controls=None):
    donor = [r[2] for r in group]
    if controls and mode in ("displaced", "scaled", "flat"):
        shifted = [r[1] for r in controls]
        mass = sum(donor)
        scaled = mass / sum(shifted)
        values = {
            "displaced": shifted,
            "scaled": [w * scaled for w in shifted],
            "flat": [mass / len(donor)] * len(donor),
        }
        target = np.asarray(values[mode], dtype=np.float32).tolist()
    else:
        target = {"mute": [0.0] * len(group), "restore": donor, "permute": donor[::-1]}[mode]
    return sum(old != w for (_, old, _), w in zip(group, target, strict=True))


def collect(root, dest, timing=False):
    evidence = read(revival.RESULT)
    root, dest = root.resolve(), dest.resolve()
    data = {"source": fingerprint(evidence), "trials": []}
    if timing:
        shifts = read(alignment.RESULT)
        check(shifts["source"] == data["source"], "unmatched source")
        data["alignment"] = fingerprint(shifts)
    with TemporaryDirectory() as work:
        panel, _, history, images = rate.prepare(root, Path(work), peer.BINARY)
        check(
            all(panel[k] == evidence["panel"][k] for k in panel if k != "binary"), "different panel"
        )
        data["reader"] = panel["binary"]
        for number, trial in zip(revival.STAGES, evidence["trials"], strict=True):
            _, parent, folder, child = revival.source(root, number)
            directory = dest / str(number)
            s = revival.check_run(directory, parent, child)
            check(s == trial["summary"], "different experiment")
            last = revival.info.pending(folder, child, revival.replay.BLOCK)
            plan = {
                "freeze_background": True,
                "background": history,
                "images": images,
                "feedback": last["last_sent"],
                "blocked": last.get("last_blocked_motion"),
                "offset": s["offset"],
            }
            if timing:
                plan["displaced"] = shifts["trials"][len(data["trials"])]["displaced"]
            with ThreadPoolExecutor(max_workers=2) as pool:
                tasks = {
                    a: pool.submit(probe, directory, a, trial, panel, plan)
                    for a in (("Ecount",) if timing else ARMS)
                }
                data["trials"].append({a: t.result() for a, t in tasks.items()})
            check(
                s == revival.check_run(directory, parent, child)
                and data["reader"] == journal.fingerprint(peer.BINARY),
                "changed source",
            )
    return data


def verify(data, timing=False):
    evidence = read(revival.RESULT)
    if timing:
        check(data["alignment"] == fingerprint(read(alignment.RESULT)), "unmatched timing probe")
    check(data["source"] == fingerprint(evidence), "different source")
    for result, trial in zip(data["trials"], evidence["trials"], strict=True):
        check(set(result) == ({"Ecount"} if timing else set(ARMS)), "missing arm")
        for arm, modes in result.items():
            active = modes["active"]
            check(
                set(modes) == set(TIMING_MODES if timing else MODES)
                and active == modes["restore" if arm == "Ecount" else "mute"]
                and active["votes"] == active["fixed"] == trial["predictions"][arm]["brightness"]
                and sum(map(sum, active["spikes"]))
                == trial["readouts"]["arms"][arm]["brightness"]["spikes"]["core"]
                and sum(map(sum, active["abs_change"])) == 0,
                "sham or repeated probe mismatch",
            )
            for mode, row in modes.items():
                total, change = (np.asarray(row[k]) for k in ("spikes", "abs_change"))
                baseline = np.asarray(active["spikes"])
                check(
                    total.shape == change.shape == (rate.SIZE, 2)
                    and np.all(abs(total - baseline) <= change)
                    and np.all(change <= total + baseline)
                    and np.all((change - total + baseline) % 2 == 0),
                    "impossible change in cell counts",
                )
                check(len(row["votes"]) == len(row["fixed"]) == rate.SIZE, "unexpected test size")
                scores = [info.stats(row[k])["correct"] for k in ("votes", "fixed")]
                tails = [
                    info.paired_gain(active[k], row[k])["swap_tail"] for k in ("votes", "fixed")
                ]
                print(
                    trial["summary"]["from"],
                    arm,
                    mode,
                    int(total.sum()),
                    int(change.sum()),
                    int((change > 0).sum()),
                    *scores,
                    *tails,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "RUN"))
    parser.add_argument("--build", action="store_true")
    parser.add_argument(
        "--timing",
        action="store_true",
        help="compare mean displaced weights on the Ecount recipient",
    )
    args = parser.parse_args()
    output = TIMING_RESULT if args.timing else RESULT
    if args.build:
        peer.build()
    data = collect(*args.collect, timing=args.timing) if args.collect else read(output)
    verify(data, timing=args.timing)
    if args.collect:
        journal.store(output, data)
