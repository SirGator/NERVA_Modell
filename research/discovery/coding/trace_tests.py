"""Instrument one explicitly selected trusted unittest suite in a disposable copy."""
from copy import deepcopy
import inspect
import json
from pathlib import Path
import sys
import unittest


def trace(check):
    root = Path.cwd()
    entries, calls, observations = {}, [], []
    original = unittest.TestCase.assertEqual

    def profile(frame, event, result):
        if event not in ("call", "return"):
            return
        code = frame.f_code
        if (code.co_argcount != 1 or code.co_qualname != code.co_name
                or code.co_kwonlyargcount or code.co_flags & (inspect.CO_VARARGS | inspect.CO_VARKEYWORDS)):
            return
        if event == "call":
            x = frame.f_locals[code.co_varnames[0]]
            if type(x) not in (dict, list):
                return
            module = Path(code.co_filename)
            if module.parent == root and module.name != check:
                entries[frame] = (module.name, code.co_name, deepcopy(x))
        elif frame in entries:
            module, function, x = entries.pop(frame)
            if type(result) in (list, int):
                # Retain identity as well as a snapshot to reject mutated values.
                calls.append((module, function, x, result, deepcopy(result)))

    def compare(self, actual, expected, *args, **kwargs):
        pending = calls.copy()
        calls.clear()
        if type(actual) is dict and type(expected) is dict:
            outputs = [(key, value, expected[key]) for key, value in actual.items()
                       if key in expected and isinstance(key, str)]
        else:
            outputs = [(None, actual, expected)]
        for module, name, x, result, snapshot in pending:
            for field, a, b in outputs:
                if a is result and a == snapshot and type(a) is type(b):
                    observations.append(dict(test=self.id(), module=module, function=name, field=field,
                                             input=x, actual=snapshot, expected=deepcopy(b)))
        return original(self, actual, expected, *args, **kwargs)

    class Result(unittest.TestResult):
        def startTest(self, test):
            calls.clear()
            super().startTest(test)

    suite = unittest.defaultTestLoader.discover(".", pattern=check)
    result = Result()
    unittest.TestCase.assertEqual = compare
    sys.setprofile(profile)
    try:
        suite.run(result)
    finally:
        sys.setprofile(None)
        unittest.TestCase.assertEqual = original
    return dict(tests=result.testsRun, errors=len(result.errors), failures=len(result.failures),
                observations=observations)


if __name__ == "__main__":
    sys.path.insert(0, str(Path.cwd()))
    Path(sys.argv[2]).write_text(json.dumps(trace(sys.argv[1]), sort_keys=True) + "\n")
