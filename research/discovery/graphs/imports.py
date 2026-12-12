"""Extract only local Lean module edges from a specified NERVA_Math commit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

REVISION = "56eea907dc2dc7297d249e23bef85c50d0393f23"
ROOTS = ("src", "research/lean", "knowledge/lean", "reference/lean")


def collect(repo, commit):
    def run(*cmd):
        return subprocess.check_output(cmd, cwd=repo)

    revision = run("git", "rev-parse", "--verify", "--end-of-options", commit + "^{commit}").decode().strip()
    archive = run("git", "archive", revision, "--", *ROOTS)
    with tempfile.TemporaryDirectory() as output:
        root = Path(output)
        with tarfile.open(fileobj=BytesIO(archive)) as files:
            for file in files:
                if file.isfile() and file.name.endswith(".lean"):
                    files.extract(file, root, filter="data")
        sources = {}
        for folder in ROOTS:
            base = root / folder
            for path in base.rglob("*.lean"):
                sources[path] = ".".join(path.relative_to(base).with_suffix("").parts)
        nodes = sorted(sources.values())
        if len(set(nodes)) != len(nodes) or not nodes:
            raise ValueError("ambiguous or empty source tree")
        index = {x: i for i, x in enumerate(nodes)}
        env = os.environ.copy()
        local = [str(root / r) for r in ROOTS]
        env["LEAN_SRC_PATH"] = os.pathsep.join(local + [
            run("lake", "env", "printenv", "LEAN_SRC_PATH").decode().strip()])

        def imports(file):
            lines = subprocess.check_output(["lean", "--src-deps", file], cwd=repo, text=True, env=env)
            for name in set(lines.splitlines()):
                dep = Path(name).resolve()
                if dep in sources:
                    yield index[sources[file]], index[sources[dep]]
                elif dep.is_relative_to(root):
                    raise ValueError(f"unresolved local import {dep}")

        with ThreadPoolExecutor(max_workers=4) as pool:
            groups = pool.map(lambda path: list(imports(path)), sources)
            pairs = sorted(set(edge for group in groups for edge in group))
        if not pairs:
            raise ValueError("no local dependencies resolved")
        return dict(commit=revision, nodes=nodes, edges=list(map(list, pairs)))


def plan(snapshot, targets, changed):
    nodes = snapshot["nodes"]
    if not set(targets + changed) <= set(nodes):
        raise ValueError("unknown module")
    return dict(nodes=nodes, edges=[[nodes[i], nodes[j]] for i, j in snapshot["edges"]],
                left=targets, right=changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--commit", default=REVISION)
    args = parser.parse_args()
    print(json.dumps(collect(args.repo.resolve(), args.commit), separators=(",", ":")))
