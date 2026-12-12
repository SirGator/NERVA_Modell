"""Plan incremental builds. Edges point from modules to their imports."""


def roots(plan):
    """List modules without clients."""
    return sorted(set(plan["nodes"]) - {v for _, v in plan["edges"]})


def rebuild(plan):
    """Requested build targets and prerequisites affected by the edits."""
    requested, changed = set(plan["left"]), set(plan["right"])
    required = requested | {b for a, b in plan["edges"] if a in requested}
    affected = changed | {a for a, b in plan["edges"] if b in changed}
    return sorted(required & affected)


def report(plan):
    return {"roots": roots(plan), "rebuild": rebuild(plan)}
