"""Build the preregistered appearance using the original step scene builder."""

import importlib.util
from pathlib import Path
import sys


APPEARANCE = (
    (-0.190, 0.035, ((0.027, 0.23, 0.49), (0.052, 0.61, 0.90)),
     ("110001", "001011", "101110", "011001", "100101", "010110")),
    (0.193, -0.094, ((0.70, 0.205, 0.048), (0.95, 0.39, 0.066)),
     ("010011", "101001", "111010", "010100", "100011", "011010")),
)


if __name__ == "__main__":
    script = Path(__file__).resolve().parents[1] / "step_transfer/prepare.py"
    spec = importlib.util.spec_from_file_location("nerva_step_scenes", script)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    builder.APPEARANCES = {"confirmation": APPEARANCE}
    builder.prepare(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
