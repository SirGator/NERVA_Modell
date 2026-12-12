"""E9b audit tests. No guest, binary or archived observation needed."""
from copy import deepcopy
from unittest import TestCase

from . import field, field_audit as audit
from .transfer_audit import FROZEN


def fixture(seed):
    rows = []
    meta = dict(field=True,spacing=True,lesson=True,source="demonstration",model=None,digest=None,
                hidden=field.HIDDEN,wiring=field.WIRING,seed=seed,layout="normal" if seed==7811 else "reverse",
                rows=364,units=[],lags=field.LAGS,checkpoints=dict.fromkeys(field.ARMS,"hash"))
    ends = {None:0}
    for pid,(arm,stage,phase,n,parent,child) in enumerate(field.units(),1):
        block = dict(arm=arm,stage=stage,phase=phase,start=len(rows),count=n,parent=parent,child=child,pid=pid)
        meta["units"].append(block)
        items = ([(None,None)]*n if phase=="free" else field.demonstrations(arm,meta["layout"])
                 if child else [(s,None) for s in field.mixed.probes(seed)])
        end = ends[parent]
        for j,(cue,example) in enumerate(items):
            net = dict(start=end+1,end=end+50000,drive=[1.,.1],choice=0,**dict.fromkeys(FROZEN,0))
            row = dict(i=len(rows),j=j,arm=arm,stage=stage,phase=phase,pid=pid,cue=cue,
                       expected=field.expected(cue),example=example,feedback=None,reply_to=None,
                       misleading=arm=="wrong",port=0,sent="a" if seed==7811 else "d",net=net)
            if phase=="free":
                row["noise"] = dict(at=end+10001,drive=net["drive"],choice=0,arrivals=[[end+10001,0]])
            rows.append(row)
            end += 50000
        if child:
            ends[child] = end
    return meta,rows


class FieldAuditTests(TestCase):
    def test_schedule_and_ancestry(self):
        for seed in (7811,7813):
            meta,rows = fixture(seed)
            self.assertEqual(audit.schedule(meta,rows),"ad" if seed==7811 else "da")
            self.assertEqual([x["count"] for x in meta["units"]],[32,12,24,9,56,15,56,24,10,56,14,56])
            self.assertEqual(rows[44]["net"]["start"],rows[204]["net"]["start"])
            self.assertEqual(rows[77]["net"]["start"],rows[133]["net"]["start"])

    def test_exclude_changed_size_guidance_and_frozen_learning(self):
        meta,rows = fixture(7811)
        for k,v in (("hidden",4096),("wiring",92),("source","ai"),("lags",dict(meta["lags"],wrong=450))):
            with self.subTest(k=k),self.assertRaises(ValueError):
                audit.schedule(dict(meta,**{k:v}),rows)
        for i,changes in ((32,dict(example="a")),(44,dict(misleading=True)),(77,dict(example="a")),
                          (78,dict(feedback={})),(79,dict(noise={})),(79,dict(net=dict(rows[79]["net"],formed=1))),
                          (204,dict(net=rows[203]["net"]))):
            changed = rows.copy()
            changed[i] = dict(rows[i],**changes)
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.schedule(meta,changed)
        meta["units"][7]["parent"] = "x12"
        with self.assertRaisesRegex(ValueError,"ancestry"):
            audit.schedule(meta,rows)

    def test_nested_fixed_projection(self):
        self.assertEqual(list(audit.triples(0,91)),[])
        self.assertEqual(list(audit.triples(3,91)),[(82,500,515),(329,305,215),(249,212,655)])
        big = list(audit.triples(16384,91))
        self.assertEqual(list(audit.triples(1024,91)),big[:1024])
        self.assertNotEqual(list(audit.triples(256,92)),big[:256])
        self.assertTrue(all(len(set(t))==3 and 0<=min(t)<=max(t)<1152 for t in big))
        self.assertEqual(len(audit.fixed_edges(audit.projection(16384,91))),3*16384+2)

    def test_coincidence_refractory_and_late_consequence(self):
        p = audit.projection(1,91)
        self.assertEqual(audit.field_spikes(p,[(1,82),(451,500)]),[])
        self.assertEqual(audit.field_spikes(p,[(1,82),(1,500),(451,515),(451,500),(8001,82),(8001,515)]),
                         [(11,1156),(8011,1156)])
        self.assertEqual(audit.field_spikes(p,[(1,82),(451,500),(451,515)]),[(461,1156)])

    def test_direct_and_hidden_volleys_agree_with_pixels(self):
        views = [[],[82,500],[82,515]]
        net = dict(start=1,views=views,active=views[1],consequence=[],
                   spikes=[[151,82],[151,500],[161,1156],[601,515],[721,1152]])
        r = dict(net=net,arm="x0",i=0,phase="lesson",port=0,example="a")
        p = audit.projection(1,91)
        self.assertEqual(audit.check_impulses(r,views,[],p),[(161,1156)])
        for spike in ([611,1156],[601,82],[721,1154]):
            altered = dict(r,net=dict(net,spikes=net["spikes"]+[spike]))
            with self.subTest(spike=spike),self.assertRaises(ValueError):
                audit.check_impulses(altered,views,[],p)

    def test_sensory_and_field_learning_with_two_copy_neurons(self):
        state = audit.Plasticity()
        for i in range(3):
            start = i*50000+1
            spikes = [[start+300,82],[start+310,1156],[start+720,1153],[start+8000,1157]]
            net = dict(start=start,end=start+49999,spikes=spikes,formed=2 if i==0 else 0,removed=0,
                       increase=2 if i==2 else 0,decrease=0,movement=2*audit.update(0,True) if i==2 else 0)
            state.advance(net)
        self.assertEqual(state.edges,{(82,1):audit.update(0,True),(1156,1):audit.update(0,True)})
        stale = deepcopy(state)
        stale.end = 0
        with self.assertRaisesRegex(ValueError,"learning time"):
            stale.advance(net)

    def test_motor_includes_second_hop_at_620_but_no_future_effect(self):
        net = dict(start=1,spikes=[[611,1156],[612,1157],[721,1152],[8001,82]],drive=[.5,0.])
        row = dict(i=0,phase="lesson",net=net)
        graph = {(1156,0):.5,(1157,0):1.,(82,1):1.}
        self.assertEqual(audit.motor(row,graph,[]),[])
        with self.assertRaisesRegex(ValueError,"motor"):
            audit.motor(row,graph|{(1156,0):.25},[])

    def test_inspection_requires_projection_and_growth_separately(self):
        state = audit.Plasticity()
        state.edges[1156,0] = .25
        fixed = audit.fixed_edges(audit.projection(1,91))
        edges = [[s,p,w,False,10] for (s,p),w in fixed.items()]+[[1156,0,.25,True,10]]
        checked = audit.graph(dict(next=1,edges=edges),state,fixed)
        self.assertEqual((checked["fixed"],checked["field"],checked["visual"]),(5,1,0))
        for i,j,value in ((2,0,83),(2,2,.56),(2,4,20),(5,2,.24),(5,3,False)):
            altered = deepcopy(edges)
            altered[i][j] = value
            with self.subTest(i=i,j=j),self.assertRaises(ValueError):
                audit.graph(dict(next=1,edges=altered),state,fixed)
