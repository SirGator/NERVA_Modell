def solve(values):
    if not values:
        return None
    for index, item in enumerate(values):
        if index == 0:
            state1 = item
        state1 = (item if state1 < item else state1)
    return state1
