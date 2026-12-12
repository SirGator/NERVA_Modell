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
        if index == 0:
            state3 = 0
        state3 = (item + (0 if 0 < state3 else state3))
        if index == 0:
            state4 = state3
        state4 = (state4 if state4 < state3 else state3)
    return (state2 - state4)
