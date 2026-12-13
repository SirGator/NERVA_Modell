import unittest

from . import prediction_prefix as check


def lesson():
    rows = []
    for trial, task in enumerate((8, 9, 9, 8)*2):
        for slot in range(6):
            pos = min(slot,len(check.COMMANDS[task%2]))
            rows.append(dict(i=trial*17+slot,arm="clean",role="observe",task=task,
                             trial=trial,slot=slot,sent=[],executed=[],image=slot,after=slot+1,
                             external=check.COMMANDS[task%2][slot:slot+1],sensor=f"{task}/{pos}"))
    return rows


class TestPrefix(unittest.TestCase):
    def follow(self, task, choices):
        views = []
        answers = iter(choices)
        def observe(sensor,copy):
            views.append((sensor,copy))
            return dict(keys=next(answers))
        return check.prefix(check.examples(lesson())[task],observe),views

    def test_preview_copy_block_and_wrong_key(self):
        result,views = self.follow(8,[["l"],["l"],["a"]])
        self.assertEqual(views,[("8/0",[]),("8/0",[]),("8/1",["l"])])
        self.assertEqual((result["stop"],result["matched"]),("wrong",1))

    def test_pause_no_forced_step(self):
        result,views = self.follow(9,[["d"],[]])
        self.assertEqual(views,[("9/0",[]),("9/0",[])])
        self.assertEqual(result["stop"],"pause")
        self.assertFalse(result["complete"])

    def test_enter_copy_and_one_post_window(self):
        for task,extra in ((8,["a"]),(9,[])):
            goal=check.COMMANDS[task%2]
            result,views=self.follow(task,[[]]+[[k] for k in goal]+[extra])
            self.assertEqual(views[-1],(f"{task}/{len(goal)}",["ret"]))
            self.assertTrue(result["complete"])
            self.assertEqual(result["after"],extra)
            self.assertEqual(result["matched"],len(goal))
            self.assertEqual(result["stop"],"extra" if extra else "quiet")

    def test_trajectory_identity(self):
        for i,k,v in ((42,"sensor","other"),(0,"task",16),(2,"external",["a"]),(2,"image",9)):
            rows=lesson()
            rows[i][k]=v
            with self.assertRaises(ValueError):
                check.examples(rows)

    def test_decoder_separates_relay_from_core_arrivals(self):
        n = len(check.PORTS)
        bins = [dict(copy=[False]*n, relay=[int(1<=i<=8)]+[0]*(n-1),
                     motor=[int(i==3)]*2+[0]*(n-2),motor_arrivals=[1]*n,
                     increase=0,decrease=0,movement=0) for i in range(check.TICKS)]
        net = dict(bins=bins, keys=[], motor=[1,1]+[0]*(n-2))
        ch=check.motor(net,[],[0])
        self.assertEqual(ch["a"]["relay"],list(range(1,9)))
        self.assertEqual(ch["a"]["rank"],ch["d"]["rank"])
        bins[4]["motor_arrivals"][1]+=1
        net["keys"]=["d"]
        self.assertEqual(check.motor(net,[],[0])["a"]["rank"],2)
        bins[3]["motor"][1]=0
        bins[4]["motor"][1]=1
        net["keys"]=["a"]
        self.assertEqual(check.motor(net,[],[0])["a"]["rank"],1)
        bins[0]["relay"][0]=1
        with self.assertRaises(ValueError):
            check.motor(net,[],[0])


if __name__=="__main__":
    unittest.main()
