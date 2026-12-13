from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import field_library as check


def episode(j):
    run = dict(first=17*j, count=17, arm="keep", part=j, old="course.nvm", binary="field",
               save=f"tests/states/keep-{j}.nvm", previous=[], tick=30768,
               before="start", after=f"end{j}", pending=["s"])
    batch = []
    pending = []
    for slot in range(17):
        sent = ["s"] if slot in (8, 16) else []
        t = 10000*(30768+32*slot)
        batch.append(dict(i=17*j+slot, trial=j, slot=slot, arm="keep", executed=pending,
                          sensor="a"*64, sent=sent, net=dict(start=t+1, end=t+320000,
                          keys=sent if slot else ["l"])))
        pending = sent
    return run, batch, dict(tick=30768, sha256="start"), dict(tick=31312, sha256=run["after"], last_action=pending)


class LibraryTest(unittest.TestCase):
    def test_only_the_update_method_is_replaced(self):
        old = check.field_build.TRACE
        files = {check.FIELD:"prefix"+old+"suffix", "field.rs":"unchanged"}
        before = deepcopy(files)
        changed = check.substitute(files)
        self.assertEqual(files, before)
        self.assertEqual(changed["field.rs"], files["field.rs"])
        start, tail = old.split("    fn update(")
        end = tail[tail.index("\n    pub fn projection("):]
        self.assertEqual(changed[check.FIELD], "prefix"+start+check.UPDATE+end+"suffix")
        self.assertEqual(check.UPDATE.count("trace.advance(previous_raw, raw, transition)"), 1)
        for api in ("SensoryTrace::default()", "SensoryTrace::from_parts", "trace.parts()",
                    "transition.is_confirmation()", "transition.is_surprise()"):
            self.assertIn(api, check.UPDATE)
        for invalid in ("", old+old, old.replace("copy: bool", "event: bool"), changed[check.FIELD]):
            with self.assertRaises(ValueError):
                check.substitute({check.FIELD:invalid})

    def test_missing_or_duplicate_native_tests(self):
        lines = [f"test t{i} ... ok" for i in range(18)]
        lines += ["test reentry::confirmation_before_pooling ... ok",
                  "test result: ok. 19 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;"]
        self.assertEqual(len(check.test_names("\n".join(lines))), 19)
        for incomplete in (lines[1:], [lines[1]]+lines[1:], lines[:-1], lines[:-2]+[lines[-1]]):
            with self.assertRaises(ValueError):
                check.test_names("\n".join(incomplete))

    def test_previous_copy_survives_the_task_change(self):
        run, batch, start, end = episode(5)
        check.check_run(5, run, batch, start, end)
        for slot, update in ((9, dict(executed=[])), (0, dict(sent=["l"])),
                             (7, dict(i=0)), (16, dict(sent=["b"]))):
            broken = deepcopy(batch)
            broken[slot].update(update)
            with self.assertRaises(ValueError):
                check.check_run(5, run, broken, start, end)
        for bad in (dict(run, save="../end.nvm"), dict(run, count=16), dict(run, old="../course.nvm")):
            with self.assertRaises(ValueError):
                check.check_run(5, bad, batch, start, end)
        broken = deepcopy(batch)
        broken[9]["net"]["start"] += 1
        with self.assertRaises(ValueError):
            check.check_run(5, run, broken, start, end)

    def test_replay_reads_private_copies_and_never_uses_original_observer(self):
        with TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"H227", Path(tmp)/"work"
            dst.mkdir()
            (dst/"field").write_bytes(b"new")
            (src/"tests/frames").mkdir(parents=True)
            (src/"tests/states").mkdir()
            (src/"course.nvm").write_bytes(b"input")
            sensor = Path("tests/frames")/("a"*64+".png")
            (src/sensor).write_bytes(b"image")
            runs, rows, ends = [], [], {}
            for j in range(8):
                run, batch, start, end = episode(j)
                path = src/run["save"]
                path.write_bytes(bytes([j]))
                run["after"] = end["sha256"] = check.journal.fingerprint(path)
                runs.append(run)
                ends[run["save"]] = end
                rows.extend(batch)
            audit = dict(windows=136, trials=8, matched_h223=72, endpoints=ends)
            study = dict(parent=start, artifacts=dict(field="original"))
            def inspect(root, phase, model, meta, actual):
                self.assertEqual((root,phase), (dst,"tests"))
                self.assertEqual(model["artifacts"]["field"], check.journal.fingerprint(dst/"field"))
                self.assertEqual((meta["runs"],actual), (runs,rows))
                for filename in ("course.nvm",sensor,*ends):
                    self.assertFalse((src/filename).samefile(dst/filename))
                    self.assertEqual((src/filename).read_bytes(), (dst/filename).read_bytes())
                return 42
            with patch.object(check, "archive", return_value=(runs,audit,rows)), \
                    patch.object(check.k, "replay", side_effect=inspect) as player:
                result = check.replay(src, dst, study)
            self.assertEqual(study["artifacts"]["field"], "original")
            self.assertEqual((player.call_count, result["peak"], len(result["endpoints"])), (1,42,8))


if __name__ == "__main__":
    unittest.main()
