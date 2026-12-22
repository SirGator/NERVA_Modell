import csv
import math
import json
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baby0.state import MAX_BYTES, MAX_RECORD_BYTES
from baby0.vm import (
    HEIGHT, HERE, WIDTH, ROOM_CURSOR, Surface, guest_boot, painted_cursor_guest_source,
    rendered_cursor_matches,
)
from neural_scaling import runner

from . import layout
from .checkpoint_report import ARMS as CHECKPOINT_ARMS, compare_checkpoints, wait_for_checkpoints
from .motors import summarize
from .report import compare
from .study import (
    FOLLOWUP_ARMS, MAX_JOURNAL_BYTES, MOTOR_ADAPTATION_ARMS, STEP_US, cycle_exit_action, earliest_group,
    earliest_group, main as study_main, reachable_action, reachable_quorum_delays,
    stationary_action_reentry, validate_click,
)

from .workflow import NoteWorkflow

RESULTS = Path(__file__).with_name("results")


class RelocatedLayout(unittest.TestCase):
    def test_guest_click_identity_and_state_follow_the_relocated_panel(self):
        source = layout.guest_source(False, True)
        namespace = {"__name__": "workbench_test_guest"}
        exec(compile(source, "workbench_test_guest", "exec"), namespace)
        with TemporaryDirectory() as work:
            panel = namespace["Toys"](Path(work) / "note")
            for block in (0, 3, 6, 9):
                panel.layout = layout.layout_for_block(block, 3)
                cell = layout.LAYOUTS[panel.layout].index(1)
                xy = (100 + 300 * (cell % 4), 150 + 200 * (cell // 4))
                self.assertEqual(layout.function_at(xy, panel.layout), "count")
                self.assertEqual(panel.click(*xy), {"click": "count", "used": True})
            self.assertEqual(panel.values[1], 4)
            self.assertEqual(sum(panel.values), 4)
        self.assertIsNone(layout.guest_source(False, False))
        self.assertEqual(layout.guest_source(True, False), painted_cursor_guest_source())


class JournalCapacity(unittest.TestCase):
    def test_day_long_run_records_fit_the_baby1_journal_limit(self):
        steps = 24 * 60 * 60 * 1_000_000 // STEP_US
        records = steps + math.ceil(steps / 8333) + 2 * math.ceil(steps / 2500) + 2
        self.assertEqual(steps, 3_600_000)
        self.assertLess(MAX_BYTES, records * MAX_RECORD_BYTES)
        self.assertLess(records * MAX_RECORD_BYTES, MAX_JOURNAL_BYTES)


class ClickReceipts(unittest.TestCase):
    def test_post_receipts_match_guest_protocol(self):
        validate_click({"click": "post", "used": True, "post": "aabb"})
        validate_click({"click": "post", "used": False})
        for event in (
            {"click": "post", "used": True},
            {"click": "post", "used": True, "post": "x"},
            {"click": "post", "used": True, "post": "a" * 49},
            {"click": "post", "used": False, "post": "a"},
            {"click": "light", "used": True, "post": "a"},
        ):
            with self.subTest(event=event), self.assertRaises(ValueError):
                validate_click(event)


class RenderedCursor(unittest.TestCase):
    def test_painted_cursor_guest_stages_only_the_opt_in_source(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            self.assertEqual(guest_boot(root, None), HERE / "boot.sh")
            source = painted_cursor_guest_source()
            self.assertIn(b"Gdk.CursorType.BLANK_CURSOR", source)
            self.assertIn(b"circle(*s.cursor, 15,", source)
            boot = guest_boot(root, source)
            self.assertEqual(boot.resolve(), HERE / "boot.sh")
            self.assertEqual(boot.with_name("guest.py").read_bytes(), source)
            self.assertNotEqual((HERE / "guest.py").read_bytes(), source)

    @staticmethod
    def frame(x, y):
        screen = bytearray(3 * WIDTH * HEIGHT)
        for px, py in ((x - 14, y), (x, y - 14)):
            start = 3 * (py * WIDTH + px)
            screen[start:start + 3] = ROOM_CURSOR
        return bytes(screen)

    def test_equal_stale_frames_do_not_satisfy_optical_cursor_check(self):
        stale, fresh = self.frame(340, 194), self.frame(340, 226)
        self.assertTrue(rendered_cursor_matches(stale, (340, 194)))
        self.assertFalse(rendered_cursor_matches(stale, (340, 226)))
        surface = Surface(Path("/tmp"), None, None, (340, 226))
        surface.verify_rendered_cursor = True
        with patch.object(surface, "read", side_effect=[stale, stale, fresh, fresh]), \
                patch("baby0.vm.time.sleep"):
            self.assertEqual(surface.settled_frame(), (fresh, 4))


class ReachableQuorum(unittest.TestCase):
    def test_quorum_window_includes_boundary_and_excludes_late_actions(self):
        result = {"quorum_us": [100, 115, 116, None, None, None, None]}
        self.assertEqual(earliest_group(result), ("left",))
        self.assertEqual(earliest_group(result, window_us=15), ("left", "right"))
        self.assertEqual(earliest_group({"quorum_us": [None] * 7}, window_us=15), ())
        delayed_click = {"quorum_us": [123, None, 100, None, 122, None, None]}
        self.assertEqual(earliest_group(delayed_click, window_us=21), ("up",))
        self.assertEqual(earliest_group(delayed_click, window_us=22), ("up", "click"))
        self.assertEqual(earliest_group(delayed_click, window_us=15, excluded=("up",)), ("left", "click"))
        self.assertEqual(earliest_group(result, excluded=("left",)), ("right",))

    def test_quorum_delays_distinguish_stationary_and_displacing_actions(self):
        xy = (80, 200)
        self.assertEqual(reachable_quorum_delays(
            {"quorum_us": [1, 5, None, None, 2, None, None]}, xy,
        ), (1, 4))
        self.assertEqual(reachable_quorum_delays(
            {"quorum_us": [1, 1, None, None, None, None, None]}, xy,
        ), (0, 0))
        self.assertEqual(reachable_quorum_delays(
            {"quorum_us": [1, None, None, None, None, None, None]}, xy,
        ), (None, None))

    def test_stationary_action_cycle_requires_two_distinct_actions(self):
        self.assertTrue(stationary_action_reentry(["click", "b"], "click"))
        self.assertFalse(stationary_action_reentry(["click", "click"], "click"))
        self.assertFalse(stationary_action_reentry(["b"], "b"))
        self.assertFalse(stationary_action_reentry(["click", "b"], "a"))

    def test_only_blocked_actions_are_replaced(self):
        result = {"action": "left", "quorum_us": [1, 5, 5, None, 6, None, None]}
        self.assertEqual(reachable_action(result, (100, 200)), "left")
        self.assertEqual(reachable_action(result, (80, 200)), "right")
        result["quorum_us"] = [1, None, None, None, None, None, None]
        self.assertEqual(reachable_action(result, (80, 200)), "wait")


    def test_cycle_exit_requires_two_distinct_repeated_positions(self):
        left, right = (144, 386), (176, 386)
        result = {"action": "left", "quorum_us": [1, 4, 3, None, 2, None, None]}
        self.assertEqual(cycle_exit_action(result, right, [left, right]), "left")
        self.assertEqual(cycle_exit_action(result, right, [left, right, left, right]), "up")
        result["quorum_us"] = [1, None, None, None, 2, None, None]
        self.assertEqual(cycle_exit_action(result, right, [left, right, left, right]), "left")


class CheckpointReport(unittest.TestCase):
    def test_quorum_controls_match_the_instruction_and_guest(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            for arm in ("joint-quorum-window", "frozen", "random"):
                folder = root / f"90602-{arm}"
                folder.mkdir()
                (folder / "manifest.json").write_text(json.dumps({
                    "seed": 90602, "arm": arm, "note_target": "ab", "painted_cursor_only": True,
                }))
                rows = [{"kind": "start"}, {"kind": "note_instruction"},
                        {"kind": "position", "after": "same"},
                        {"kind": "live", "result": {"cells": 1, "edges": 2, "topology": 3}}]
                (folder / "journal.jsonl").write_text("\n".join(map(json.dumps, rows)))

            def audited(folder, *, at_step):
                return dict(json.loads((folder / "manifest.json").read_text()), steps=at_step)

            with patch("baby1_workbench.checkpoint_report.audit", side_effect=audited):
                reports = compare_checkpoints(root, 90602, 2500, quorum_controls=True)
                self.assertEqual([row["arm"] for row in reports], ["joint-quorum-window", "frozen", "random"])
                path = root / "90602-random/manifest.json"
                path.write_text(path.read_text().replace('"ab"', '"ba"'))
                with self.assertRaisesRegex(ValueError, "configuration differs"):
                    compare_checkpoints(root, 90602, 2500, quorum_controls=True)

    def test_native_replay_dispatches_to_audit_without_starting_a_guest(self):
        argv = ["study", "existing-run", "--replay-native"]
        with patch("sys.argv", argv), patch("builtins.print"), \
                patch("baby1_workbench.study.audit", return_value={}) as audit, \
                patch("baby1_workbench.study.run") as run:
            study_main()
        audit.assert_called_once_with(Path("existing-run").resolve(), None, True, at_step=None)
        run.assert_not_called()

    def test_wait_tracks_each_arms_committed_checkpoint(self):
        with TemporaryDirectory() as work:
            first, second = (Path(work) / name for name in ("first", "second"))
            first.mkdir()
            second.mkdir()
            (first / "current.json").write_text('{"step": 25}')
            with self.assertRaisesRegex(ValueError, "pending in: second"):
                wait_for_checkpoints([first, second], 25, 0)
            (second / "current.json").write_text('{"step": 20}')
            with patch("baby1_workbench.checkpoint_report.time.sleep",
                       side_effect=lambda _: (second / "current.json").write_text('{"step": 25}')):
                wait_for_checkpoints([first, second], 25, 30)

    def test_motor_duration_compares_native_arms(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            manifests = []
            rows = [
                {"kind": "start"},
                {"kind": "position", "after": "same"},
                {"kind": "live", "result": {"cells": 1, "edges": 2, "topology": 3}},
            ]
            for name, arm in zip(("adaptation", "two-step", "slow-threshold"),
                                 MOTOR_ADAPTATION_ARMS, strict=True):
                folder = root / name
                folder.mkdir()
                path = folder / "manifest.json"
                config = {"seed": 90602, "arm": arm, "block_steps": 8333}
                path.write_text(json.dumps(config))
                (folder / "journal.jsonl").write_text("\n".join(map(json.dumps, rows)))
                manifests.append((path, config))

            def audited(folder, *, at_step):
                return dict(json.loads((folder / "manifest.json").read_text()), steps=at_step)

            with patch("baby1_workbench.checkpoint_report.audit", side_effect=audited):
                report = compare_checkpoints(root, 90602, 2500, motor_duration=True)
                self.assertEqual(tuple(row["arm"] for row in report), MOTOR_ADAPTATION_ARMS[:2])
                report = compare_checkpoints(root, 90602, 2500, motor_threshold=True)
                self.assertEqual(tuple(row["arm"] for row in report), MOTOR_ADAPTATION_ARMS[::2])
                path, config = manifests[1]
                path.write_text(json.dumps(dict(config, reachable_quorum=True)))
                with self.assertRaisesRegex(ValueError, "requires native actions"):
                    compare_checkpoints(root, 90602, 2500, motor_duration=True)

    def test_cycle_control_pair_requires_both_flags_for_the_treated_arm(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            arm = "joint-motor-adaptation"
            baseline = {"seed": 90602, "arm": arm, "block_steps": 8333}
            treated = dict(baseline, reachable_quorum=True, avoid_position_cycle=True)
            rows = [
                {"kind": "start"},
                {"kind": "position", "after": "same"},
                {"kind": "live", "result": {"cells": 1, "edges": 2, "topology": 3}},
            ]
            for name, config in (("adaptation", baseline), ("cycle-control", treated)):
                folder = root / name
                folder.mkdir()
                (folder / "manifest.json").write_text(json.dumps(config))
                (folder / "journal.jsonl").write_text("\n".join(map(json.dumps, rows)))

            with patch("baby1_workbench.checkpoint_report.audit",
                       return_value={"arm": arm, "seed": 90602, "steps": 2500}):
                self.assertEqual(len(compare_checkpoints(root, 90602, 2500, cycle_control=True)), 2)
                treated.pop("avoid_position_cycle")
                (root / "cycle-control" / "manifest.json").write_text(json.dumps(treated))
                with self.assertRaisesRegex(ValueError, "unexpected avoid_position_cycle"):
                    compare_checkpoints(root, 90602, 2500, cycle_control=True)

    def test_comparison_requires_matched_initial_observations(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            for arm in CHECKPOINT_ARMS:
                folder = root / f"90601-{arm}"
                folder.mkdir()
                (folder / "manifest.json").write_text(json.dumps({"seed": 90601, "arm": arm}))
                rows = [
                    {"kind": "start"},
                    {"kind": "position", "after": "same"},
                    {"kind": "live", "result": {"cells": 1, "edges": 2, "topology": 3}},
                ]
                (folder / "journal.jsonl").write_text("\n".join(map(json.dumps, rows)))

            def audited(folder, *, at_step):
                return {"arm": folder.name.split("-", 1)[1], "seed": 90601, "steps": at_step}

            with patch("baby1_workbench.checkpoint_report.audit", side_effect=audited):
                self.assertEqual(len(compare_checkpoints(root, 90601, 2500)), 3)
                journal = root / "90601-random" / "journal.jsonl"
                journal.write_text(journal.read_text().replace('"same"', '"different"'))
                with self.assertRaisesRegex(ValueError, "initial image"):
                    compare_checkpoints(root, 90601, 2500)


    def test_motor_feedback_pair_allows_only_the_expected_difference(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            cfg = {"seed": 90602, "arm": "joint-tie-break", "block_steps": 8333}
            rows = [
                {"kind": "start"},
                {"kind": "position", "after": "same"},
                {"kind": "live", "result": {"cells": 1, "edges": 2, "topology": 3}},
            ]
            for name in ("native", "feedback"):
                folder = root / name
                folder.mkdir()
                (folder / "journal.jsonl").write_text("\n".join(map(json.dumps, rows)))
                manifest = cfg if name == "native" else dict(cfg, motor_feedback=True)
                (folder / "manifest.json").write_text(json.dumps(manifest))

            def audited(folder, *, at_step):
                return {"arm": cfg["arm"], "seed": cfg["seed"], "steps": at_step,
                        "name": folder.name}

            with patch("baby1_workbench.checkpoint_report.audit", side_effect=audited):
                report = compare_checkpoints(root, 90602, 5000, motor_feedback=True)
                self.assertEqual([row["name"] for row in report], ["native", "feedback"])
                manifest = root / "feedback" / "manifest.json"
                manifest.write_text(json.dumps(dict(cfg, motor_feedback=True, block_steps=1000)))
                with self.assertRaisesRegex(ValueError, "configuration differs"):
                    compare_checkpoints(root, 90602, 5000, motor_feedback=True)
                manifest.write_text(json.dumps(cfg))
                with self.assertRaisesRegex(ValueError, "unexpected motor feedback"):
                    compare_checkpoints(root, 90602, 5000, motor_feedback=True)
                cfg["arm"] = "joint-quorum-window"
                (root / "native" / "manifest.json").write_text(json.dumps(cfg))
                manifest.write_text(json.dumps(dict(cfg, motor_feedback=True)))
                report = compare_checkpoints(root, 90602, 5000, quorum_feedback=True)
                self.assertEqual([row["name"] for row in report], ["native", "feedback"])


    def test_adaptation_pairs_require_the_same_regulation_and_native_actions(self):
        for flag, name, arm in (
            ("motor_homeostasis", "homeostasis", "joint-motor-homeostasis"),
            ("sensory_adaptation", "sensory", "joint-sensory-adaptation"),
        ):
            with self.subTest(arm=arm), TemporaryDirectory() as work:
                root = Path(work)
                cfg = {"seed": 90602, "block_steps": 8333, "motor_feedback": True}
                arms = {"regulation": "joint-motor-regulation", name: arm}
                rows = [
                    {"kind": "start"},
                    {"kind": "position", "after": "same"},
                    {"kind": "live", "result": {"cells": 1, "edges": 2, "topology": 3}},
                ]
                for label, mode in arms.items():
                    folder = root / label
                    folder.mkdir()
                    (folder / "manifest.json").write_text(json.dumps(dict(cfg, arm=mode)))
                    (folder / "journal.jsonl").write_text("\n".join(map(json.dumps, rows)))

                def audited(folder, *, at_step):
                    return {"seed": 90602, "arm": arms[folder.name], "steps": at_step}

                with patch("baby1_workbench.checkpoint_report.audit", side_effect=audited):
                    report = compare_checkpoints(root, 90602, 2500, **{flag: True})
                    self.assertEqual([item["arm"] for item in report], list(arms.values()))
                    manifest = root / name / "manifest.json"
                    manifest.write_text(json.dumps(dict(cfg, arm=arm, reachable_quorum=True)))
                    with self.assertRaisesRegex(ValueError, "requires native actions"):
                        compare_checkpoints(root, 90602, 2500, **{flag: True})

    def test_motor_adaptation_keeps_the_same_start_and_seed(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            arms = {"native": "joint-tie-break", "adaptation": "joint-motor-adaptation",
                    "frozen": "frozen", "random": "random"}
            rows = [
                {"kind": "start"},
                {"kind": "position", "after": "same"},
                {"kind": "live", "result": {"cells": 1, "edges": 2, "topology": 3}},
            ]
            for name, arm in arms.items():
                folder = root / name
                folder.mkdir()
                (folder / "manifest.json").write_text(json.dumps({"seed": 90602, "arm": arm}))
                (folder / "journal.jsonl").write_text("\n".join(map(json.dumps, rows)))

            def audited(folder, *, at_step):
                return {"arm": arms[folder.name], "seed": 90602, "steps": at_step}

            with patch("baby1_workbench.checkpoint_report.audit", side_effect=audited):
                report = compare_checkpoints(root, 90602, 2500, motor_adaptation=True)
                self.assertEqual([row["arm"] for row in report], list(arms.values())[:2])
                report = compare_checkpoints(root, 90602, 2500, motor_adaptation=True,
                                             include_controls=True)
                self.assertEqual([row["arm"] for row in report], list(arms.values()))
                guest = root / "adaptation" / "manifest.json"
                guest.write_text(json.dumps({"seed": 90602, "arm": arms["adaptation"],
                                             "note_target": "ab"}))
                with self.assertRaisesRegex(ValueError, "configuration differs"):
                    compare_checkpoints(root, 90602, 2500, motor_adaptation=True)


class NoteWorkflowReceipts(unittest.TestCase):
    def test_cli_passes_note_target_to_the_runner(self):
        from .study import main

        with patch("sys.argv", ["study", "trial", "--note-target", "ab", "--note-symbols"]), \
                patch("baby1_workbench.study.run") as run:
            main()
        self.assertEqual(run.call_args.kwargs["note_target"], "ab")
        self.assertTrue(run.call_args.kwargs["note_symbols"])

    def test_guest_displays_only_the_symbols_of_an_explicit_two_letter_cue(self):
        from baby0.guest import message_display
        from .study import note_instruction

        for target in ("ab", "ba", "aa", "bb"):
            plain = note_instruction(target)
            self.assertEqual(message_display(plain), (plain, ""))
            self.assertEqual(message_display(note_instruction(target, symbols=True)), (plain, target))
        with self.assertRaisesRegex(ValueError, "exactly two"):
            note_instruction("aba", symbols=True)

    def test_task_requires_the_requested_restored_note(self):
        workflow = NoteWorkflow(target="ab")
        for letter in ("a", "ab"):
            for key in letter:
                workflow.observe({"key": key})
            workflow.observe({"click": "write", "used": True})
            workflow.observe({"click": "erase", "used": True})
            workflow.observe({"click": "read", "used": True})
            workflow.observe({"click": "post", "used": True, "post": letter})
        for key in "ab":
            workflow.observe({"key": key})
        workflow.observe({"click": "post", "used": True, "post": "ab"})
        self.assertEqual(workflow.restored_posts, 2)
        self.assertEqual(workflow.target_counts(), {
            "target_compositions": 2, "target_saves": 1, "target_restorations": 1,
            "target_posts": 2, "target_restored_posts": 1,
        })

    def test_only_a_changed_then_restored_note_earns_post_credit(self):
        workflow = NoteWorkflow()
        for event in (
            {"key": "a"},
            {"click": "write", "used": True},
            {"click": "read", "used": True},
            {"click": "post", "used": True, "post": "a"},
            {"click": "read", "used": True},
            {"click": "read", "used": True},
            {"click": "post", "used": True, "post": "a"},
            {"click": "read", "used": True},
            {"key": "b"},
            {"click": "post", "used": True, "post": "ab"},
        ):
            workflow.observe(event)
        self.assertEqual(workflow.restorations, 2)
        self.assertEqual(workflow.restored_posts, 1)
        with self.assertRaisesRegex(ValueError, "posted text differs"):
            workflow.observe({"click": "post", "used": True, "post": "a"})


class WorkbenchResults(unittest.TestCase):
    def setUp(self):
        self.records = runner.load(RESULTS / "observations.json.gz")["records"]

    def test_paired_report_reproduces_without_private_guest_state(self):
        table = compare(self.records)
        with (RESULTS / "sessions.csv").open() as stream:
            published = list(csv.DictReader(stream))
        self.assertEqual(published, [
            {key: "" if value is None else str(value) for key, value in row.items()}
            for row in table
        ])

    def test_quorum_diagnosis_reproduces_baseline_motor_counts(self):
        rows = summarize({"records": self.records})
        with (RESULTS / "motors.csv").open() as stream:
            published = list(csv.DictReader(stream))
        self.assertEqual(published, [{key: str(value) for key, value in row.items()} for row in rows])
        joint = [row for row in rows if row["arm"] == "joint"]
        self.assertEqual(sum(row["tie"] for row in joint), 52)
        self.assertEqual(sum(row["no_quorum"] for row in joint), 6)

    def test_every_visible_function_is_a_native_click_and_reuse_crosses_blocks(self):
        totals = Counter()
        for record in self.records:
            summary = record["summary"]
            arm = summary["arm"]
            cutoff = 3 * record["config"]["block_steps"]
            early, late = set(), set()
            count = 0
            for row in record["journal"]:
                if row["kind"] != "live" or not row["event"].get("used") or row["rgb"] == row["after"]:
                    continue
                self.assertEqual(row["result"]["action"], "click")
                phase = early if row["step"] <= cutoff else late
                phase.add(row["event"]["click"])
                count += 1
            self.assertEqual(set(summary["discovered"]), early)
            self.assertEqual(set(summary["reused"]), early & late)
            self.assertEqual(summary["visible_uses"], count)
            totals[arm] += count
        self.assertEqual(totals, {"joint": 14, "frozen": 10, "random": 21})


class TieBreakResults(unittest.TestCase):
    def test_only_the_earliest_tied_groups_are_eligible(self):
        self.assertEqual(
            earliest_group({"quorum_us": [None, 4, 2, None, 2, None, 3]}), ("up", "click")
        )
        self.assertEqual(earliest_group({"quorum_us": [None] * 7}), ())

    def test_followup_resolves_only_ties_and_replays_both_seeds(self):
        directory = Path(__file__).with_name("tie_break_results")
        records = runner.load(directory / "observations.json.gz")["records"]
        compare(records, FOLLOWUP_ARMS)
        for record in records:
            if record["config"]["arm"] != "joint-tie-break":
                continue
            resolved = 0
            for row in record["journal"]:
                if row["kind"] != "live":
                    continue
                result = row["result"]
                eligible = earliest_group(result)
                if len(eligible) > 1:
                    self.assertIn(result["action"], eligible)
                    resolved += 1
                else:
                    self.assertEqual(result["action"], result["native"])
            self.assertGreater(resolved, 0)
        rows = summarize({"records": records})
        with (directory / "motors.csv").open() as stream:
            self.assertEqual(list(csv.DictReader(stream)), [
                {key: str(value) for key, value in row.items()} for row in rows
            ])


if __name__ == "__main__":
    unittest.main()
