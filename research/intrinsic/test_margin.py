import unittest

import numpy as np
from . import margin_audit as m


class CalibratedFields(unittest.TestCase):
    def test_asymmetry(self):
        self.assertEqual(m.widths([[16,16,64],[12,16,104],[16,16,104],[16,2,104]]),
                         [[2,2],[2,6],[2,2],[16,2]])

    def test_row_boundary_and_union(self):
        sites=m.support(np.array([1,1,2]),np.array([3,5,0]),np.arange(3),1,3,width=7)
        self.assertEqual(sites.tolist(),list(range(9,18)))

    def test_column_origins(self):
        row=np.zeros((m.STEP,801,3),np.uint8)
        row[0,[1,11,101,200,800],1]=1
        self.assertEqual(m.starts(row),[0,10,19,79])

    def test_empty_history(self):
        self.assertEqual(m.widths([[16,16,0]]*4),[[2,2]]*4)
