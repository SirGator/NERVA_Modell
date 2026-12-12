"""H156. Seal physical setup and the pre-training comparison of all five task pairs."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import time

from observatory import instruction, journal
from . import order_desk as desk, cue_prepare, terminal_audit as k
from . import context_prepare, order_probe
from .audit import require


def documents(root):
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],sorted(meta["devices"]))==("H156","setup",k.DEVICES)
            and meta["completed"] and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("actions.jsonl","clock.jsonl","guest.mp4")}, "new task archive")
    blank = k.read(root.parent/"H105/setup/meta.json")["entries"][0]["before"]
    events = k.Events(folder,meta["clock"])
    last = meta["clock"]
    files = {blank+".png"}
    bands = []
    for i,entry in zip(range(20,30),meta["entries"],strict=True):
        goal = desk.TASKS[i]
        start,end = entry["start"],entry["end"]
        require((entry["index"],entry["task"],entry["name"],entry["before"])==
                (i,goal,desk.name(i),blank) and last<=start<end<=entry["stored"], "assignment")
        spaces,zoom = desk.settings(i)
        events.event("blank",[i],last,start)
        for _ in range(2):
            events.tap(["alt","tab"],last,start)
        for keys in (["alt","tab"],*[["ctrl","minus"]]*zoom,*instruction.keypresses(" "*spaces+goal),
                     ["ctrl","s"],["alt","tab"]):
            events.tap(keys,start,end)
        events.event("store",[entry["name"]],end,entry["stored"])
        last = entry["stored"]
        before,image = (k.pixels(folder,entry[name]) for name in ("before","image"))
        require(before[:k.BAND.start]==image[:k.BAND.start] and before[k.BAND.stop:]==image[k.BAND.stop:],
                "change outside document band")
        bands.append(image[k.BAND])
        files.add(entry["image"]+".png")
    events.finish()
    require(len(set(bands))==10 and {p.name for p in (folder/"frames").iterdir()}==files,
            "assignment collision or untracked image")
    return meta,bands


def receipt(root):
    meta,bands = documents(root)
    return dict(protocol="H156",manifest=journal.fingerprint(root/"setup/meta.json"),
                method=journal.fingerprint(Path(order_probe.__file__)),
                source=journal.fingerprint(Path(__file__)),iso=meta["iso"],
                bands=[sha256(b).hexdigest() for b in bands],results=order_probe.setup(root/"setup"))


def sealed(root):
    record = k.read(root/"comparison.json")
    require(record["receipt"]==receipt(root) and
            k.read(root/"setup/meta.json")["completed"]<=record["completed"]<=time.time(),"comparison")
    return record


def setup(root):
    from .order_bands import BANDS
    iso,bands,_,_ = context_prepare.setup(root.parent/"H149")
    meta,new = documents(root)
    record = sealed(root)
    require(meta["iso"]==iso and len(bands)==20 and record["receipt"]["bands"]==BANDS,
            "not the inspected setup")
    bands.extend(new)
    require(len(set(bands))==30,"repeated prompt")
    folder = root/"setup"
    camera = k.camera(folder,meta["clock"],meta["entries"][0]["start"],meta["entries"][-1]["end"])
    cue_prepare.video(folder,meta,camera,bands)
    return iso,bands,{},camera


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--seal",action="store_true")
    args = cli.parse_args()
    root = args.archive.resolve()
    if args.seal:
        path = root/"comparison.json"
        require(not path.exists() and not (root/"train").exists(),"preserve receipt and chronology")
        results = receipt(root)
        print(results,flush=True)
        journal.store(path,dict(receipt=results,completed=time.time()))
    else:
        print(setup(root)[3],flush=True)
