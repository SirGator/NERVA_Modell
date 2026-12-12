def solve(values):
    if not values:
        return None
    for index, item in enumerate(values):
        if index == 0:
            state1 = item
        state1 = (item if state1 < item else state1)
        if index == 0:
            state2 = 0
        state2 = (item + (state2 if 0 < state2 else 0))
    return (state2 if state1 < state2 else state1)
