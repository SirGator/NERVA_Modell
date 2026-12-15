"""Generate LR-0078 comparison bytes from a detached copy of the old source."""

import argparse
import os
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
root = args.archive.resolve() / "NERVA_Modell/research"
source = root / "tests/aesm_checkpoint.rs"
path = root / "tests/export_legacy.rs"
if (
    subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    != "11740bb0ae221ee5d192e41c73080da8b2d3f7e6"
):
    raise ValueError("use a detached copy from archive.sh")
text = source.read_text().split("#[test]\nfn postcard_preserves")[0]
text = text.replace(
    "fn recipe() -> AesmConfig {",
    """fn recipe() -> AesmConfig {
    let motion = std::env::var("MOBILE").unwrap() == "1";""",
)
text = text.replace(
    "mobility: Some(",
    "prices: nerva::framework::aesm::Prices { movement: 37, ..Default::default() }, mobility: motion.then_some(",
)
text = text.replace("(1, 1, 1));", "(1, u64::from(recipe().mobility.is_some()), 1));")
text = text.replace("    runtime::ObservationEvent,\n", "")
text += """
#[test]
fn export_legacy() {
    let mut a = first_window();
    let dir = std::path::PathBuf::from(std::env::var("OUTPUT").unwrap());
    let prefix = if recipe().mobility.is_some() { "moving" } else { "fixed" };
    std::fs::write(dir.join(format!("{prefix}.json")), serde_json::to_vec_pretty(a.config()).unwrap()).unwrap();
    std::fs::write(dir.join(format!("{prefix}.bin")), postcard::to_stdvec(&a).unwrap()).unwrap();
    if prefix == "fixed" {
        for t in [1000, 2000, 3000, 4000] {
            drive(&mut a, t);
            a.run_window(SimTime(t+1000), true).unwrap();
        }
        std::fs::write(dir.join("continued.bin"), postcard::to_stdvec(&a).unwrap()).unwrap();
    }
}
"""
args.output.mkdir()
with path.open("x") as f:
    f.write(text)
try:
    for mobile in ("0", "1"):
        subprocess.run(
            [
                "cargo",
                "test",
                "--offline",
                "--locked",
                "--jobs",
                "4",
                "--test",
                "export_legacy",
                "export_legacy",
            ],
            check=True,
            cwd=root,
            env={**os.environ, "MOBILE": mobile, "OUTPUT": str(args.output.resolve())},
        )
finally:
    path.unlink()
