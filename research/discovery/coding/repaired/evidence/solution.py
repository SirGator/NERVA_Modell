def solve(values):
    if not values:
        return None
    for index, item in enumerate(values):
        state1 = item
        if index == 0:
            first2 = item
        state2 = first2
        if index == 0:
            state3 = 0
        state3 = ((state1 - state2) + (state3 if 0 < state3 else 0))
        if index == 0:
            state4 = state3
        state4 = (state3 if state4 < state3 else state4)
    return state4
