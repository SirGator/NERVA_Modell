"""H210. Replay an intact million-cell model. Stop attributing behavior at the first new output."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import evidence_build as build, live_contacts as optical, terminal_audit as k
from .hundred import budget, process
from .hundred_audit import exact
from .local_build import comparable
from .sequence_origin import archive, raster


class Guarded(optical.LiveContacts):
    """Empty input still contributes to the measured drive and copy inhibition."""
    def step(self, active, copied):
        if not active:
            return None
        return super().step(active,copied)


def field(start,tick):
    path = optical.LivePathway()
    model,path.last,path.spikes = optical.history(start,tick)
    path.model = Guarded()
    path.model.w[:],path.model.on[:] = model.w,model.on
    return path


def comparison(prior, records):
    """A proposal is externalized only in a free window, even after an earlier divergence."""
    changes = [r for r in records if r["actual"]!=r["alternate"] and r["free"]]
    return dict(comparable=prior, first=(changes[0] if prior and changes else None),
                complete=prior and not changes, differing_on_fixed_inputs=len(changes),
                changed_blocked=sum(not r["free"] and r["actual"]!=r["alternate"] for r in records))


def validate(output, row, expected):
    old = row["net"]
    require(output["local"]==dict(expected,coupled=True), "visual contacts or local timing")
    # The recurrent core receives exactly the recorded incoming stream in this
    # diagnostic. The only possible downstream changes are relay and motor.
    require(output["visual_trace"]==old["visual_trace"] and len(output["bins"])==32,"sensor trace")
    for j,(a,b) in enumerate(zip(output["bins"],old["bins"],strict=True)):
        relay = [int(1<=j<=8 and i in expected["fired"]) for i in range(len(k.PORTS))]
        require(a["relay"]==relay and a.keys()==b.keys() and
                all(a[q]==b[q] for q in a if q not in ("us","motor","relay","current")),
                "relay or upstream discrepancy")
    if row["arm"].startswith("clean"):
        require(exact(output,old),"negative control")


def execute(tmp, root, source, study, phase, run, batch, start, dest, tick, peak):
    model = field(start,tick)
    observations = []
    guard = budget(root,k.N,study["dims"],peak)
    screen = tmp/"sensor.ppm"
    with process(root/run["binary"],k.N,start,dest,expected_tick=tick) as (info,query):
        for row in batch:
            journal.restore_frame(source/phase,row["sensor"],screen)
            net = query(screen,row["executed"])
            expected = model.sample(raster(source/phase,row),row["executed"],phase=="train")
            validate(net,row,expected)
            old,local = row["net"],net["local"]
            observations.append(dict(i=row["i"],slot=row["slot"],free=row["role"]=="own",
                actual=old["keys"],alternate=net["keys"],copy=row["executed"],
                skipped=bool(phase=="train" and row["executed"] and not local["active"]),
                changed_drive=old["local"]["drive"]!=local["drive"],
                old_fired=old["local"]["fired"],new_fired=local["fired"],
                changed_motor=old["motor"]!=net["motor"]))
    require(info["peak"]<guard["reserve"],"memory budget")
    optical.check_state(dest,tick+32*len(batch),model)
    return observations, max(info["peak"],peak), model


def replay(root,phase):
    study = build.verify(root)
    source = root.parent/"H209"
    runs,audit,rows = archive(source,phase)
    require(audit["windows"]==len(rows)==(272 if phase=="train" else 408),"coverage")
    probe = root.parent/"setup-H209/contacts.json"
    controls = k.read(probe)
    require(controls["audit"]==journal.fingerprint(source/"train/audit.json"),"contact audit")
    reference = journal.fingerprint(root/"study.json")
    states = {"start.nvm":dict(complete=True,sha256=study["parent"]["sha256"])}
    if phase=="tests":
        train = k.read(root/"train/replay.json")
        require(train["study"]==reference and train["source"]==journal.fingerprint(Path(__file__)),
                "changed training run")
        states.update(train["endpoints"])
    folder = root/phase
    require(not folder.exists(),"preserve previous runs")
    (folder/"states").mkdir(parents=True)
    records,ends = [],{}
    peak = 0
    with TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        for run in runs:
            first,n,tick = run["first"],run["count"],run["tick"]
            start,dest = root/run["old"],root/run["save"]
            prior = states[run["old"]]
            require(first==len(records) and journal.fingerprint(start)==prior["sha256"] and
                    run["after"]==audit["endpoints"][run["save"]]["sha256"]==
                    journal.fingerprint(source/run["save"]),"checkpoint provenance")
            batch = rows[first:first+n]
            seq,peak,model = execute(tmp,root,source,study,phase,run,batch,start,dest,tick,peak)
            digest = journal.fingerprint(dest)
            record = comparison(prior["complete"],seq)
            require(comparable(dest)[1]==comparable(source/run["save"])[1],"recurrent core diverged")
            if run["arm"].startswith("clean"):
                require(digest==run["after"], "unperturbed checkpoint")
            if phase=="train":
                ref = controls["arms"][run["arm"]]["endpoints"][str(4*(run["part"]+1))]["skip_empty"]
                require(optical.base.digest(model.model.w)==ref["weights"] and
                        optical.base.digest(model.model.on)==ref["mask"],"independent fixed-input projection")
                if run["arm"]=="erase" and run["part"]==0:
                    cut = next(i+1 for i,e in enumerate(seq) if e["skipped"])
                    mid = tmp/"pause.nvm"
                    a,peak,_ = execute(tmp,root,source,study,phase,run,batch[:cut],start,mid,tick,peak)
                    b,peak,_ = execute(tmp,root,source,study,phase,run,batch[cut:],mid,tmp/"joined.nvm",
                                       tick+32*cut,peak)
                    require(seq==a+b and digest==journal.fingerprint(tmp/"joined.nvm"),"resume")
                    record["resumed_after"] = cut
            record.update(sha256=digest,same=digest==run["after"])
            states[run["save"]] = ends[run["save"]] = record
            records.extend(seq)
            print(run["save"],record["complete"],record["first"],flush=True)
    require(len(records)==len(rows),"dropped windows")
    output = dict(protocol="H210",study=reference,phase=phase,source=journal.fingerprint(Path(__file__)),
                  audit=journal.fingerprint(source/phase/"audit.json"),contacts=journal.fingerprint(probe),
                  endpoints=ends,records=records)
    journal.store(folder/"replay.json",output)
    print("verified",len(rows),peak,journal.fingerprint(folder/"replay.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    args = cli.parse_args()
    replay(args.archive.resolve(),args.phase)
