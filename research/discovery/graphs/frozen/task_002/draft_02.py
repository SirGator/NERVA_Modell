def solve(values):
    v2 = set(values['right'])
    v5 = set(map(tuple, values['edges']))
    v4 = {(y, x) for x, y in v5}
    v3 = {y for x, y in v4 if x in v2}
    v1 = v2 | v3
    return sorted(v1)
