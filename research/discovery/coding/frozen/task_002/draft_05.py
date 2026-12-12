def solve(values):
    if not values:
        return None
    for index, item in enumerate(values):
        if index == 0:
            state1 = 0
        state1 = (item + (state1 if 0 < state1 else 0))
        if index == 0:
            state2 = state1
        state2 = (state1 if state2 < state1 else state2)
    return state2
