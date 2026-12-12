"""Small adversarial fixtures for the E9b sensory projection audit."""
from copy import deepcopy
from fractions import Fraction
from unittest import TestCase

from . import field_projection as fp


class ProjectionTests(TestCase):
    def setUp(self):
        self.inputs = ((1,2,3),(4,5,6),(3,2,1))
        self.state = fp.Plasticity()
        self.state.edges = {(1,1):0.,(fp.EXTRA,0):fp.f32(.16)}
        anchors = [[fp.COPY+i,i,fp.f32(.1),False,10] for i in range(2)]
        paths = [[source,2+i,fp.f32(.55),False,10]
                 for i,triple in enumerate(self.inputs) for source in triple]
        plastic = [[s,t,w,True,10] for (s,t),w in self.state.edges.items()]
        self.graph = dict(next=1,edges=anchors+paths+plastic)

    def test_graph_and_non_unique_triples(self):
        summary = fp.topology(self.graph,self.inputs,self.state)
        self.assertEqual(summary["plastic"],[1,1])
        self.assertEqual(summary["from_field"],[1,0])
        info = fp.wiring_info(self.inputs)
        self.assertEqual(info["duplicates"],1)
        self.assertEqual(info["repeated"][0]["cells"],[fp.EXTRA,fp.EXTRA+2])
        with self.assertRaisesRegex(ValueError,"distinct"):
            fp.wiring_info([(1,2,2)])

    def test_malformed_edges_and_checkpoint_clock(self):
        for index,field,value in [
                (0,0,9), (0,1,1), (2,0,3), (2,1,3), (2,2,.56), (2,3,True), (2,4,11),
                (-1,0,fp.COPY), (-1,0,fp.EXTRA-1), (-1,0,fp.EXTRA+len(self.inputs)),
                (-1,1,2), (-1,2,.5), (-1,2,float("nan")), (-1,3,False)]:
            graph = deepcopy(self.graph)
            graph["edges"][index][field] = value
            with self.subTest(index=index,field=field,value=value), self.assertRaises(ValueError):
                fp.topology(graph,self.inputs,self.state)
        with self.assertRaises(ValueError):
            fp.topology(dict(self.graph,next=2),self.inputs,self.state)
        self.graph["edges"][-1] = self.graph["edges"][-2]
        with self.assertRaisesRegex(ValueError,"duplicate"):
            fp.topology(self.graph,self.inputs,self.state)

    def test_each_display_counts_once_and_repetition_remains_visible(self):
        one = fp.coincidence(self.inputs,[2])
        two = fp.coincidence(self.inputs,[1,3])
        three = fp.coincidence(self.inputs,[1,2,3,4,5,6])
        self.assertEqual(one,([],0))
        self.assertEqual(two,([fp.EXTRA,fp.EXTRA+2],0))
        self.assertEqual(three,([fp.EXTRA,fp.EXTRA+1,fp.EXTRA+2],3))
        measured = fp.stats(3,{"x":one," ":one,"xx":two,"xo":three})
        self.assertEqual(measured["mean"],1.25)
        self.assertEqual(measured["no_response"],2)
        self.assertEqual(measured["distinct_cells"],3)
        self.assertIsNone(fp.stats(0,{"x":([],0)})["fraction"])
        self.assertEqual(fp.REFERENCE,Fraction(14457,1058920))

    def test_spike_time_membership_and_multiplicity(self):
        on = list(range(80))
        cells = [fp.EXTRA]
        spikes = [[301,i] for i in on]+[[311,fp.EXTRA],[721,fp.COPY],[8011,fp.EXTRA]]
        net = dict(start=1,end=fp.WINDOW,neurons=fp.EXTRA+2,spikes=spikes,
                   active=on,views=[[],on,[]],**dict.fromkeys(fp.FROZEN,0))
        fp.probe(net,on,cells,2,1)
        for change in ([311,fp.EXTRA+1],[312,fp.EXTRA],[622,fp.EXTRA],[311,fp.EXTRA+2]):
            bad = deepcopy(net)
            bad["spikes"][80] = change
            with self.assertRaises(ValueError):
                fp.probe(bad,on,cells,2,1)
        for bad in (dict(net,spikes=spikes+[spikes[80]]),dict(net,spikes=spikes[1:]),
                    dict(net,active=on[:-1]),dict(net,views=[[],on,on]),dict(net,formed=1)):
            with self.assertRaises(ValueError):
                fp.probe(bad,on,cells,2,1)
