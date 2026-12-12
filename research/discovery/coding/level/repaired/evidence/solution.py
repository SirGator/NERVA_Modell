def solve(values):
    if not values:
        return None
    for index, item in enumerate(values):
        if index == 0:
            state1 = item
        state1 = (item if state1 < item else state1)
        state2 = item
        if index == 0:
            state3 = (state1 - state2)
        state3 = ((state1 - state2) if state3 < (state1 - state2) else state3)
    return state3
