def solve(values):
    v2 = set(values['right'])
    v6 = set(map(tuple, values['edges']))
    v5 = v6.copy()
    while True:
        index = {}
        for q in v5:
            index.setdefault(q[0], []).append(q)
        v7 = {(p[0], q[1]) for p in v5 for q in index.get(p[1], ())}
        if v7 <= v5:
            break
        v5.update(v7)
    v4 = {(y, x) for x, y in v5}
    v3 = {y for x, y in v4 if x in v2}
    v1 = v2 | v3
    return sorted(v1)
