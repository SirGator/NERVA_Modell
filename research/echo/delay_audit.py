"""E9d. Reconstruct delayed visual teaching, repeated firing and the motor voltage offline."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import field_audit as field
from . import lesson_audit as lesson
from . import marker_audit as marker
from . import marker_compare as previous
from . import mixed_audit as mixed
from .audit import require
from .command_audit import update, visual_change
from .lesson import process
from .transfer_audit import WINDOW, archive, camera, restore

LEADS = (300,700,999,1000,1200,3000)
LIVE = 1200


def valid(lead):
    require(type(lead) is int and lead in LEADS,"unregistered display time")


def schedule(meta,rows):
    require(meta.get("delay") is True and meta.get("lead")==LIVE,"unexpected live delay")
    return marker.schedule(meta,rows)


def sensory(views,lead):
    """Advance the refractory clock only when the sensor actually fires."""
    valid(lead)
    fired,spikes = {},[]
    for dt,cells in zip((0,lead,lead+300),views,strict=True):
        require(len(cells)==len(set(cells)) and all(0<=c<field.COPY for c in cells),"bad sensor list")
        for cell in cells:
            if dt>=fired.get(cell,0):
                fired[cell] = dt+1000
                spikes.append((dt,cell))
    return spikes


def check_impulses(r,views,result,outgoing,lead=LIVE):
    """Reconstruct every direct, fixed-projection and action impulse."""
    if r["phase"]!="lesson":
        return marker.check_impulses(r,views,result,outgoing)
    net = r["net"]
    start = net["start"]
    require(net["views"]==views and net["active"]==views[1] and net["consequence"]==result,
            f"retinal channels at {r['i']}")
    direct = [(start+t,s) for t,s in sensory(views,lead)]
    direct.extend((start+lead+7700,s) for s in result)
    hidden = field.field_spikes(outgoing,direct)
    copies = [] if r["port"] is None else [(start+lead+420,field.COPY+r["port"])]
    require(sorted(map(tuple,net["spikes"]))==sorted(direct+hidden+copies),
            f"direct, field or copy spike at {r['i']}")
    return hidden


def transmission(r,state,carry,lead):
    """An arrival uses the weight at emission. Only a later emission can see that update."""
    valid(lead)
    net = r["net"]
    sample = net["start"]+lead+320
    currents = [defaultdict(list),defaultdict(list)]
    for p,t,weight in carry:
        currents[p][t].append(weight)
    first,changed,repeated = {},0,0
    for t,s in sorted(net["spikes"]):
        if t+10>sample:
            break
        require(s<field.COPY or s>=field.EXTRA,"copy before decision")
        if s in first:
            # At most two impulses can precede this choice. The observation
            # resolving a candidate arrives after the choice, never in between.
            require(t-first[s]>=1000 and first[s]==net["start"]+(10 if s>=field.EXTRA else 0),
                    "unexpected repeated impulse")
            repeated += 1
        for p in (0,1):
            key = s,p
            if key not in state.edges:
                continue
            weight = state.edges[key]
            if s in first and key in state.pending:
                last,confirmed = state.pending[key]
                require(first[s]-last>=1000,"overlapping past impulse")
                new = update(weight,confirmed)
                changed += new!=weight
                weight = new
            currents[p][t+10].append(weight)
        first[s] = t
    drive = [lesson.potential(c,sample) for c in currents]
    require(drive==net["drive"],f"independent motor readout at {r['i']}")
    return dict(repeated_sources=repeated,changed_transmissions=changed)


def motor(r,state,carry,lead=LIVE):
    """Do not advance learning here. Only the continuation invokes state.advance()."""
    if r["phase"]!="lesson":
        return field.motor(r,state.edges,carry)
    transmission(r,state,carry,lead)
    return []


class Numerical(previous.Numerical):
    """The same geometry, blind tests and free phase as E9c with a separate lesson clock."""
    def __init__(self,table,binary,images,texts,lead=LIVE,*,width=field.WIDTH,wiring=field.WIRING):
        valid(lead)
        super().__init__(table,binary,images,texts,width=width,wiring=wiring)
        self.lead = lead

    def packet(self,item,state,phase,start,carry,*,cue="",text="",example=""):
        if phase!="lesson":
            return super().packet(item,state,phase,start,carry,cue=cue,text=text,example=example)
        net = item["net"]
        require((net["start"],net["end"])==(start,start+WINDOW-1),"wrong lesson time")
        row = dict(item,i=start,phase=phase,port=net["choice"])
        lesson.verify_motor(row,self.table)
        views = [self.sensors("",text),self.sensors("",cue),self.sensors(cue,cue+example)]
        result = self.sensors("",row["sent"] or "")
        check_impulses(row,views,result,self.outgoing,self.lead)
        self.totals.update(transmission(row,state,carry,self.lead))
        state.advance(net)
        require(net["neurons"]==field.EXTRA+self.width and net["synapses"]==len(self.fixed)+len(state.edges)
                and net["edges"]==[sum(p==i for s,p in state.edges) for i in (0,1)],"different topology")
        self.totals.update(lesson=1,potentials=2,spikes=len(net["spikes"]))
        return []


def volleys(rows,lead=LIVE):
    """Report each displayed change separately, including channels available again."""
    groups = {}
    for r in rows:
        if r["phase"]!="lesson":
            continue
        net = r["net"]
        text = r["feedback"]["text"] if r["feedback"] else None
        key = text,r["cue"],r["example"]
        counts = Counter(t-net["start"] for t,s in net["spikes"] if s<field.COPY or s>=field.EXTRA)
        direct = Counter(t for t,s in sensory(net["views"],lead))
        waves = {}
        for label,lag,cells in zip(("marker","cue","example"),(0,lead,lead+300),net["views"],strict=True):
            require(counts[lag]==direct[lag],"bad retinal timing")
            waves[label] = dict(channels=len(cells),refractory=len(cells)-direct[lag],
                                sensory_spikes=direct[lag],field_spikes=counts[lag+10])
        entry = groups.setdefault(key,dict(text=text,cue=r["cue"],example=r["example"],waves=waves,indices=[]))
        require(entry["waves"]==waves,"inconsistent responses to identical displays")
        entry["indices"].append(r["i"])
    return list(groups.values())


def pixels(meta,rows,images,reference,outgoing):
    """Use the original terminal frames even for changes never accompanied by a demonstration."""
    lead = meta["lead"]
    texts,changes,active_field = {},{},set()
    counts = defaultdict(Counter)

    def active(a,b):
        if (a,b) not in changes:
            changes[a,b] = visual_change(images[a],images[b])["sensors"]
            require(bool(changes[a,b])==(a!=b),"invisible change")
        return changes[a,b]

    for r in rows:
        cue = r["cue"]
        text = r["feedback"]["text"] if r["feedback"] else ""
        for key,s in (("before",""),("after",text),("stimulus",cue),
                      ("demonstration",cue+(r["example"] or "")),("answer",r["sent"] or "")):
            require(reference[s]==r[key],f"changed {key} image at {r['i']}")
            texts[s] = r[key]
        b,a,c,d,e = (r[key] for key in ("before","after","stimulus","demonstration","answer"))
        views = [active(b,a),active(b,c),active(c,d)]
        hidden = check_impulses(r,views,active(b,e),outgoing,lead)
        active_field.update(s for t,s in hidden)
        readout = r["net"]["start"]+(lead+320 if r["phase"]=="lesson" else 620)
        pre = sum(t<=readout for t,s in hidden)
        counts[r["arm"]+"/"+r["phase"]].update(dict(pre_choice=pre,consequence=len(hidden)-pre))
    require(set(images)==set(texts.values()) and len(images)==len(texts)
            and texts[""]==meta["blank"],"ambiguous or missing frame")
    grid = mixed.cursor.cursor_grid(texts,images)
    grid["cursor_x"] = [grid["origin"][0]+j*grid["width"] for j in range(4)]
    cues = {s:active(texts[""],texts[s]) for s in mixed.probes(meta["seed"])}
    channels = {s:active(texts[""],texts[s]) for s in "pq"}
    totals = sum(counts.values(),Counter())
    return dict(displays=texts,grid=grid,cue_channels=cues,distinct_maps=len(set(map(tuple,cues.values()))),
                training_volleys=volleys(rows,lead),marker_channels=channels,
                shared_channels=len(set(channels["p"]) & set(channels["q"])),
                field=dict(cells=len(active_field),spikes=sum(totals.values()),by_block=counts,**totals))


def ancestry(root,name,folder,meta):
    """Match both journals, all x0 copies and derive the pending local updates from E9b."""
    state = field.Plasticity()
    texts = {}
    expected = meta["checkpoints"]["x0"]
    require(journal.fingerprint(folder/"x0.nvm")==expected,"different initial checkpoint")
    original = journal.fingerprint(root/"echo-field")
    for group,key in (("field","parent_journal"),("marker","reference_journal")):
        path = root/group/name
        info,rows = archive(path,original)
        report = json.loads((path.parent/f"audit-{meta['seed']}.json").read_text())
        require(report["journal"]==info["hashes"]["journal.jsonl"]==meta[key]
                and report["binary"]==original and report["seed"]==meta["seed"]
                and all(meta[k]==info[k] for k in ("iso","seed","layout","hidden","wiring","blank","templates"))
                and report["checkpoints"]["x0"]["sha256"]==expected==info["checkpoints"]["x0"]
                and journal.fingerprint(path/"x0.nvm")==expected,"inconsistent starting point")
        if group=="field":
            field.schedule(info,rows)
            for r in rows[:68]:
                state.advance(r["net"])
        else:
            marker.schedule(info,rows)
            require(info["parent_journal"]==meta["parent_journal"],"different E9c ancestry")
        for text,sha in report["pixels"]["displays"].items():
            require(texts.setdefault(text,sha)==sha,"different reference frame")
    return state,texts


def replay(check,folder,work,meta,rows,history):
    parent = folder/"x0.nvm"
    graphs = {"x0":check.inspect(parent,meta["checkpoints"]["x0"],history)}
    for arm in marker.ARMS:
        state = previous.copy_state(history)
        target = work/(arm+".nvm")
        for phase in ("lesson","blind"):
            learn = phase=="lesson"
            source,dest = (parent,target) if learn else (target,None)
            end = state.end
            with process(check.binary,source,phase,dest,field=(field.WIDTH,field.WIRING),
                         lead=check.lead if learn else None) as (decide,observe,_):
                for r in rows:
                    if r["arm"]!=arm or r["phase"]!=phase:
                        continue
                    lesson.replay_turn(r,check.images,check.texts,check.table,decide,observe)
                    text = r["feedback"]["text"] if r["feedback"] else ""
                    check.packet(r,state,phase,end+1,[],cue=r["cue"],text=text,example=r["example"] or "")
                    end += WINDOW
            require(journal.fingerprint(source)==graphs[source.stem]["sha256"],"changed original state")
            if learn:
                digest = meta["checkpoints"][arm]
                require(journal.fingerprint(folder/target.name)==digest,"different saved graph")
                graphs[arm] = check.inspect(target,digest,state)
    return graphs


def no_marker_control(rows,reference,lead):
    """Measure agreement in N without requiring the experiment to produce the same choices."""
    counts = {}
    for phase in ("lesson","blind"):
        def branch(source):
            return [r for r in source if r["arm"]=="N" and r["phase"]==phase]
        delta = lead-300 if phase=="lesson" else 0
        same = dict(windows=0,images=0,drive=0,choice=0,aligned_net=0)
        for actual,old in zip(branch(rows),branch(reference),strict=True):
            require(actual["j"]==old["j"] and actual["cue"]==old["cue"],"different control trial")
            spikes = [[t+delta,s] for t,s in old["net"]["spikes"]]
            same["windows"] += 1
            same["images"] += all(actual[k]==old[k] for k in ("before","after","stimulus","demonstration"))
            same["drive"] += actual["net"]["drive"]==old["net"]["drive"]
            same["choice"] += actual["sent"]==old["sent"]
            same["aligned_net"] += actual["net"]==dict(old["net"],spikes=spikes)
        counts[phase] = dict(offset_us=delta,**same)
    return counts


def audit(lab,name):
    root = lab/"09"
    binary,folder = root/"echo-delay",root/"delay"/name
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = marker.device(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    history,texts = ancestry(root,name,folder,meta)
    control = no_marker_control(rows,list(journal.entries(root/"marker"/name)),meta["lead"])
    with TemporaryDirectory() as temp:
        work = Path(temp)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        check = Numerical(table,binary,images,texts,meta["lead"])
        visual = pixels(meta,rows,images,texts,check.outgoing)
        clock["markers"] = marker.marker_video(folder,actions["marker_windows"],images,visual,clock["frames"])
        states = replay(check,folder,work,meta,rows,history)
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],lead=meta["lead"],
                parent_journal=meta["parent_journal"],reference_journal=meta["reference_journal"],
                journal=meta["hashes"]["journal.jsonl"],units=meta["units"],hidden=meta["hidden"],
                wiring=meta["wiring"],checkpoints=states,device=actions,camera=clock,pixels=visual,
                no_marker_control=control,
                markers={a:Counter(r["feedback"]["text"] for r in rows if r["arm"]==a and r["feedback"])
                         for a in marker.ARMS},
                demonstrations=Counter(r["arm"] for r in rows if r["example"]),
                motor={k:check.totals[k] for k in ("potentials","repeated_sources","changed_transmissions")},
                replay=Counter(r["phase"] for r in rows))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=previous.NAMES)
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
