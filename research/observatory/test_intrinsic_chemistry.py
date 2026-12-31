from contextlib import redirect_stdout
from io import StringIO
from unittest import TestCase
from unittest.mock import patch

from . import intrinsic_chemistry as chemistry
from .intrinsic_evidence import fingerprint
from .line_history import read


class ChemistryTests(TestCase):
    def test_constant_gate_and_unmodified_reference(self):
        data = read(chemistry.RESULT)
        with redirect_stdout(StringIO()):
            chemistry.verify(data)
            stage = data["33025"]
            for field, value in (("gate", 0.0), ("concentration", 0.0)):
                with (
                    patch.dict(stage["summary"]["blocks"][0]["arms"]["Fflat"], {field: value}),
                    patch.dict(stage["probe"]),
                    self.assertRaisesRegex(ValueError, "fixed gate"),
                ):
                    stage["probe"]["summary_sha256"] = fingerprint(stage["summary"])
                    chemistry.verify(data)

    def test_original_f_is_not_refitted(self):
        data = read(chemistry.RESULT)
        stage = data["33026"]
        stage["summary"]["branches"]["F"] = "different"
        stage["probe"]["summary_sha256"] = fingerprint(stage["summary"])
        with redirect_stdout(StringIO()), self.assertRaisesRegex(ValueError, "failed replay"):
            chemistry.verify(data)
