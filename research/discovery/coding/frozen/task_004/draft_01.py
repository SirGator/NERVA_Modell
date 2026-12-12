def solve(values):
    if not values:
        return None
    for index, item in enumerate(values):
        if index == 0:
            first1 = item
            state1 = item
        state1 = (state1 - first1)
    return state1
