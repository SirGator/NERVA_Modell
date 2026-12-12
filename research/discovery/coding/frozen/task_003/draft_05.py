def solve(values):
    if not values:
        return None
    for index, item in enumerate(values):
        if index == 0:
            state1 = item
        state1 = (state1 if state1 < item else item)
        if index == 0:
            state2 = 0
        state2 = (item + (0 if 0 < state2 else state2))
    return (state1 if state1 < state2 else state2)
