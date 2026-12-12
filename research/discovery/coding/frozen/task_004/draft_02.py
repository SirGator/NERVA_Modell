def solve(values):
    if not values:
        return None
    for index, item in enumerate(values):
        if index == 0:
            state1 = 0
        state1 = (item + (state1 if 0 < state1 else 0))
        if index == 0:
            state2 = 0
        state2 = (item + (0 if 0 < state2 else state2))
        if index == 0:
            state3 = state2
        state3 = (state3 if state3 < state2 else state2)
    return (state1 - state3)
