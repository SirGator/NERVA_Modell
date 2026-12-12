"""Public observations for the build planner."""
import unittest

from planner import report, roots


def plan(names, imports, targets, edited):
    return dict(nodes=list(names), edges=[list(pair) for pair in imports.split()],
                left=list(targets), right=list(edited))


class CheckBuild(unittest.TestCase):
    def test_roots(self):
        self.assertEqual(roots(plan("abc", "ab bc", "a", "c")), ["a"])

    def test_incremental(self):
        cases = [
            ("abcd", "ab bc cd", "a", "d", "abcd"),
            ("abcd", "ab bc cd", "a", "b", "ab"),
            ("abcd", "ab bc cd", "b", "d", "bcd"),
            ("abcd", "ab bc cd", "c", "a", ""),
            ("abcd", "ab ac bd cd", "a", "b", "ab"),
            ("abcde", "ab ac bd ce", "a", "e", "ace"),
            ("abcdef", "ab ac bd ce fe", "a", "de", "abcde"),
            ("abcdef", "ab ac bd ce fe", "bf", "e", "ef"),
            ("abcd", "ab bc ca dc", "c", "a", "abc"),
            ("abcd", "ab bc ca dc", "d", "b", "abcd"),
            ("abcd", "aa ab", "bd", "ad", "d"),
            ("abc", "", "ab", "bc", "b"),
            ("ab", "ab", "", "a", ""),
            ("ab", "ab", "a", "", ""),
            ("abcde", "ab bc de", "a", "e", ""),
            ("abcdefg", "ab bc cd de ef fg", "ab", "fg", "abcdefg"),
        ]
        for names, links, targets, edited, expected in cases:
            with self.subTest(targets=targets, edited=edited, edges=links):
                data = plan(names, links, targets, edited)
                self.assertEqual(report(data)["rebuild"], list(expected))
