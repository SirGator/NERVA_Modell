"""Reconstruct the archived H275 observer in a new build directory."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from unittest.mock import patch


NERVA_REVISION = "b4f8fff1225ca80003b0cdf8163cae77b7f1d20e"
MODEL_REVISION = "991253d585fab1bc401b8cca7d1c3f854ee4484f"
PROJECT = Path(__file__).resolve().parents[3]
ARCHIVE = PROJECT / "stuff/Messungen/Beobachtung/20261212/Intrinsic"


def extract_revision(repository, revision, destination, *paths):
    destination.mkdir()
    contents = subprocess.check_output(
        ["git", "-C", str(repository), "archive", revision, *paths]
    )
    with tarfile.open(fileobj=BytesIO(contents)) as archive:
        archive.extractall(destination, filter="data")


def generate(output, archive):
    # The historical generators resolve their Rust sources relative to this tree.
    sys.path.insert(0, str(output / "NERVA_Modell/research"))
    from intrinsic import bridge_build, contact_library, field_library, tolerance_build
    from observatory import journal

    def verify_retinal_artifact(folder, _program):
        """Check the stored H272 retina and provenance without rerunning training."""
        record = json.loads((folder / "study.json").read_text())
        _, metadata = bridge_build.source(folder)
        artifacts = {
            name: journal.fingerprint(folder / name)
            for name in (*bridge_build.PROGRAMS, "course.nvm", "retina.json")
        }
        if record != dict(metadata, artifacts=artifacts, training=record["training"]):
            raise ValueError("H272 source or archived retina differs")
        return record

    git_hashes = contact_library.git_hashes

    def repository_git_hashes(revision):
        # The extracted Rust tree has no Git metadata. Read the local Git objects.
        with patch.object(field_library, "LIBRARY", PROJECT / "NERVA"):
            return git_hashes(revision)

    h275 = archive / "H275"
    record = tolerance_build.verify(h275)
    limits = json.loads((h275 / "limits.json").read_text())["limits"]
    with (
        patch.object(bridge_build, "verify", verify_retinal_artifact),
        patch.object(contact_library, "git_hashes", repository_git_hashes),
    ):
        files, metadata = tolerance_build.source(h275, None, limits)

    if record != dict(metadata, artifacts=record["artifacts"]):
        raise ValueError("generated H275 sources differ from the archive")

    build = output / "observer"
    for name, source in files.items():
        path = build / "examples" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
        if journal.fingerprint(path) != record["native"][name]:
            raise ValueError(f"generated file differs from the H275 archive: {name}")

    research = output / "NERVA_Modell/research"
    manifest = (research / "Cargo.toml").read_text()
    for relative in ("../../NERVA", "../Modell", "../nerva-qemu"):
        dependency = json.dumps(relative)
        if manifest.count(dependency) != 1:
            raise ValueError(f"expected exactly one dependency path for {relative}")
        manifest = manifest.replace(dependency, json.dumps(str((research / relative).resolve())))
    (build / "Cargo.toml").write_text(manifest)
    shutil.copyfile(research / "Cargo.lock", build / "Cargo.lock")
    print(f"Verified {len(files)} archived H275 source files in {build}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the sources and Cargo project")
    parser.add_argument("--archive", type=Path, default=ARCHIVE, help="archive containing H275 and its predecessors")
    parser.add_argument("--generate", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    output = args.output.resolve()
    archive = args.archive.resolve()

    if args.generate:
        generate(output, archive)
        return
    if not (archive / "H275/study.json").is_file():
        parser.error("H275 archive manifest not found")
    try:
        output.mkdir(mode=0o700)
    except FileExistsError:
        parser.error("output already exists")
    extract_revision(PROJECT / "NERVA", NERVA_REVISION, output / "NERVA")
    extract_revision(
        PROJECT / "NERVA_Modell", MODEL_REVISION, output / "NERVA_Modell",
        "Modell", "nerva-qemu", "research",
    )
    # Start clean so importing historical modules never reuses the caller's package.
    subprocess.run(
        [sys.executable, "-B", str(Path(__file__).resolve()), str(output), "--archive", str(archive), "--generate"],
        check=True,
    )


if __name__ == "__main__":
    main()
