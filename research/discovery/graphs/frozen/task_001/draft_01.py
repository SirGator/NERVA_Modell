def solve(values):
    v2 = set(values['left'])
    v4 = set(values['nodes'])
    v5 = set(values['right'])
    v3 = v4 - v5
    v1 = v2 | v3
    return sorted(v1)
