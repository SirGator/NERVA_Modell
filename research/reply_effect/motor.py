"""Reconstruct the PACED A/D decoder independently from motor neuron events."""
from observatory import sensory_test


def channels(head):
    base = sum(head["groups"][:9])
    ids = [cell[0] for cell in head["cells"] if cell[1] == 9]
    if head["keys"] != ["a", "d"] or ids != [base, base+1]:
        raise ValueError("unexpected A/D motor layout")
    return ids


def initial_pending(parent, prior):
    # A pulse emitted in the last microsecond arrives in the next window.
    ids = channels(sensory_test.read(parent/"header.json.gz"))
    last = prior["observations"]-1
    detail = sensory_test.read(parent/"windows"/f"{last}.json.gz")
    end = prior["native"]["offset"] * sensory_test.WIDTH
    return tuple(cell for t, cell in detail["events"] if cell in ids and t == end)


def decode(ids, step, pending):
    """Arrival times are offsets from step.start, in simulated microseconds."""
    start, end = step["start"], step["end"]
    arrivals = {cell: [] for cell in ids}
    for cell in pending:
        arrivals[cell].append(0)
    delayed = []
    emitted = 0
    for t, cell in step["events"]:
        if cell in arrivals:
            emitted += 1
            if not start <= t <= end:
                raise ValueError("motor spike outside the window")
            if t == end:
                delayed.append(cell)
            else:
                arrivals[cell].append(t+1-start)
    counts = [len(v) for v in arrivals.values()]
    if emitted != step["regions"][9][0] or counts != step["motor"]:
        raise ValueError("missing motor events or wrong pulse counts")
    first = [min(v, default=None) for v in arrivals.values()]
    if counts[0] != counts[1]:
        keys = ["a" if counts[0] > counts[1] else "d"]
    elif first[0] == first[1]:
        keys = []
    else:
        keys = ["a" if first[0] < first[1] else "d"]
    if keys != step["keys"]:
        raise ValueError("reconstructed choice differs from observer")
    return dict(counts=counts, first_us=first, keys=keys), tuple(delayed)
