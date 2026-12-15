"""One continuous ABC episode and physical interventions on six output electrodes."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import random

from generalization import native
from observatory import journal
from .inputs import BINARY, PAIRS, calibrate, read, setup

ARMS = ("regulated", "frozen", "compact")
SEED = 737


def choose(response):
    # Six disjoint recording pools. Abstain on ties or silence.
    counts = [0] * 6
    for t, cell in response["spikes"]:
        if 2500 <= t < 16000 and 320 <= cell < 512:
            counts[cell % 6] += 1
    return counts.index(max(counts)) if counts.count(max(counts)) == 1 else None


def live(guest, archive, folder):
    from generalization import debian
    from observatory import classroom, file_choice as bench

    debian.require_branch(guest)
    size, data = read(archive)
    doses = calibrate(size, data)
    meta = dict(snapshot=debian.lab.BASE, iso=(guest / "iso.sha256").read_text().split()[0],
                seed=SEED, doses=doses, source=journal.fingerprint(Path(__file__)),
                native=journal.fingerprint(BINARY))
    rng = random.Random(SEED)
    with bench.record(guest, folder, debian.lab.BLANK) as (device, _, take, tmp), \
            (folder / "journal.jsonl").open("x") as log, ExitStack() as stack:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        systems = {a: stack.enter_context(native.process(BINARY, folder, tmp)) for a in ARMS}
        meta["start"] = {a: send("start", setup=setup(SEED, a, size, doses)) for a, send in systems.items()}
        debian.setup(device, "base")
        base = before = debian.snap(take, folder, tmp)

        def transition(kind, motor, keys, intervention="none"):
            nonlocal before
            if keys:
                if keys != ["ctrl", "u"] and (len(keys) != 1 or keys[0] not in PAIRS):
                    raise ValueError("outside unsubmitted alphabet")
                device.tap(keys, kind)
            after = debian.snap(take, folder, tmp)
            frame = systems["regulated"]("encode", frames=[before, after])
            if any(frame[k] != size[k] for k in size):
                raise ValueError("display changed dimensions")
            if (not keys and after != before) or (kind == "clear" and after != base):
                raise ValueError("unexpected external event")
            if keys and after == before and kind != "clear":
                raise ValueError("missing physical effect")
            response = {a: send("step", stimulus=frame["stimulus"], motor=motor, plastic=a != "frozen")
                        for a, send in systems.items()}
            row = dict(kind=kind, motor=motor, keys=keys, intervention=intervention,
                       frames=[before, after], response=response)
            print(journal.compact(row), file=log, flush=True)
            before = after
            return response["regulated"]

        def clear():
            transition("clear", None, ["ctrl", "u"])

        for block in range(3):
            for _ in range(3):
                for i in rng.sample([2*block, 2*block+1], 2):
                    transition("demonstrator", i, [PAIRS[i]])
                    clear()
            meta["ABC"[block]] = {a: send("inspect") for a, send in systems.items()}
        # Six sequences covering all orders of the three blocks, never presented together.
        for sequence in ("icw", "mgx", "xiw", "cgm", "wix", "gcm"):
            for key in sequence:
                transition("sequence", PAIRS.index(key), [key])
            clear()
        for mode in rng.sample(["copy", "omit", "swap"]*6, 18):
            cue = PAIRS[rng.randrange(6)]
            answer = transition("cue", None, [cue])
            motor = choose(answer)
            keys = [] if motor is None or mode == "omit" else [PAIRS[motor ^ int(mode == "swap")]]
            transition("output", motor, keys, mode)
            clear()
        meta["end"] = {a: send("inspect") for a, send in systems.items()}
        if meta["end"]["frozen"] != meta["start"]["frozen"]:
            raise ValueError("frozen weights changed")
    debian.finish(folder, meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guest", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    live(args.guest.resolve(), args.archive, args.folder.resolve())
