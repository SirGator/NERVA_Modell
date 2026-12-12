"""E2b protocol tests. No guest, images, model process or recorded trials."""
from hashlib import sha256
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
from unittest import TestCase

from .audit import verify_actions


class SpontaneousAuditTests(TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.checkpoint = self.folder / "midway.nvm"
        self.checkpoint.write_bytes(b"test marker")
        self.meta = dict(clock=0, seed=7, layout="reverse", noise=True, restart_at=312,
                         checkpoint=sha256(b"test marker").hexdigest())
        self.rows, self.actions = [], []

        # Generate the prescribed order independently of echo.run.schedule.
        # Keep the full restart boundary but almost all practice steps silent.
        letters = "abcdefghijklmnopqrstuvwxyz"
        rng = random.Random(self.meta["seed"])
        trials = [("practice", None)] * 624
        for phase in ("shift", "zoom"):
            trials.extend((phase, key) for key in rng.sample(letters, 26))
        for i, (phase, expected) in enumerate(trials):
            t = (i+1)*100
            if i == 624:
                for j in range(5):
                    self.tap(t-25+2*j, "extern", "spc")
            if i == 650:
                for j in range(3):
                    self.tap(t-25+2*j, "extern", "ctrl", "minus")
            # Port zero sends Z under reversed wiring. During practice only
            # the pre-action proposal controls the device, never net.choice.
            port = 0 if i in (0, 311, 312, 624) else None
            net = dict(start=50000*i+1, end=50000*(i+1), formed=0, removed=0,
                       increase=0, decrease=0, movement=0, drive=[int(i == 624)]+[0]*25,
                       choice=0 if i == 624 else None)
            row = dict(i=i, pid=10 if i < 312 else 20, phase=phase, t=t, seen=t+30,
                       decided=t+40, captured=t+60, sampled=t+80, expected=expected,
                       port=port, sent="z" if port is not None else None, net=net)
            if phase == "practice":
                drive = [0]*26
                if port is not None:
                    drive[port] = 1
                if i == 1:
                    drive[:2] = [1, 1]  # A tie must also be silent.
                row.update(proposed=t+10, noise=dict(drive=drive, choice=port, at=net["start"]+10000))
                if port is not None:
                    self.tap(t+20, "spontaneous", "z")
                    self.tap(t+45, "extern", "backspace")
            else:
                self.tap(t+20, "extern", expected)
                self.tap(t+45, "extern", "backspace")
                if port is not None:
                    self.tap(t+50, "neuronal", "z")
                    self.tap(t+70, "extern", "backspace")
            self.rows.append(row)

    def tap(self, t, origin, *keys):
        self.actions.append(dict(t=t, origin=origin, type="keys", values=keys))
        self.actions.append(dict(t=t+1, origin=origin, type="keys", values=[]))

    def verify(self):
        (self.folder/"actions.jsonl").write_text("".join(json.dumps(a)+"\n" for a in self.actions))
        return verify_actions(self.folder, self.rows, self.meta)

    def test_accepts_two_processes_ties_reversed_wiring_and_silent_probes(self):
        self.assertEqual(self.verify(), 6+5+3+52*2+2)

    def test_restart_one_step_early_even_if_metadata_agrees(self):
        self.rows[311]["pid"] = 20
        self.meta["restart_at"] = 311
        with self.assertRaisesRegex(ValueError, "restart boundary"):
            self.verify()

    def test_checkpoint_substitution(self):
        self.checkpoint.write_bytes(b"other marker")
        with self.assertRaisesRegex(ValueError, "changed checkpoint"):
            self.verify()

    def test_model_clock_reset_on_resume(self):
        self.rows[312]["net"].update(start=1, end=50000)
        with self.assertRaisesRegex(ValueError, "simulation gap"):
            self.verify()

    def test_duplicate_row_number_on_resume(self):
        self.rows[312]["i"] = 311
        with self.assertRaisesRegex(ValueError, "row order"):
            self.verify()

    def test_tied_potentials_cannot_choose_a_port(self):
        self.rows[0]["noise"]["drive"][1] = 1
        with self.assertRaisesRegex(ValueError, "spontaneous readout"):
            self.verify()

    def test_key_sent_before_motor_proposal(self):
        self.rows[0]["proposed"] = self.actions[1]["t"]+1
        with self.assertRaisesRegex(ValueError, "timing or key mismatch"):
            self.verify()

    def test_wrong_probe_order_even_if_the_device_log_agrees(self):
        a, b = self.rows[624:626]
        a["expected"], b["expected"] = b["expected"], a["expected"]
        for row in (a, b):
            down = next(e for e in self.actions if e["t"] == row["t"]+20)
            down["values"] = [row["expected"]]
        with self.assertRaisesRegex(ValueError, "schedule or readout"):
            self.verify()

    def test_external_answer_cannot_count_as_neural(self):
        for event in self.actions:
            if event["origin"] == "neuronal":
                event["origin"] = "extern"
        with self.assertRaisesRegex(ValueError, "timing or key mismatch"):
            self.verify()

    def test_probe_winner_contradicts_recorded_potentials(self):
        self.rows[624]["net"]["drive"][1] = 2
        with self.assertRaisesRegex(ValueError, "test readout"):
            self.verify()

    def test_bad_potentials_are_not_silence(self):
        for invalid in ([0]*25, [0]*25+[float("nan")]):
            with self.subTest(drive=invalid):
                self.rows[650]["net"]["drive"] = invalid
                with self.assertRaisesRegex(ValueError, "invalid drive"):
                    self.verify()

    def test_negative_port_cannot_alias_the_last_key(self):
        row = self.rows[624]
        row.update(port=-1, sent="a")
        row["net"].update(choice=-1, drive=[0]*25+[1])
        next(e for e in self.actions if e["origin"] == "neuronal")["values"] = ["a"]
        with self.assertRaisesRegex(ValueError, "invalid port"):
            self.verify()

    def test_missing_release(self):
        self.actions.pop()
        with self.assertRaisesRegex(ValueError, "missing key release"):
            self.verify()

    def test_missing_final_tap(self):
        del self.actions[-2:]
        with self.assertRaisesRegex(ValueError, "missing key tap"):
            self.verify()

    def test_extra_tap_after_experiment(self):
        self.tap(self.rows[-1]["sampled"]+1, "extern", "x")
        with self.assertRaisesRegex(ValueError, "extra inputs"):
            self.verify()

    def test_learning_during_frozen_zoom(self):
        self.rows[650]["net"]["movement"] = 0.01
        with self.assertRaisesRegex(ValueError, "plastic test"):
            self.verify()
