def solve(values):
    v2 = set(map(tuple, values['edges']))
    v1 = v2.copy()
    while True:
        index = {}
        for q in v1:
            index.setdefault(q[0], []).append(q)
        v3 = {(p[0], q[1]) for p in v1 for q in index.get(p[1], ())}
        if v3 <= v1:
            break
        v1.update(v3)
    return sorted(v1)
