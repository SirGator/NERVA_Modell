import unittest

from . import sequence_audit as audit, sequence_study as lab


def synthetic(c, slots):
    """The demonstration and the candidate have separate action histories."""
    rows = []
    line = ""
    for i in range(10):
        ext = lab.demonstration(c["cue"],i)
        own = [] if i<c["gate"] else list(slots[i-c["gate"]:i-c["gate"]+1])
        if own == [None]:
            own = []
        before = line
        for key in ext or own:
            line = line[:-1] if key=="backspace" else line+key
        rows.append(dict(external=ext,sent=own,image=before,after=line,net=dict(local=dict(fired=[]))))
    return rows


class SequenceStudy(unittest.TestCase):
    def test_schedule(self):
        cases = list(lab.schedule())
        self.assertEqual([(c["arm"],c["task"],c["gate"]) for c in cases[:4]],
                         [(a,t,0) for a in "CM" for t in (86,87)])
        self.assertEqual(len(cases),44)
        self.assertEqual(sum(c["gate"] for c in cases),128)
        self.assertEqual([lab.desk.TASKS[i] for i in (86,87)],
                         ["Display the files here.","Print the current path."])
        for arm in "CM":
            self.assertEqual([c["part"] for c in cases if c["arm"]==arm],list(range(22)))
        for j,cue in enumerate(lab.CUES):
            group = cases[4+4*j:8+4*j]
            self.assertEqual({(c["arm"],c["task"]) for c in group},
                             {(a,t) for a in "CM" for t in (78,79)})
            self.assertEqual(group[0]["task"],group[-1]["task"])
            for c in group:
                self.assertEqual(c["gate"],2*len(cue))
                self.assertEqual(c["cue"],list(cue))
                self.assertEqual([lab.demonstration(c["cue"],i) for i in range(10)],
                    [[x] for x in cue]+[["backspace"]]*len(cue)+[[]]*(10-c["gate"]))

    def test_pair_requires_both_conditions(self):
        values = []
        for i,c in enumerate(lab.schedule()):
            row = synthetic(c,c["cue"] if c["task"]==78 else [])
            x = audit.score(i,c,row)
            if not c["cue"]:
                self.assertIsNone(x["passed"])
            values.append(x)
        pairs = audit.paired(values)
        self.assertEqual(len(pairs),20)
        self.assertTrue(all(x["joint"] for x in pairs))
        values[21]["passed"] = False
        self.assertEqual(sum(x["joint"] for x in audit.paired(values)),19)
        with self.assertRaises(ValueError):
            audit.paired(values[:-1]+values[:1])

    def test_copy_requires_exact_keys_and_visible_result(self):
        c = list(lab.schedule())[20]
        rows = synthetic(c,[None,"l",None,"s"])
        x = audit.score(20,c,rows)
        self.assertTrue(x["passed"])
        self.assertFalse(x["first"])
        rows[-1]["after"] = "l"
        self.assertFalse(audit.score(20,c,rows)["passed"])
        self.assertTrue(audit.score(20,c,synthetic(c,"sl"))["reverse"])
        for keys in (["l"],["s"],["s","l"],["s","backspace","l","s"]):
            self.assertFalse(audit.score(20,c,synthetic(c,keys))["passed"])
        c = list(lab.schedule())[28]
        self.assertTrue(audit.score(28,c,synthetic(c,"ll"))["passed"])
        self.assertFalse(audit.score(28,c,synthetic(c,"l"))["passed"])
        self.assertFalse(audit.score(28,c,synthetic(c,"ll"))["reverse"])

    def test_wait_requires_entire_blank_sequence(self):
        c = list(lab.schedule())[21]
        rows = synthetic(c,[])
        self.assertTrue(audit.score(21,c,rows)["passed"])
        rows[6]["after"] = "s"
        self.assertFalse(audit.score(21,c,rows)["passed"])
        self.assertFalse(audit.score(21,c,synthetic(c,["s","backspace"]))["passed"])
