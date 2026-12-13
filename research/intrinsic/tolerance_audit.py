"""H276 and H277. Verify visual traces, per-cell eligibility and both visible answers."""
import argparse
from functools import partial
import os
from pathlib import Path
import numpy as np
from .audit import require
from . import tolerance_study as lab, bridge_check as check, wording_audit as old
from . import folder_audit as base, role_audit as role, sensory_tolerance as local
from . import shift_control, follow_lines
from .field_audit import Persistent
from .sequence_origin import raster
from .hundred_controls import memory_limit

PAIRS=(("Bannx","Xmint"),("Bannx","Ymint"),("Banny","Xmint"),("Banny","Ymint"),
       ("Briannax","Xmint"),("Briannax","Ymint"),("Briannay","Xmint"),("Briannay","Ymint"))
PLAN=tuple((j,q) for j in range(8) for q in ((49,50) if j%2==0 else (50,49)))


def transmission(net,inputs,layer,model,learned,counts,weights,previous,copy,extra,stop,limits):
    """Reconstruct the pooled projection before comparing the actual transmitted channels."""
    signals=net["local"]["active"]
    detected=base.effect_range.response(model.on,signals,"dual")
    temporal=base.ref.successor(weights,detected,previous,bool(signals),copy)
    require(net["successor"]==temporal,"successor prediction")
    sustained=temporal["quiet"] or temporal["held"]
    pred=base.anticipation_study.predict(layer,inputs,"tolerant",net["local"]["fired"])
    passed,record=local.restrict(pred,limits,0)
    require(net["tolerance"]==record,"different local evidence")
    before=set(passed).union(net["local"]["fired"],temporal["fired"])
    pred.update(fired=passed,relay=sorted(before.union(extra)),optical=detected,changes=[0]*4,
                **{f:learned[f] for f in ("afferents","contacts","confirmed")})
    require(net["prediction"]==pred,"projection or filtered relay")
    known=[v for v in inputs if layer.seen[v]>=2]
    q=base.quiet_study.respond(len(known),[sum(c[v]>=2 for v in known) for c in counts],"local",[0]*4)
    baseline=q["connected"] or sustained
    q["connected"]=baseline or stop
    require(net["quiet"]==q,"combined inhibition")
    return sustained,dict(new=sorted(set(extra)-before),concurrent=sorted(set(extra)&before),
                          prior_inhibition=baseline,extra_inhibition=stop and not baseline,
                          blocked=record["blocked"])


def validate_batch(root,run,start,end,rows,initial):
    grid,layer,model,learned,quiet,saved,weights,reader=initial
    limits=lab.k.read(root/'limits.json')['limits']
    role.old.check_field(root,run,rows,True)
    source=role.folder_build.Source(saved["source"])
    shared=[frozenset(row) for row in saved["required"]["shared"]]
    counts=saved["required"]["counts"]
    connected=run["arm"]=="joined"
    trace=Persistent(grid)
    trace.trace.quiet=saved["traces"]["quiet"]
    require(trace.snapshot()==saved["traces"],"unexpected initial trace")
    sustained=saved["successor"]["sustained"]
    evidence=[]
    for r in rows:
        gray=raster(root/"tests",r)
        net,copied=r["net"],bool(r["executed"])
        fields=role.spatial.fields(gray)
        projected,step=trace.advance(fields,bool(net["local"]["active"]),copied)
        require(step==net["trace"], "projection at "+str(r["i"]))
        previous,stop,_,_=role.ref.read(source,gray,fields,net,True,shared,counts)
        binding=reader.observe(gray,net,False,connected)
        signals=set(previous)
        if connected:
            signals.update(binding["fired"])
            stop=stop or binding["quiet"]
        sustained,contribution=transmission(net,role.spatial.pool(projected),layer,model,learned,quiet,
                                         weights,sustained,copied,signals,stop,limits)
        shift_control.routed(net,r['executed'])
        trace.trace.quiet=net["quiet"]["connected"]
        evidence.append(dict(i=r["i"],source=previous,fired=binding["fired"],
                             quiet=binding["quiet"],**contribution))
    header=role.anticipation_study.header(root/run["save"])
    require(all(header[f]==saved[f] for f in ("prediction","source","required","binding"))
            and header["traces"]==trace.snapshot()
            and header["successor"]==dict(saved["successor"],sustained=sustained),"changed learning")
    return role.old.trace(root,run,start,end,rows,True),evidence


def factorial(folder,rows,trials):
    """Every edge of the two three-dimensional binary designs, counted once."""
    edges=[]
    for i,(pair,q) in enumerate(PLAN):
        for factor,mask in (("question",0),("first_end",2),("last_start",1)):
            j=PLAN.index((pair^mask,99-q if mask==0 else q))
            if j<i:
                continue
            left,right=trials[i],trials[j]
            a,b=[rows[t*17:t*17+10] for t in (i,j)]
            changed=[k for k,(u,v) in enumerate(zip(a[:9],b[:9],strict=True)) if u["sensor"]!=v["sensor"]]
            for u,v in zip(a[:min(changed,default=9)],b[:min(changed,default=9)],strict=True):
                require(u["sent"]==v["sent"] and old.exact(u["net"],v["net"]),"difference before new input")
            x,y=[raster(folder,t[9]) for t in (a,b)]
            delta=x!=y
            region=np.zeros_like(delta)
            if factor=="question":
                region[80:135]=True
            else:
                first=factor=="first_end"
                offset=len(PAIRS[pair][0])-1 if first else left["columns"][1][-1]
                col=follow_lines.LEFT+1+10*offset
                top=follow_lines.TOP+follow_lines.STEP*(1 if first else 2)
                region[top:top+follow_lines.STEP,col:col+10]=True
            relevant=left["expected"]!=right["expected"]
            edges.append(dict(first=i,second=j,factor=factor,relevant=relevant,history=changed,
                same_copy=all(u["executed"]==v["executed"] for u,v in zip(a,b,strict=True)),
                changed=int(delta.sum()),inside=int(delta[region].sum()),panel=int(delta[:27].sum()),
                outside=int((delta & ~region)[27:].sum()),first_changed=a[9]["sent"]!=b[9]["sent"],
                both=left["primary"] and right["primary"]))
    require(len(edges)==24 and sum(e["relevant"] for e in edges)==12,"incomplete contrasts")
    return edges


def crossed(root,rows,bands,glyphs,mask):
    book=old.course.lookup_score.reference(root)
    refs=old.edge.references(root,book,glyphs)
    trials=[]
    listings={}
    for i,(part,q) in enumerate(PLAN):
        batch=rows[i*17:i*17+17]
        require(batch[9]["task"]==q and batch[0]["episode"]==i,"wrong condition")
        pair=PAIRS[part]
        lookup=partial(old.edge.listing,pair=pair,refs=refs,length=len(pair[0]))
        folder=root/"tests"
        t=old.score.evaluate_pair(folder,batch,book,glyphs,bands,pair,old.target(q),lookup)
        name=("short" if part<4 else "long")+("_conflict" if t["conflict"] else "_same")
        screen=old.image(folder,batch[9]["image"])[1]
        step=old.STEP
        t.update(group=name,length=len(pair[0]),canonical=old.target(q),spaces=0,indented=False,
            columns=[old.prior.starts(screen[k*step:(k+1)*step]) for k in (1,2)],
            letters=[old.edge.prompt_letters(old.image(folder,r["after"])[1][3*step:4*step],refs[-1])
                     for r in batch[9:] if r["sent"]])
        if t["previous"]["intermediate"]:
            value=t["previous"]["listing_hash"]
            require(listings.setdefault(t["name"],value)==value,"inconsistent list")
        trials.append(t)
    require(len(set(listings.values()))==len(listings),"list collision")
    counts={group:sum(t["primary"] for t in trials if t["group"]==group) for group in
            ("short_same","short_conflict","long_same","long_conflict")}
    return trials,listings,counts,factorial(folder,rows,trials)


def audit(root):
    require(root.name in ("H276","H277"),"unknown guest")
    repeat=root.name=="H276"
    design=old.PLAN if repeat else PLAN
    require(lab.PAIRS[root.name]==(old.PAIRS if repeat else PAIRS) and lab.CASES[root.name]==design,
            "changed questions")
    limits=lab.lab.build.header(root/"course.nvm")["binding"]["margins"]
    require(limits==lab.verify(root)["limits"] and
            lab.k.read(root/"limits.json")==local.calibration(root.parent/"H275"),"calibration provenance")
    folder=root/"tests"
    rows=old.old.history.checked_lines(folder/"journal.jsonl",lab.k.read(folder/"meta.json")["hashes"]["journal.jsonl"])
    learned,table=check.signals(lab.program(),root,folder,rows,["joined"])
    optics=check.Optics(root.parent/"H273",learned,table["joined"],"joined")
    old.audit_study(root,root.name,lab,design,partial(lab.gestures,root.name),old.assess if repeat else crossed,
        Path(__file__),readout=partial(check.Readout,margins=old.prior.widths(limits),optics=optics),
        additional=(old.edge,old.prior,lab.lab.old,lab.lab.build,lab.build,local,check,check.bridge,shift_control),
        validator=validate_batch)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    audit(cli.parse_args().archive.resolve())
