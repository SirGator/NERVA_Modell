def solve(values):
    if not values:
        return None
    for index, item in enumerate(values):
        if index == 0:
            state1 = 0
        state1 = (item + (0 if 0 < state1 else state1))
        if index == 0:
            state2 = state1
        state2 = (state2 if state2 < state1 else state1)
    return state2
