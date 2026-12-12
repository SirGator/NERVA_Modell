"""H108 offline structural diagnostic. No replay or reads from the test split.

python3 -B -m intrinsic.long_weights H108 OUTPUT.json [--baseline]
Baseline uses the H105 training archive and both initial wirings only.
Matrix row = copied key, column = motor key, in the reported port order.
Distances count recurrent edges. The earliest possible motor tick is hops+1
relative to the start of the window receiving the copy. A null means no path.
In 'excitatory' every sender is excitatory. In 'all' signs are unrestricted.

For each pair count all shortest paths, then retain each directed edge once.
'first' selects only edges leaving copy receivers on these paths. 'self' and
'other' summarize diagonal and off-diagonal pairs, deduplicating within each
group, not across groups. Weights are magnitudes. Up/down are net changes
from the shared start, not events, polarity, evidence of firing or learning.
Hops of the first increases/decreases are spatial, not times of plasticity.
If any magnitude reaches zero, 'positive_weight_geometry' additionally
recomputes endpoint distances with those directed edges removed. Weight
deltas always use the original paths for an unchanged comparison set.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import struct

import numpy as np

from observatory import journal
from .audit import require
from .terminal_audit import N, PORTS, read

WIDTH, P = 256, len(PORTS)
CONTACTS = "f6e973e47395fa95f61e941cc3dcb940e8d740a1ef9c7ea2cd043a35968415eb"


def incoming(n):
    """Entry 4*target+lane matches the checkpoint's weight lane."""
    i = np.arange(n, dtype=np.int64)
    return np.column_stack(((i-1) % n, (i+1) % n, (pow(11, -1, n)*(i-2)) % n,
                            (11*i+2) % n)).astype(np.int32)


def receivers(key):
    slots = np.arange(16)
    local = 2*slots+key if key < 2 else 16*key+slots
    return (np.arange(8)[:, None]*(N//8)+local).ravel()


def distances(graph, origins, targets, positive, enabled=None):
    # Each edge has a reverse, so incoming neighbours also enumerate outgoing
    # neighbours. Restrict the sender explicitly before traversing its edges.
    dist = np.full(len(graph), -1, dtype=np.int32)
    front = origins
    dist[front] = depth = 0
    while len(front) and np.any(np.all(dist[targets] < 0, axis=-1)):
        if positive:
            front = front[front % 5 != 0]
        adjacent = graph[front]
        # Reverse lanes 0<->1 and 2<->3 to test the actual forward edge.
        candidates = adjacent.ravel() if enabled is None else adjacent[enabled[adjacent, [1, 0, 3, 2]]]
        front = np.unique(candidates[dist[candidates] < 0])
        depth += 1
        dist[front] = depth
    return dist


def shortest(graph, dist, targets, positive, enabled=None):
    reached = dist[targets]
    if not np.any(reached >= 0):
        return None, 0, {}
    depth = int(reached[reached >= 0].min())
    ways = Counter(int(i) for i in targets[reached == depth])
    edges = {}
    for level in range(depth, 0, -1):
        prior = Counter()
        for dst, count in ways.items():
            for lane, src in enumerate(graph[dst]):
                if enabled is not None and not enabled[dst, lane]:
                    continue
                if dist[src] == level-1 and (not positive or src % 5 != 0):
                    prior[int(src)] += count
                    edges[4*dst+lane] = level
        require(bool(prior), "broken shortest path")
        ways = prior
    return depth, sum(ways.values()), edges


def groups(routes):
    """Per-pair edge dictionaries followed by unique unions for both groups."""
    for i, row in enumerate(routes):
        for j, edges in enumerate(row):
            yield (i, j), edges
    for same, name in ((True, "self"), (False, "other")):
        union = {}
        for i, row in enumerate(routes):
            for j, edges in enumerate(row):
                if (i == j) == same:
                    for edge, hop in edges.items():
                        union[edge] = min(union.get(edge, hop), hop)
        yield name, union


def describe(routes, sources, delta=None):
    def stats(ids):
        n = len(ids)
        inh = int(np.count_nonzero(sources[ids] % 5 == 0))
        if delta is None:
            return dict(edges=n, inhibitory=inh)
        d = delta[ids]
        return dict(up=int(np.count_nonzero(d > 0)), down=int(np.count_nonzero(d < 0)),
                    equal=n-int(np.count_nonzero(d)), signed=float(d.sum()), l1=float(np.abs(d).sum()))

    result = dict(matrix=[[None]*P for _ in PORTS])
    for key, edges in groups(routes):
        ids = np.fromiter(edges, dtype=np.int32)
        hops = np.fromiter(edges.values(), dtype=np.int32)
        entry = dict(all=stats(ids), first=stats(ids[hops == 1]))
        if delta is not None and isinstance(key, tuple):
            d = delta[ids]
            for name, mask in (("up_hop", d > 0), ("down_hop", d < 0)):
                entry[name] = int(hops[mask].min()) if np.any(mask) else None
        if isinstance(key, tuple):
            result["matrix"][key[0]][key[1]] = entry
        else:
            result[key] = entry
    return result


def routes_for(graph, tables, positive, enabled=None):
    paths = {name: dict(hops=[], paths=[], routes=[]) for name in tables}
    targets = np.stack(list(tables.values()))
    for i in range(P):
        dist = distances(graph, receivers(i), targets, positive, enabled)
        for name, motors in tables.items():
            row = [shortest(graph, dist, m, positive, enabled) for m in motors]
            for field, column in zip(("hops", "paths", "routes"), zip(*row), strict=True):
                paths[name][field].append(list(column))
    for obj in paths.values():
        for same, name in ((True, "self"), (False, "other")):
            obj[name] = dict(Counter(str(h) for i, row in enumerate(obj["hops"])
                                     for j, h in enumerate(row) if (i == j) == same))
    return paths


def load(path, digest, family, tick):
    require(journal.fingerprint(path) == digest, "changed checkpoint")
    with path.open("rb") as f:
        magic, size = struct.unpack("<8sI", f.read(12))
        require(magic == (b"NV105K01" if family == "H105" else b"NV108B01")
                and size <= 16*1024**2 and path.stat().st_size == 20+size+44*N, "checkpoint type")
        h = json.loads(f.read(size))
        require((h["n"], h["seed"], h["tick"], len(h["motor"]), len(h["copies"])) ==
                (N, 71, tick, P, P), "checkpoint identity")
    cells = np.memmap(path, dtype="<f4", mode="r", offset=12+size, shape=(N, 11))
    w = cells[:, 6:10].flatten()
    require(np.all((w >= 0) & (w <= 2)), "invalid weight")
    return w


def checkpoints(root, baseline, start):
    """Check all manifest links, reading only the 12/24-episode weight payloads."""
    prior = root.parent/"H105"
    first = prior/"train"
    audit = read(first/"audit.json")
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(first/"meta.json"),
            "unaudited H105 training")
    chain = {}
    sections = [(first, "H105", ("watch", "fixed"), 0, 2)]
    if not baseline:
        sections.extend([(root/"classic", "H105", ("watch", "fixed"), 2, 4),
                         (root/"balance", "H108", ("balanced", "hold"), 0, 4)])
    for folder, family, arms, begin, end in sections:
        meta = read(folder/"meta.json")
        protocol = "H105" if folder == first else "H108"
        require(meta.get("completed") and meta["protocol"] == protocol and meta["role"] == folder.name
                and meta["study"] == journal.fingerprint(folder.parent/"study.json")
                and (protocol == "H105" or meta["prior"] == audit["manifest_sha256"]), "unsealed section")
        for arm in arms:
            for part in range(begin, end):
                entry, = (r for r in meta["runs"] if (r["arm"], r["part"]) == (arm, part))
                local = f"{folder.name}/states/{arm}-{part}.nvm"
                prefix = "" if protocol == "H105" else "H108/"
                tick = 48+part*3072
                require(entry["tick"] == tick and entry["count"] == 96 and entry["save"] == prefix+local and
                        entry["before"] == chain.get(arm, start[family]), "broken training chain")
                chain[arm] = entry["after"]
                if part in (1, 3):
                    yield family, arm, 6*(part+1), entry["after"], load(
                        folder.parent/local, entry["after"], family, tick+3072)


def run(root, baseline=False):
    families = ("H105", "H108")
    studies = {k: read(root.parent/k/"study.json") for k in families}
    start = {k: studies[k]["artifacts"]["start.nvm"] for k in families}
    path = root.parent/"setup-H107/contacts.bin"
    require(root.name == "H108" and studies["H108"]["parent"] == start["H105"]
            and studies["H108"]["table"] == 3 and studies["H108"]["contacts"] ==
            journal.fingerprint(path) == CONTACTS, "wiring identity")
    raw = np.fromfile(path, dtype="<u4").reshape(4, P, WIDTH)
    tables = {"H105": raw[0], "H108": raw[3]}
    origin = load(root.parent/"H105/start.nvm", start["H105"], "H105", 48)
    require(np.all(origin > 0) and np.array_equal(origin, load(root/"start.nvm", start["H108"], "H108", 48)),
            "different origins or missing initial contacts")
    graph = incoming(N)
    sources = graph.ravel()
    inhibitory = sources%5 == 0
    output = dict(ports=PORTS, n=N, contacts=CONTACTS, start=start, baseline=baseline, geometry={}, states={})
    routes = {}
    for mode in ("all", "excitatory"):
        paths = routes_for(graph, tables, mode == "excitatory")
        output["geometry"][mode] = paths
        for family, item in paths.items():
            selected = routes[mode, family] = item.pop("routes")
            item["contacts"] = describe(selected, sources)
    for family, arm, episodes, sha, end in checkpoints(root, baseline, start):
        delta = end.astype(np.float64)-origin
        require(not np.any(delta[inhibitory]) and (arm not in ("fixed", "hold") or not np.any(delta)),
                "changes to fixed contacts")
        entry = dict(family=family, episodes=episodes, checkpoint=sha)
        for mode in output["geometry"]:
            entry[mode] = describe(routes[mode, family], sources, delta)
        if np.any(end == 0):
            entry["zero_weights"] = int(np.count_nonzero(end == 0))
            entry["positive_weight_geometry"] = {}
            for mode in output["geometry"]:
                active = routes_for(graph, {family: tables[family]}, mode == "excitatory",
                                    end.reshape(N, 4) > 0)[family]
                active.pop("routes")
                entry["positive_weight_geometry"][mode] = active
        output["states"][arm+str(episodes)] = entry
    return output


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--baseline", action="store_true")
    args = cli.parse_args()
    os.umask(0o077)
    require(not args.output.resolve().is_relative_to(args.archive.resolve()) and not args.output.exists(),
            "choose a new output outside H108")
    report = run(args.archive.resolve(), args.baseline)
    with args.output.open("x") as stream:
        stream.write(journal.compact(report))
