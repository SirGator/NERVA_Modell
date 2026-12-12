def solve(values):
    v2 = set(values['left'])
    v5 = set(map(tuple, values['edges']))
    v4 = v5.copy()
    while True:
        index = {}
        for q in v4:
            index.setdefault(q[0], []).append(q)
        v6 = {(p[0], q[1]) for p in v4 for q in index.get(p[1], ())}
        if v6 <= v4:
            break
        v4.update(v6)
    v3 = {y for x, y in v4 if x in v2}
    v1 = v2 | v3
    return sorted(v1)
