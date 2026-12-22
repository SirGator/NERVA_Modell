"""Check the continuation boundary without touching any guest."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from . import audit_task, journal, live, mirror, reconstruct


class NativeTests(unittest.TestCase):
    @unittest.skipUnless(journal.BINARY.exists(), "build --release --example observe")
    def test_unobserved_mirror_preserves_corrected_checkpoint(self):
        config = dict(seed=61, cells=32, resolution=8, rgb=False, coding="poisson",
                      keyboard="ad", plastic=True, feedback=True, fanout=4, architecture="cortical",
                      distributed=True, motor_scale=.1, verify=True, rate_correction=True)
        with tempfile.TemporaryDirectory() as work, redirect_stdout(StringIO()):
            source = Path(work)
            (source/"frames").mkdir()
            ppm = source/"frame.ppm"
            ppm.write_bytes(b"P6\n8 8\n255\n"+bytes([148,100,99])*64)
            image = journal.save_frame(source, ppm)
            model = source/"model.nvm"
            log = source/"journal.jsonl"
            previous = []
            with journal.process(config, save_model=model) as (_, query, _), log.open("x") as stream:
                for i in range(10):
                    output = query(dict(frame=str(ppm), feedback=previous))
                    sent = output["keys"] if i%2 else []
                    row = {k: output[k] for k in ("keys", "motor", "start", "end")}
                    print(journal.compact(dict(row, i=i, image=image, executed=previous, sent=sent)), file=stream)
                    previous = sent
            metadata = dict(config=config, parent=None, completed=1, observations=10, steps=10,
                            apps=["continue"], binary=journal.fingerprint(),
                            native=dict(offset=10, last_sent=previous, sha256=journal.fingerprint(model)),
                            journal_sha256=journal.fingerprint(log))
            journal.store(source/"meta.json", metadata)
            mirror.check(source, source/"actual", 1, split=4)
            self.assertEqual(model.read_bytes(), (source/"actual/end.nvm").read_bytes())
            with self.assertRaises(ValueError):
                mirror.check(source, source/"bad-split", 1, split=10)
            model.write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "changed"):
                mirror.check(source, source/"invalid", 1, split=4)

    def test_parent_task_cannot_be_substituted(self):
        old = dict(document={"name":"Aufgabe.txt"})
        for task, apps in [("Task", None), (None, ["thunar"])]:
            with self.assertRaises(ValueError):
                live.schedule(argparse.Namespace(task=task, apps=apps), old)
        self.assertEqual(live.schedule(argparse.Namespace(task=None, apps=None), old),
                         (None, ["continue"]))

    def test_reject_mismatched_feedback_offset_and_digest(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            state = folder / "model.nvm"
            state.write_bytes(b"private")
            (folder/"journal.jsonl").write_text('{"i":0,"end":850000,"sent":["a"]}\n')
            m = dict(binary=journal.fingerprint(state), observations=1, native=dict(sha256=journal.fingerprint(state),
                                                             offset=17, last_sent=["a"]))
            head = dict(offset=17, structure_at=17, keys=["a", "d"])
            self.assertEqual(journal.native_feedback(m, head), ["a"])
            real = journal.fingerprint
            with patch.object(journal, "fingerprint", side_effect=lambda file=None: real(file) if file else m["binary"]):
                self.assertEqual(journal.native_input(folder, m), state)
                with self.assertRaises(ValueError):
                    journal.native_input(folder, m | {"native":m["native"] | {"last_sent":["d"]}})
                state.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    journal.native_input(folder, m)
            for changed in [dict(offset=16), dict(structure_at=18), dict(keys=["d"])]:
                with self.assertRaises(ValueError):
                    journal.native_feedback(m, head | changed)

    def test_native_checkpoint_requires_the_recorded_pending_blocked_motion(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            model = folder / "model.nvm"
            model.write_bytes(b"checkpoint")
            (folder / "journal.jsonl").write_text(
                '{"i":0,"end":50000,"sent":["kp_2"],"blocked_motion":"kp_2"}\n'
            )
            digest = journal.fingerprint(model)
            meta = dict(binary=digest, observations=1, native=dict(
                offset=1, sha256=digest, last_sent=["kp_2"], last_blocked_motion="kp_2",
            ))
            real = journal.fingerprint
            with patch.object(journal, "fingerprint", side_effect=lambda file=None: real(file) if file else digest):
                self.assertEqual(journal.native_input(folder, meta), model)
                for wrong in (None, "kp_4"):
                    changed = meta | {"native": meta["native"] | {"last_blocked_motion": wrong}}
                    with self.assertRaises(ValueError):
                        journal.native_input(folder, changed)

    def test_explicit_carry_observer_must_match_the_recorded_program(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            source = folder / "old-observer"
            source.write_bytes(b"old observer")
            model = folder / "model.nvm"
            model.write_bytes(b"checkpoint")
            (folder / "journal.jsonl").write_text('{"i":0,"end":50000,"sent":[]}\n')
            meta = dict(binary=journal.fingerprint(source), observations=1,
                        native=dict(offset=1, last_sent=[], sha256=journal.fingerprint(model)))
            self.assertEqual(journal.native_input(folder, meta, observer=source), model)
            source.write_bytes(b"other observer")
            with self.assertRaisesRegex(ValueError, "observer or checkpoint changed"):
                journal.native_input(folder, meta, observer=source)

    def test_device_audit_rejects_an_unreported_or_different_motor_current_limit(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            meta = dict(parent="parent", new_environment=True, protocol="independent-desktop",
                        apps=["continue"], motor_homeostasis_input_rate=35.0,
                        motor_homeostasis_current_limit=1.0)
            for recorded in ({}, {"motor_homeostasis_current_limit": 0.5}):
                journal.store(folder / "header.json.gz",
                              dict(keys=[], motor_homeostasis_input_rate=35.0, **recorded))
                with patch.object(audit_task, "recorded_inputs", return_value=(meta, [], [])):
                    with self.assertRaisesRegex(ValueError, "unexpected motor homeostasis"):
                        audit_task.audit(folder)

    def test_task_free_transfer_retains_feedback_but_starts_at_the_new_pointer(self):
        with tempfile.TemporaryDirectory() as work:
            parent, child = (Path(work) / name for name in ("source", "new-guest"))
            parent.mkdir()
            child.mkdir()
            old_log = parent / "journal.jsonl"
            old_log.write_text('{"i":0}\n')
            common = dict(completed=True, apps=["continue"], steps=1, observations=1,
                          protocol="independent-desktop", mode="desktop",
                          config=dict(desktop_direction_regulation=True))
            journal.store(parent / "meta.json", dict(
                common, journal_sha256=journal.fingerprint(old_log), pointer=[16384, 32767],
                native=dict(offset=1, sha256="original", last_sent=["kp_2"],
                            last_blocked_motion="kp_2"),
            ))
            journal.store(child / "header.json.gz", dict(offset=1, structure_at=1, keys=["kp_2"]))
            events = (
                dict(t=1, origin="extern", type="handover", values=[]),
                dict(t=4, origin="neuronal", type="keys", values=[]),
                dict(t=5, origin="neuronal", type="abs", values=[16384, 17408]),
            )
            (child / "actions.jsonl").write_text("".join(journal.compact(e) + "\n" for e in events))
            log = child / "journal.jsonl"
            row = dict(i=0, t=2, decided=3, keys=["kp_2"], sent=["kp_2"], executed=["kp_2"],
                       blocked_motion=None, blocked_feedback="kp_2", identical=True)
            log.write_text(journal.compact(row) + "\n")
            manifest = dict(common, clock=0, parent=str(parent),
                            parent_hash=journal.fingerprint(parent / "meta.json"),
                            journal_sha256=journal.fingerprint(log), pointer=[16384, 17408],
                            new_environment=True, carried_model="original",
                            enabled_visual_exposure=True)
            manifest["config"] = dict(common["config"], visual_exposure=True)
            journal.store(child / "meta.json", manifest)
            self.assertEqual(audit_task.audit(child)["position_changes"], 1)
            for change in (dict(carried_model="other"), dict(config=common["config"])):
                journal.store(child / "meta.json", manifest | change)
                with self.assertRaisesRegex(ValueError, "unexpected configuration or model"):
                    audit_task.audit(child)

    @unittest.skipUnless(journal.BINARY.exists(), "build --release --example observe")
    def test_mirror_restarts_an_exposure_transfer_from_its_recorded_parent(self):
        config = dict(seed=61, cells=32, resolution=8, rgb=False, coding="poisson",
                      keyboard="ad", plastic=True, feedback=True, fanout=4,
                      architecture="cortical", bare=True)
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            parent, child = root / "source", root / "transfer"
            frame = root / "scene.ppm"
            for folder in (parent, child):
                (folder / "frames").mkdir(parents=True)

            def observe(folder, cfg, pixels, count, previous, load=None, upgrade=False):
                frame.write_bytes(b"P6\n8 8\n255\n" + bytes([pixels]) * 192)
                capture = journal.save_frame(folder, frame)
                target = folder / "model.nvm"
                log = folder / "journal.jsonl"
                with journal.process(cfg, load_model=load, save_model=target,
                                     enable_visual_exposure=upgrade) as (_, query, _), log.open("x") as stream:
                    for i in range(count):
                        output = query(journal.observation(frame, previous, None))
                        fields = {name: output[name] for name in ("keys", "motor", "start", "end")}
                        print(journal.compact(dict(fields, i=i, image=capture,
                                                   executed=previous, sent=output["keys"])), file=stream)
                        previous = output["keys"]
                meta = dict(parent=None, completed=True, observations=count, steps=count,
                            apps=["continue"], binary=journal.fingerprint(), mode="tap", config=cfg,
                            journal_sha256=journal.fingerprint(log),
                            native=dict(offset=output["end"]//50_000, last_sent=previous,
                                        sha256=journal.fingerprint(target)))
                journal.store(folder / "meta.json", meta)
                return meta

            old = observe(parent, config, 224, 2, [])
            next_config = dict(config, visual_exposure=True)
            actual = observe(child, next_config, 112, 6, old["native"]["last_sent"],
                             load=parent / "model.nvm", upgrade=True)
            actual.update(parent=str(parent), parent_hash=journal.fingerprint(parent / "meta.json"),
                          new_environment=True, enabled_visual_exposure=True,
                          carried_model=old["native"]["sha256"])
            journal.store(child / "meta.json", actual)
            mirror.check(child, root / "mirror", 1, split=3, carry_observer=journal.BINARY)
            self.assertEqual((root / "mirror/end.nvm").read_bytes(), (child / "model.nvm").read_bytes())

    def test_device_audit_checks_the_pending_motion_and_pointer_of_a_continuation(self):
        with tempfile.TemporaryDirectory() as work:
            parent, child = (Path(work) / name for name in ("parent", "child"))
            parent.mkdir()
            child.mkdir()
            common = dict(completed=True, apps=["continue"], steps=1, observations=1,
                          protocol="independent-desktop", mode="desktop",
                          config=dict(blocked_motion_inhibition=.5), pointer=[16384, 32767])
            parent_journal = parent / "journal.jsonl"
            parent_journal.write_text('{"i":0}\n')
            journal.store(parent / "meta.json", dict(
                common, journal_sha256=journal.fingerprint(parent_journal),
                native=dict(offset=1, last_sent=["kp_2"], last_blocked_motion="kp_2"),
            ))
            journal.store(child / "header.json.gz", dict(offset=1, structure_at=1, keys=["kp_2"]))
            events = (
                dict(t=1, origin="extern", type="handover", values=[]),
                dict(t=4, origin="neuronal", type="keys", values=[]),
                dict(t=5, origin="neuronal", type="abs", values=[16384, 32767]),
            )
            (child / "actions.jsonl").write_text("".join(journal.compact(e) + "\n" for e in events))
            log = child / "journal.jsonl"
            row = dict(i=0, t=2, decided=3, keys=["kp_2"], sent=["kp_2"], executed=["kp_2"],
                       blocked_motion="kp_2", blocked_feedback="kp_2", identical=True)

            def save():
                log.write_text(journal.compact(row) + "\n")
                journal.store(child / "meta.json", dict(
                    common, clock=0, parent=str(parent),
                    parent_hash=journal.fingerprint(parent / "meta.json"),
                    journal_sha256=journal.fingerprint(log),
                ))

            save()
            self.assertEqual(audit_task.audit(child)["blocked_moves"], 1)
            row["blocked_feedback"] = None
            save()
            with self.assertRaisesRegex(ValueError, "feedback differs"):
                audit_task.audit(child)

            row["blocked_feedback"] = "kp_2"
            save()
            journal.store(child / "meta.json", dict(
                common, completed=False, steps=2, clock=0, parent=str(parent),
                parent_hash=journal.fingerprint(parent / "meta.json"),
            ))
            with log.open("a") as stream:
                # The cutoff must be a complete row. A partially appended
                # marker is insufficient when the journal is being written.
                stream.write('{"i":1,"t":6}')
            with self.assertRaisesRegex(ValueError, "subsequent observation"):
                audit_task.audit(child, through=1)
            with log.open("a") as stream:
                stream.write("\n")
            with (child / "actions.jsonl").open("a") as stream:
                stream.write(journal.compact(dict(t=7, origin="neuronal", type="keys", values=[]))+"\n")
            prefix = audit_task.audit(child, through=1)
            self.assertTrue(prefix["prefix"])
            self.assertEqual((prefix["windows"], prefix["blocked_moves"]), (1, 1))

    @unittest.skipUnless(journal.BINARY.exists(), "build --release --example observe")
    def test_partial_journal_can_reconstruct_the_same_native_state(self):
        config = dict(seed=61, cells=32, resolution=8, rgb=False, coding="poisson",
                      keyboard="ad", plastic=True, feedback=True, fanout=4, architecture="cortical",
                      distributed=True, motor_scale=.1, verify=True, rate_correction=True)
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            parent, branch = root / "source", root / "branch"
            frame = root / "frame.ppm"
            frame.write_bytes(b"P6\n8 8\n255\n" + bytes([148, 100, 99])*64)

            def record(folder, count, previous, load=None):
                (folder / "frames").mkdir(parents=True)
                image = journal.save_frame(folder, frame)
                with (journal.process(config, load_model=load, save_model=folder / "model.nvm")
                      as (_, query, _), (folder / "journal.jsonl").open("x") as log):
                    for i in range(count):
                        data = query(journal.observation(frame, previous, None))
                        row = {k: data[k] for k in ("keys", "motor", "start", "end")}
                        print(journal.compact(dict(row, i=i, image=image, executed=previous,
                                                   sent=data["keys"])), file=log)
                        previous = data["keys"]
                return previous

            previous = record(parent, 2, [])
            common = dict(config=config, mode="tap", binary=journal.fingerprint())
            journal.store(parent / "meta.json", dict(
                common, completed=True, observations=2, steps=2, apps=["continue"],
                native=dict(offset=2, last_sent=previous, sha256=journal.fingerprint(parent / "model.nvm")),
                journal_sha256=journal.fingerprint(parent / "journal.jsonl"),
            ))
            record(branch, 3, previous, parent / "model.nvm")
            journal.store(branch / "meta.json", dict(
                common, parent=str(parent), parent_hash=journal.fingerprint(parent / "meta.json"),
            ))
            out = root / "reconstructed"
            reconstruct.reconstruct(parent, branch, out, 3)
            self.assertEqual((out / "model.nvm").read_bytes(), (branch / "model.nvm").read_bytes())
            missing = root / "too-long"
            with self.assertRaisesRegex(ValueError, "not recorded"):
                reconstruct.reconstruct(parent, branch, missing, 4)
            self.assertFalse((missing / "model.nvm").exists())

    @unittest.skipUnless(journal.BINARY.exists(), "build --release --example observe")
    def test_no_partial_on_cancel_and_restart_at_last_action(self):
        settings = dict(seed=51,cells=32,resolution=8,rgb=False,coding="poisson",
                        keyboard="ad",plastic=True,feedback=True,fanout=4,
                        architecture="cortical",distributed=True,motor_scale=.1,verify=True)
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            frame = folder / "frame.ppm"
            frame.write_bytes(b"P6\n8 8\n255\n"+bytes([148,100,99])*64)
            mid = folder / "checkpoint.nvm"
            with self.assertRaisesRegex(RuntimeError, "cancel"):
                with journal.process(settings, save_model=mid) as (_, query, _):
                    query(dict(frame=str(frame), feedback=[]))
                    raise RuntimeError("cancel")
            self.assertFalse(mid.exists())
            def run(n, save, previous, load=None):
                with journal.process(settings, load_model=load, save_model=save) as (h,q,_):
                    self.assertEqual(h.get("offset",0), 7 if load else 0)
                    for i in range(n):
                        row = q(dict(frame=str(frame), feedback=previous))
                        self.assertTrue(row["identical"])
                        previous = row["keys"]
                    return previous
            run(21, folder/"reference.nvm", [])
            last = run(7, mid, [])
            run(14, folder/"resumed.nvm", last, mid)
            self.assertEqual((folder/"reference.nvm").read_bytes(),
                             (folder/"resumed.nvm").read_bytes())
