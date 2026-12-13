"""H234 calibration checks with an in-memory laboratory keyboard and camera."""
from contextlib import nullcontext
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from . import follow_desk, transfer_desk as desk


class TransferDeskTest(unittest.TestCase):
    def test_assignment_ids_and_width(self):
        self.assertEqual(desk.TASKS[:26], follow_desk.TASKS)
        self.assertEqual(desk.FIRST, follow_desk.FIRST)
        self.assertEqual(desk.SECOND, tuple(range(26, 34)))
        self.assertEqual(len(set(desk.TASKS)), 34)
        expected = tuple(pattern.format(subject) for pattern in (
            "Show me the {} of this folder.", "Show the {} of this folder again.",
            "Report the {} here.") for subject in ("contents", "location"))
        expected += ("Show me the files in this folder.", "Show me the path to this folder.")
        self.assertEqual(desk.TASKS[26:], expected)
        for line in expected:
            desk.instruction.validate(line)
            self.assertEqual(len(list(desk.instruction.keypresses(line))), len(line))
            # H223's 21- and 38-character lines end at x=455 and 829.
            # Allow the full last cell and a margin on both sides.
            self.assertLess(22*len(line)+2*22, 1280)

    def test_no_overwrite_or_duplicate_before_recording(self):
        with patch.object(desk.bench, "record") as record:
            with self.assertRaises(ValueError):
                desk.setup(Path("."), Path("."))
            with patch.object(desk, "TASKS", desk.TASKS[:-1]+(desk.TASKS[8],)):
                with self.assertRaises(ValueError):
                    desk.setup(Path("."), Path(__file__)/"unused")
            record.assert_not_called()

    def test_setup_logs_only_the_new_lines_and_all_physical_taps(self):
        state, folder, tmp = Path("test-guest"), Path("test-calibration"), Path("test-camera")
        device, camera = Mock(), Mock(start=0)
        take = Mock(side_effect=range(0, 17, 2))
        capture = nullcontext((device, camera, take, tmp))
        with (
            patch.object(Path, "exists", return_value=False),
            patch.object(Path, "read_text", return_value="digest  image.iso"),
            patch.object(desk.bench, "record", return_value=capture) as record,
            patch.object(desk.classroom, "check_device", return_value=["keyboard"]) as check,
            patch.object(desk, "now", side_effect=range(1, 17, 2)),
            patch.object(desk.time, "sleep"),
            patch.object(desk.journal, "save_frame", side_effect=range(9)),
            patch.object(desk.journal, "fingerprint", side_effect=lambda p:p.name),
            patch.object(desk.journal, "store") as store,
            patch("builtins.print"),
        ):
            desk.setup(state, folder)
        record.assert_called_once_with(state, folder, follow_desk.old.name(8))
        check.assert_called_once_with(device.stream, state, training=False)
        self.assertEqual(take.call_count, 9)
        path, meta = store.call_args.args
        self.assertEqual(path, folder/"meta.json")
        self.assertEqual((meta["protocol"], meta["role"], meta["source"], meta["plan"]),
                         ("H234", "setup", "transfer_desk.py", "H234.md"))
        self.assertEqual((meta["initial"],meta["iso"],meta["clock"]), (0,"digest",0))
        self.assertEqual(set(meta["hashes"]), {"actions.jsonl","clock.jsonl","guest.mp4"})
        taps = []
        self.assertEqual(len(meta["entries"]), 8)
        self.assertEqual(device.log.call_count, 8)
        for j,task in enumerate(desk.SECOND):
            line = desk.TASKS[task]
            self.assertEqual(meta["entries"][j], dict(task=task, text=line, start=2*j+1, end=2*j+2,
                                                     image=j+1))
            self.assertEqual(device.log.call_args_list[j].args[0],
                             dict(t=2*j+1, origin="extern", type="document", values=[task]))
            taps.extend([["alt","tab"], ["ctrl","a"], *desk.instruction.keypresses(line),
                         ["ctrl","s"], ["alt","tab"]])
        self.assertEqual([call.args[0] for call in device.tap.call_args_list], taps)


if __name__ == "__main__":
    unittest.main()
