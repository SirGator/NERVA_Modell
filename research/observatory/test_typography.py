"""Steady-caret setup has a recorded physical boundary before task entry."""
from hashlib import sha256
import unittest

from . import audit_task, instruction


def setup(points):
    actions = []

    def add(kind, *values):
        actions.append(dict(type=kind, values=list(values), origin="extern", t=len(actions)))

    def type_keys(sequence):
        for chord in sequence:
            add("keys", *chord)
            add("keys")

    doc = "Type just the first letter of a9"
    add("document", "open")
    add("caret")
    for kind, values, _ in instruction.display_actions(points, "caret"):
        add(kind, *values)
    add("editor")
    type_keys([["alt", "f2"], ["ctrl", "a"], *instruction.keypresses("mousepad"), ["ret"]])
    add("font", points)
    for kind, values, _ in instruction.display_actions(points, "font"):
        add(kind, *values)
    add("compose")
    type_keys(instruction.keypresses(doc))
    add("save")
    type_keys([["ctrl", "s"], ["ctrl", "a"], *instruction.keypresses(instruction.DOCUMENT), ["ret"]])
    add("handover")
    return dict(document=dict(preopened=True, fixed_clock=True, steady_type=points,
                              sha256=sha256(doc.encode()).hexdigest())), actions


class TypographyTests(unittest.TestCase):
    def test_isolated_display_and_assignment(self):
        for size in (10, 28):
            meta, actions = setup(size)
            self.assertEqual(audit_task.audit_document(meta, actions), "Type just the first letter of a9")
            meta["document"]["steady_type"] = 38-size
            with self.assertRaisesRegex(ValueError, "typography"):
                audit_task.audit_document(meta, actions)

    def test_edited_launcher_or_setting_rejected(self):
        for change in (["p"], ["8"], ["alt", "f10"], ["left", True]):
            meta, actions = setup(28)
            next(a for a in actions if a["values"] == change)["values"] = ["x"]
            with self.assertRaisesRegex(ValueError, "typography"):
                audit_task.audit_document(meta, actions)

    def test_other_points_rejected(self):
        for size in (True, 28., 12, 144):
            with self.assertRaises(ValueError):
                list(instruction.display_actions(size, "font"))
