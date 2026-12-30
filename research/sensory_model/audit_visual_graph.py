"""Independently reconstruct the chosen recurrent wiring for 256 cells behind either sensor."""


def draws(seed):
    mask = (1 << 64) - 1
    while True:
        seed = (seed + 0x9E3779B97F4A7C15) & mask
        x = ((seed ^ (seed >> 30)) * 0xBF58476D1CE4E5B9) & mask
        x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & mask
        yield x ^ (x >> 31)


def shuffled(seq, g):
    v = list(seq)
    for count in range(len(v), 1, -1):
        chosen = next(g) % count
        v[count - 1], v[chosen] = v[chosen], v[count - 1]
    return v


def members(seed, sizes, first_id):
    """Reconstruct the initial assignment independently of the current connectivity."""
    ids = range(first_id, first_id + sum(sizes))
    ordered = iter(shuffled(ids, draws(seed ^ 0x972D4233C5B6B11E)))
    return [[next(ordered) for _ in range(count)] for count in sizes]


def expected(seed, layout, first_id=768):
    if layout is None:
        return [list(range(first_id, first_id + 256))], None
    sizes, bridges, tissue = layout
    if sum(sizes) != 256:
        raise ValueError("the archived visual comparison uses 256 processing cells")
    parts = members(seed, sizes, first_id)
    graph = {}
    for i, here in enumerate(parts):
        following = parts[(i + 1) % len(parts)]
        length = len(here)
        block = length if tissue == "Mixed" else length // 4
        rng = draws(seed ^ 0xC92253ED80454FCB ^ i)
        links = shuffled(range(len(following)), rng)
        internal = shuffled(range(1, block), rng)
        other = shuffled(range(block), rng)
        for pos, src in enumerate(here):
            section, r = divmod(pos, block)
            to_next = ((section + 1) * block) % length
            if tissue == {"Layers": 4}:
                dest = [here[to_next + (r + v) % block] for v in other[: 4 - bridges]]
            else:
                size = 4 - bridges - int(tissue == {"Clusters": 4})
                dest = [here[section * block + (r + v) % block] for v in internal[:size]]
                if size < 4 - bridges:
                    dest.append(here[to_next + (r + other[0]) % block])
            graph[src] = dest + [following[(pos + v) % len(following)] for v in links[:bridges]]
    return parts, graph
