"""I01 offline verification. Reads private recordings and never opens a guest connection."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from observatory import journal
from .run import plan, reset_key, settings, STEPS


def require(ok, label):
    if not ok:
        raise ValueError(label)


def decode(path):
    with Image.open(path) as image:
        require(image.size == (1280, 800) and image.mode == "RGB", "unexpected screen")
        rgb = np.asarray(image)
    # Independent reading of the eight centres, never fed back to the process.
    positions = []
    for x in (280, 760):
        colours = [tuple(rgb[j, i]) for i, j in ((x, 283), (x+240, 283), (x+240, 483), (x, 483))]
        require(colours.count((134, 245, 220)) == 1 and colours.count((43, 74, 93)) == 3, "bad board")
        positions.append(colours.index((134, 245, 220)))
    # Match the order of the single-precision area sums in vision_encoder.rs.
    r, g, b = rgb.astype(np.float32).transpose(2, 0, 1)
    lum = (np.float32(.2126)*r + np.float32(.7152)*g + np.float32(.0722)*b) / np.float32(255)
    blocks = lum.reshape(16, 50, 16, 80).transpose(0, 2, 1, 3).reshape(16, 16, -1)
    rates = blocks.cumsum(axis=2, dtype=np.float32)[:, :, -1]/np.float32(4000)
    return tuple(positions), rgb, rates.astype(np.float64)


def exposure(images):
    decoded = {k: decode(v) for k, v in images.items()}
    mapping = {k: v[0] for k, v in decoded.items()}
    require(len(set(mapping.values())) == len(images), "additional changes outside tile state")
    pixels, magnitude, sums, on = set(), set(), set(), set()
    for pos, img, rate in decoded.values():
        sums.add(float(rate.sum()))
        for new, other, new_rate in decoded.values():
            if sum(i != j for i, j in zip(pos, new)) == 1:
                pixels.add(int(np.any(img != other, axis=2).sum()))
                magnitude.add(float(np.abs(rate-new_rate).sum()))
                on.add(int(np.count_nonzero(rate-new_rate)))
    return mapping, dict(screens=len(images), changed_pixels=sorted(pixels), gray_sum=sorted(sums),
                         gray_change=sorted(magnitude), gray_cells=sorted(on))


def check_guest(rows, mapping, events):
    events = iter(events)
    last = 0

    def event(kind, values, start, end, origin="extern"):
        nonlocal last
        e = next(events, None)
        require(e is not None and (e["origin"], e["type"], e["values"]) == (origin, kind, values)
                and start <= e["t"] <= end and e["t"] >= last, f"physical event after {last}")
        last = e["t"]

    event("abs", [32500, 32500], 0, rows[0]["t"])
    previous = 0
    histories = {}
    for trial, (arm, seed, n, cycle) in enumerate(plan()):
        batch = rows[trial*STEPS:(trial+1)*STEPS]
        for keys in ([reset_key(seed, cycle)], []):
            event("keys", keys, previous, batch[0]["t"])
        event("handover", [trial], previous, batch[0]["t"])
        noise = random.Random(1903+int(seed == 73))
        random_keys = random.Random(8100+seed)
        pos, previous_keys = [0, 0], []
        for j, r in enumerate(batch):
            require((r["trial"], r["slot"], r["arm"], r["seed"], r["cells"], r["cycle"]) ==
                    (trial, j, arm, seed, n, cycle), "condition or index")
            require(r["executed"] == previous_keys and r["sent"] in ([], ["a"], ["d"]), "feedback")
            require(mapping[r["image"]] == tuple(pos), f'unexpected screen at {r["i"]}')
            upper = batch[j+1]["t"] if j+1 < STEPS else r["final_t"]
            require(previous <= r["t"] <= r["decided"] <= upper, "decision time")
            if arm == "random":
                require(r["sent"] == [random_keys.choice(("a", "d"))] and r["motor"] is None, "control")
            if r["sent"]:
                for keys in (r["sent"], []):
                    event("keys", keys, r["decided"], upper, "random" if arm == "random" else "neuronal")
                key, = r["sent"]
                k = int(key == "d")
                pos[k] = (pos[k]+(1 if key == cycle else noise.choice([1, 2, 3]))) % 4
            previous_keys = r["sent"]
            previous = upper
        require(mapping[batch[-1]["final_image"]] == tuple(pos), "final display")
        histories[arm, seed, n, cycle] = batch
    require(next(events, None) is None, "additional device input")
    first = []
    for (arm, seed, n, cycle), a in histories.items():
        if cycle == "d":
            continue
        b = histories[arm, seed, n, "d"]
        def difference(field):
            return next((i for i in range(STEPS) if a[i][field] != b[i][field]), STEPS)
        img, sent = difference("image"), difference("sent")
        require(img <= sent, "action difference before image contrast")
        first.append(dict(arm=arm, seed=seed, cells=n, image=img, choice=sent))
    return first


def unpack(file):
    return json.loads(gzip.decompress(file.read_bytes()))


def replay(folder, images, rows, tmp):
    first = rows[0]
    trial, arm = first["trial"], first["arm"]
    config = settings(arm, first["seed"], first["cells"])
    checkpoint = tmp/f"{trial}.nvm"
    source = folder/"states"/str(trial)
    header = unpack(source.with_suffix(".json.gz"))
    metrics = []
    with journal.process(config, save_model=checkpoint) as (h, query, _):
        require(header == dict(header=h, config=config), "model settings")
        for r in rows:
            net = unpack(folder/"net"/(str(r["i"])+".json.gz"))
            observed = query(dict(frame=str(images[r["image"]]), feedback=r["executed"]))
            del net["model_us"], observed["model_us"]
            require(observed == net and net["identical"] and net["motor"] == r["motor"] and
                    net["keys"] == r["sent"], f'replay failed at {r["i"]}')
            metrics.append(dict(spikes=net["spikes"], movement=net["movement"],
                                formed=len(net["growth"]), removed=len(net["pruned"]),
                                synapses=net["synapses"], omitted=net["omitted"],
                                homeostasis=net["homeostasis"], spike_bins=sum(sum(x[-1]) for x in net["regions"])))
    digest = journal.fingerprint(checkpoint)
    require(digest == journal.fingerprint(source.with_suffix(".nvm")), "terminal checkpoint mismatch")
    return dict(trial=trial, arm=arm, seed=first["seed"], cells=first["cells"], state=digest,
                windows=len(rows), final_synapses=metrics[-1]["synapses"],
                totals={k: sum(m[k] for m in metrics) for k in metrics[0] if k != "synapses"})


def audit(folder):
    meta = json.loads((folder/"meta.json").read_text())
    require(meta.get("completed") and meta["binary"] == journal.fingerprint() and
            meta["protocol"] == "I01" and meta["plan"] == list(map(list, plan())), "incomplete or wrong run")
    for f in ("actions.jsonl", "clock.jsonl", "journal.jsonl", "guest.mp4"):
        require(journal.fingerprint(folder/f) == meta["hashes"][f], f)
    rows = list(journal.entries(folder))
    require(len(rows) == STEPS*len(plan()), "length")
    events = [json.loads(s) for s in (folder/"actions.jsonl").read_text().splitlines()]
    clocks = [json.loads(s) for s in (folder/"clock.jsonl").read_text().splitlines()]
    frames = 0
    for c in clocks:
        require(c["frame"] == frames+c["repeated"] and c["fps"] == 10 and
                c["start"] == meta["clock"] and c["repeated"] >= 0, "camera")
        frames = c["frame"]+1
    require(clocks[0]["captured"] <= rows[0]["t"] and clocks[-1]["captured"] >= rows[-1]["final_t"], "film")
    with TemporaryDirectory() as work:
        tmp = Path(work)
        images = {}
        for r in rows:
            for field in ("image", "final_image"):
                if field in r and r[field] not in images:
                    path = tmp/f"frame{len(images)}.ppm"
                    journal.restore_frame(folder, r[field], path)
                    images[r[field]] = path
        mapping, board = exposure(images)
        first = check_guest(rows, mapping, events)
        with ThreadPoolExecutor(max_workers=4) as executor:
            jobs = [executor.submit(replay, folder, images, rows[i:i+STEPS], tmp)
                    for i in range(0, len(rows), STEPS) if rows[i]["arm"] != "random"]
            runs = [job.result() for job in jobs]
        return dict(board=board, first=first, runs=runs, frames=frames, repeated=frames-len(clocks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), indent=2))
