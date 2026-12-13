"""H223. The external editor cannot intervene in a neural choice."""
import unittest
from unittest.mock import Mock, patch

from . import follow_study as lab


class FollowStudyTest(unittest.TestCase):
    def test_matched_schedule(self):
        plan = list(lab.schedule())
        self.assertEqual(len(plan),16)
        for i,(keep,reset) in enumerate(zip(plan[:8],plan[8:],strict=True)):
            self.assertEqual(keep,("keep",i,i,(9,8,8,9,9,8,8,9)[i],i+18))
            self.assertEqual(reset,("reset",i,i+8,*keep[3:]))
        self.assertEqual(len(set(lab.TASKS)),26)

    def test_laboratory_only_at_handover(self):
        for arm,_,trial,first,second in lab.schedule():
            device = Mock()
            with patch.object(lab,"snapshot") as restore, patch.object(lab.desk,"present") as edit, \
                 patch.object(lab.time,"sleep"):
                for slot in range(17):
                    n = len(device.mock_calls)
                    lab.control(device,trial,arm,first,second,slot)
                    if slot not in (0,9):
                        self.assertEqual(n,len(device.mock_calls))
                    self.assertEqual(edit.call_count,int(slot>=9))
                    self.assertEqual(restore.call_count,1+int(slot>=9 and arm=="reset"))
                edit.assert_called_once_with(device,lab.TASKS[second])
                events = [(c.args[0]["type"],c.args[0]["values"]) for c in device.log.call_args_list]
                self.assertEqual(events,[("restore",[trial,0,first]),("handover",[trial,0,"preview"]),
                                     ("document",[trial,9,second])] +
                                     ([("desktop",[trial,9,first])] if arm=="reset" else []) +
                                     [("handover",[trial,9,"own"])])
                device.tap.assert_not_called()

    def test_exact_key_log_including_selection(self):
        for task in lab.desk.SECOND:
            events = Mock()
            lab.typing(events,task,7,31)
            expected = [["alt","tab"],["ctrl","a"],*lab.instruction.keypresses(lab.TASKS[task]),
                        ["ctrl","s"],["alt","tab"]]
            self.assertEqual([c.args for c in events.tap.call_args_list],[(e,7,31) for e in expected])


if __name__=="__main__":
    unittest.main()
