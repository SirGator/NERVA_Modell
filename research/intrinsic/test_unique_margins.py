"""Location uniqueness is separate from pattern identity and from availability of other groups."""
from unittest import TestCase
from . import unique_margins as u


class Unique(TestCase):
    def test_multiple_templates_one_location_and_inverse(self):
        same={(0,10):(3,12),(1,10):(5,6)}
        two={(0,10):(3,12),(0,20):(5,6)}
        self.assertEqual(u.select(same,"unique"),(3,6))
        self.assertIsNone(u.select(two,"unique"))
        self.assertEqual(u.select(two,"all"),(3,6))
        self.assertIsNone(u.select({},"unique"))
        with self.assertRaises(ValueError):
            u.select(same,"direction")

    def test_independent_inputs_order_and_absence(self):
        p={(0,10):(5,12)}
        q={**p,(1,0):(2,5)}
        a={"group":[q,{},p,q],"whole":[p,{},p,p]}
        b={"group":[{},p,p,q],"whole":[{},p,p,p]}
        self.assertEqual(u.estimate([a,b],"group","unique"),(((2,2),(5,12),(5,12),(2,2)),[0,1,2,0]))
        self.assertEqual(u.estimate([a,b],"whole","unique"),(((5,12),)*4,[1,1,2,2]))
        self.assertEqual(u.estimate([a,b],"group","all")[0],((2,5),(5,12),(5,12),(2,5)))
        self.assertEqual(u.estimate([b,a],"group","all"),u.estimate([a,b],"group","all"))
