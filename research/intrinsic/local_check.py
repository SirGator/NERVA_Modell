"""H135. Verify the two optical pathways, every association and all local updates."""
import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import struct

import numpy as np
from observatory import journal, sensory_audit
from .audit import require
from . import local_build as build, pool_check as optical, phase_check
from .letter_optics import sensor
from .local_pattern import Contacts, observe, patterns, K, D
from .terminal_audit import PORTS, read


def history(path, tick):
    with path.open("rb") as f:
        _, size = struct.unpack("<8sI", f.read(12))
        require(size <= 32*2**20, "header size")
        head = json.loads(f.read(size))
    field = head.get("reentry")
    require("phase" not in head and head["tick"] == tick, "wrong origin")
    model = Contacts()
    if tick == build.START:
        require(field is None, "nonempty parent")
        return model, None, [0]*K
    w = np.asarray(field["weights"])
    require(w.shape == (K,D) and w.min() >= 0 and w.max() <= 4 and w.dtype.kind == "i", "contact strength")
    model.w[:] = w
    image = np.array(field["last"], dtype=np.int16).reshape(800,1280)
    require(image.min() >= 0 and image.max() <= 153, "raster")
    require(len(field["cells"]) == K, "population")
    for j,c in enumerate(field["cells"]):
        require((c["id"],c["params"]["membrane_tau_us"],c["threshold"],c["last_update"]) ==
                (1_012_346+j,20000,1,(tick-31)*10000), "relay identity")
    return model, image, [c["spike_count"] for c in field["cells"]]


def audit(root, phase):
    study = build.verify(root)
    folder = root/phase
    test = phase == "tests"
    meta = read(folder/"meta.json")
    require(meta["completed"] and meta["protocol"] == "H135" and meta["role"] == phase
            and meta["study"] == journal.fingerprint(root/"study.json") and
            meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl"), "incomplete study")
    rows = iter(journal.entries(folder))
    fan = optical.fanout().ravel().tolist()

    @lru_cache(maxsize=3)
    def load(path, digest, tick, magic):
        return (*optical.checkpoint(root/path,digest,magic.encode(),tick), None)

    results = []
    for run in meta["runs"]:
        profile = run["arm"][:-1] if test else run["arm"]
        before = run["tick"]
        after = before+32*run["count"]
        magic = build.MAGIC[profile]
        first = load(run["old"],run["before"],before,magic if before != build.START else "NV120S01")
        final = load(run["save"],run["after"],after,magic)
        model, last, spikes = history(root/run["old"],before)
        expected, image, counts = history(root/run["save"],after)
        batch = [next(rows) for _ in range(run["count"])]
        earlier = run["previous"]
        images = {}
        for j,r in enumerate(batch):
            require(r["i"] == run["first"]+j and r["executed"] == earlier and r["arm"] == run["arm"], "motor history")
            rgb = sensor(folder,r)
            gray = rgb.sum(2,dtype=np.int16)
            images[r["image"],r["sensor"]] = sensory_audit.features(rgb,optical.SIDE)["gray"]
            copied = PORTS.index(earlier[0]) if earlier else None
            expected_local = observe(model,patterns(last,gray),copied,not test)
            fired = expected_local["fired"]
            coupled = profile == "coupled"
            require(r["net"]["local"] == dict(expected_local,coupled=coupled), f"local state {r['i']}")
            for i in fired:
                spikes[i] += 1
            for t,b in enumerate(r["net"]["bins"]):
                require(b["copy"] == [j == copied and t == 0 for j in range(K)] and
                        b["relay"] == [int(coupled and 1 <= t <= 8 and j in fired) for j in range(K)],
                        "feedback or motor link")
            earlier, last = r["sent"], gray
        require(earlier == run["pending"] and np.array_equal(last,image) and np.array_equal(expected.w,model.w)
                and counts == spikes, "local endpoint")
        optics = phase_check.sensory("poisson",batch,before,first,final,lambda a,b:images[a,b],fan)
        results.append(dict(arm=run["arm"], after=run["after"], contacts=int(np.count_nonzero(expected.w)),
                            spikes=counts, **optics))
        print(run["arm"],run["part"],results[-1]["contacts"],sum(spikes),optics["planes"],flush=True)
    require(next(rows,None) is None and len(results) == (16 if test else 4), "unattached data")
    return dict(protocol="H135", role=phase, manifest=journal.fingerprint(folder/"meta.json"),
                sources={p:journal.fingerprint(Path(__file__).with_name(p))for p in
                         ("local_check.py","local_pattern.py","phase_check.py","pool_check.py")},runs=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    args = cli.parse_args()
    folder = args.archive.resolve()
    journal.store(folder/args.phase/"sensors.json", audit(folder,args.phase))
