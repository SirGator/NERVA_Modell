"""H169. Did a changed rate affect any motor while the second course was running?"""
import argparse
import gzip
import json
from pathlib import Path

from observatory import journal
from .audit import require
from . import passive_network, repeat_lesson as course, tail_motor
from .terminal_audit import read


def compare(folder):
    saved = read(folder/"course.json")
    require(saved["protocol"]=="H169" and saved["source"]==journal.fingerprint(Path(course.__file__)),
            "course source")
    for arm in course.ARMS:
        data,ends = [],[]
        for mode in course.MODES:
            f = folder/f"{arm}-{mode}.nvm"
            path = f.with_suffix(".json.gz")
            item = saved["results"][arm][mode]
            require(journal.fingerprint(path)==item["trace"],"trace")
            data.append(json.loads(gzip.decompress(path.read_bytes())))
            ends.append(tail_motor.header(f,item["endpoint"]))
        require(len(data[0])==96,"second course")
        changes = signs = windows = spikes = proposals = charge = 0
        for a,b in zip(*data,strict=True):
            left,right = a["net"],b["net"]
            require(a["index"]==b["index"] and a["sensor"]==b["sensor"]
                    and passive_network.upstream(left)==passive_network.upstream(right),"upstream")
            count = 0
            for x,y in zip(left["dendritic"]["current"],right["dendritic"]["current"],strict=True):
                changes += x!=y
                count += (x<0)!=(y<0)
            signs += count
            windows += count>0
            for u,v in zip(left["bins"],right["bins"],strict=True):
                spikes += u["motor"]!=v["motor"]
                charge += u["relay"]!=v["relay"]
            proposals += left["keys"]!=right["keys"]
        print(arm,dict(currents=changes,rates=signs,windows=windows,charge_ticks=charge,
                       spike_ticks=spikes,proposals=proposals,same_end=ends[0]==ends[1]))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    compare(cli.parse_args().folder.resolve())
