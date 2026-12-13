"""Small independent checks for H261/H262 support, placement and transfer evidence."""
import itertools
from unittest import TestCase
from unittest.mock import patch
import numpy as np
from . import edge_context_audit as audit


class Context(TestCase):
    def test_positions_all_subsets_and_boundaries(self):
        for width in range(1,5):
            y,x=np.divmod(np.arange(2*width),width)
            for count in range(1,len(x)+1):
                for sites in itertools.combinations(range(len(x)),count):
                    for radius in range(4):
                        want=[j for j in range(len(x)) if any(y[j]==y[k] and abs(x[j]-x[k])<=radius
                                                               for k in sites)]
                        self.assertEqual(audit.extend(y,x,np.array(sites),width,radius).tolist(),want)

    def test_expanded_sites_do_not_raise_count_of_varying_sites(self):
        check=object.__new__(audit.Readout)
        check.groups=[np.arange(5)]
        check.sizes=[1]
        check.lengths=[5]
        check.y,check.x=np.zeros(5,int),np.arange(5)
        check.templates=np.array([[0,0,1,0,0]],bool)
        check.weights=[{2:2}]
        frame=np.array([[72,72,72,71,72,72]])
        net=dict(displacement=dict(context=2,gap=32,radius=64,groups=[1],expanded=[5],
                                  matches=[dict(unit=0,offsets=[[1]])]),
                 binding=dict(learn=False,connected=True,units=1,hits=1,varying=1,contacts=1,
                              changes=0,confirmed=1,fired=[2],quiet=False))
        self.assertEqual(check.observe(frame,net,False,True)["fired"],[2])
        frame[0,5]=71
        with self.assertRaisesRegex(ValueError,"locations"):
            check.observe(frame,net,False,True)
        frame[0,5]=72
        net["binding"]["varying"]=5
        with self.assertRaisesRegex(ValueError,"response"):
            check.observe(frame,net,False,True)

    def test_names_and_question_pairs(self):
        for protocol,count in (("H261",6),("H262",8)):
            plan=audit.design(protocol)
            self.assertEqual(plan,audit.lab.CASES[protocol])
            self.assertCountEqual(plan,itertools.product(range(count),(43,44)))
        self.assertCountEqual(audit.lab.TRANSFER[4:],itertools.product(("Brinaxy","Brinayx"),("Ymint","Xmint")))
        self.assertEqual([len(a) for a,b in audit.lab.TRANSFER],[4,4,7,7,7,7,7,7])
        with self.assertRaises(ValueError):
            audit.design("H257")

    def test_swaps_retain_distinct_locations(self):
        rows=[None]*(17*16)
        images=[]
        for i in range(8,16):
            p,q=audit.design("H262")[i]
            d={"matches":[dict(unit=1,offsets=[[10*(p%2)]])]}
            rows[17*i+9]=dict(task=q,executed=[],sent=["x"],net=dict(binding={},displacement=d))
            a=np.zeros((320,310),int)
            a[290,282+10*(p%2)]=72
            images.append(a)
        def raster(folder,row):
            return images[(rows.index(row)-9)//17-8]
        with patch.object(audit,"raster",raster):
            comparisons=audit.swaps(None,rows)
            self.assertEqual(len(comparisons),4)
            self.assertTrue(all(c["same_units"] and c["same_signals"] and not c["same_locations"]
                                and c["binary"]==2 for c in comparisons))
            images[0][70,80]=72
            with self.assertRaisesRegex(ValueError,"outside"):
                audit.swaps(None,rows)
