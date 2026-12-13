"""H186. Recreate the first 240 MM steps and verify a restart against all 288."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from . import hundred, majority_course as course, majority_study as old, terminal_audit as k
from .audit import require
from .order_replay import memory

START = old.END - 48*32


def build(root):
    directory = root.parent
    source = directory/"H183"
    study = old.verify(source)
    artifacts = {}
    for binary in ("majority","signed"):
        require(not (root/binary).exists(), "preserve program")
        shutil.copy2(source/binary,root/binary)
        artifacts[binary] = journal.fingerprint(root/binary)
        require(artifacts[binary] == study["artifacts"][binary], "program")
    save = root/"start.nvm"
    require(not save.exists() and not (root/"prefix.json").exists(), "fresh start")
    with gzip.open(source/"MM.json.gz","rt") as stream:
        measured = json.load(stream)
    frames = [(folder,row) for folder,_,rows in course.inputs(directory) for row in rows]
    require(len(measured) == len(frames) == 288, "recording coverage")
    binary = root/"majority"
    peaks = []
    with TemporaryDirectory(dir=root.parent) as wd:
        tmp = Path(wd)
        for begin,end,start,dest in ((0,240,directory/"H156/start.nvm",save),
                                     (240,288,save,tmp/"final.nvm")):
            guard = hundred.budget(root,k.N,hundred.sizes(binary),max(peaks,default=0))
            tick = course.order_build.START + 32*begin
            with hundred.process(binary,k.N,start,dest,expected_tick=tick) as (info,query):
                for i in range(begin,end):
                    folder,r = frames[i]
                    m = measured[i]
                    require((r["i"],r["sensor"],r["executed"]) == (m["index"],m["sensor"],m["executed"]),
                            "MM input")
                    ppm = tmp/"sensor.ppm"
                    journal.restore_frame(folder,r["sensor"],ppm)
                    require(k.h.exact(query(ppm,r["executed"]),m["net"]), f"MM window {i}")
            require(0 < info["peak"] < guard["reserve"] and memory(dest).n == end,"course checkpoint")
            peaks.append(info["peak"])
            print(begin,end,peaks[-1],journal.fingerprint(dest),flush=True)
        require(journal.fingerprint(dest) == study["parents"]["MM.nvm"]["sha256"], "restart endpoint")
    artifacts["start.nvm"] = journal.fingerprint(save)
    journal.store(root/"prefix.json",dict(protocol="H186",source=journal.fingerprint(Path(__file__)),
                  reference=journal.fingerprint(source/"study.json"),artifacts=artifacts,peaks=peaks,
                  end=study["parents"]["MM.nvm"]["sha256"],tick=START,observations=240))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
