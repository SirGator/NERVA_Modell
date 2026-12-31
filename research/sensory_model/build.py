"""Build a sensory example or the regular VM against NERVA without switching its checkout."""

import json
import os
import subprocess
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from tarfile import open as open_tar
from tempfile import TemporaryDirectory

# This revision of NERVA main includes the cell budgets, ports and native
# observations required by the research crate. Read only the Git objects.
REVISION = "4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51"
INTRINSIC_REVISION = "2b5264e670ad6496bb074e954208c9d256ff0e41"
RESEARCH = Path(__file__).resolve().parents[1]


def build(
    *,
    offline=False,
    test=False,
    placement=False,
    vm=False,
    observer=False,
    motor_mass=False,
    motor_growth=False,
    region_joint=False,
    line_information=False,
    intrinsic_line=False,
):
    if (
        sum(
            (
                placement,
                vm,
                observer,
                motor_mass,
                motor_growth,
                region_joint,
                line_information,
                intrinsic_line,
            )
        )
        > 1
    ):
        raise ValueError("Pro Aufruf nur ein Ziel bauen.")
    repo = RESEARCH.parents[1] / "NERVA"
    revision = INTRINSIC_REVISION if intrinsic_line else REVISION
    archive = subprocess.check_output(
        ["git", "-C", str(repo), "archive", revision, "Cargo.toml", "src"]
    )
    target = RESEARCH / "target"
    target.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=target, prefix="sensory-framework-") as directory:
        with open_tar(fileobj=BytesIO(archive)) as files:
            files.extractall(directory, filter="data")
        override = "paths=" + json.dumps([directory], ensure_ascii=False)
        commands = ["build", "test"] if test else ["build"]
        for command in commands:
            args = [
                "cargo",
                "--config",
                override,
                command,
                "--locked",
                "--release",
            ]
            if vm:
                args.extend(
                    [
                        "--manifest-path",
                        str(RESEARCH.parent / "Modell" / "Cargo.toml"),
                        "--target-dir",
                        str(target),
                    ]
                )
                args.extend(["--tests"] if command == "test" else ["--bin", "nerva-vm"])
            elif intrinsic_line:
                args.extend(
                    [
                        "--features",
                        "intrinsic-research",
                        "--target-dir",
                        str(target / "intrinsic-line"),
                    ]
                )
                if command == "test":
                    args.extend(
                        ["--manifest-path", str(RESEARCH.parent / "Modell" / "Cargo.toml"), "--lib"]
                    )
                else:
                    args.extend(["--example", "intrinsic_line"])
            elif line_information or motor_growth:
                program = "motor_growth" if motor_growth else "line_information"
                args.extend(
                    ["--example", program, "--target-dir", str(target / program.replace("_", "-"))]
                )
            elif region_joint:
                args.extend(["--example", "region_joint"])
            elif observer or motor_mass:
                # The default observer may be needed to resume a historical campaign.
                for program in ("motor_mass",) if motor_mass else ("observe", "intervene"):
                    args.extend(["--example", program])
                args.extend(["--target-dir", str(target / "desktop-observer")])
            else:
                args.extend(
                    ["--example", "visual_placement" if placement else "sensory_organization"]
                )
            if offline:
                args.append("--offline")
            env = (
                os.environ | {"NERVA_OBSERVER_FRAMEWORK": revision}
                if observer or line_information or motor_growth or intrinsic_line
                else None
            )
            subprocess.run(args, cwd=RESEARCH, check=True, env=env)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline", action="store_true", help="Nur bereits verfügbare Abhängigkeiten verwenden"
    )
    parser.add_argument(
        "--test", action="store_true", help="Anschließend die nativen Tests ausführen"
    )
    programs = parser.add_mutually_exclusive_group()
    programs.add_argument(
        "--vm",
        action="store_true",
        help="Das reguläre nerva-vm in research/target/release bauen",
    )
    programs.add_argument(
        "--visual-placement",
        action="store_true",
        help="Gewichtsvergleich im regulären visuellen Modell bauen",
    )
    programs.add_argument(
        "--observer",
        action="store_true",
        help="Desktop-Beobachter und Gegenproben separat in research/target/desktop-observer bauen",
    )
    programs.add_argument(
        "--motor-mass",
        action="store_true",
        help="Motorische Gegenproben für eingefrorene Modellkopien separat bauen",
    )
    programs.add_argument(
        "--motor-growth",
        action="store_true",
        help="Zusätzliche Motorzuflüsse auf isolierten Modellkopien prüfen",
    )
    programs.add_argument(
        "--region-joint", action="store_true", help="Vier Mechanismen im regulären Sehmodell prüfen"
    )
    programs.add_argument(
        "--line-information",
        action="store_true",
        help="Bildpaare auf Kopien der Debian-Linie untersuchen",
    )
    programs.add_argument(
        "--intrinsic-line",
        action="store_true",
        help="Isolierte Plastizitätsversuche auf archivierten Eingaben bauen",
    )
    args = parser.parse_args()
    try:
        build(
            offline=args.offline,
            test=args.test,
            placement=args.visual_placement,
            vm=args.vm,
            observer=args.observer,
            motor_mass=args.motor_mass,
            motor_growth=args.motor_growth,
            region_joint=args.region_joint,
            line_information=args.line_information,
            intrinsic_line=args.intrinsic_line,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
