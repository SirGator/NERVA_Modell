def solve(values):
    v3 = set(values['left'])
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
    v4 = {y for x, y in v5 if x in v3}
    v2 = v3 | v4
    v9 = set(values['right'])
    v11 = {(y, x) for x, y in v5}
    v10 = {y for x, y in v11 if x in v9}
    v8 = v9 | v10
    v1 = v2 & v8
    return sorted(v1)
