"""Generate Python from typed terms. Input values never enter source text."""
from ..coding.compiler import run_drafts


def source(program):
    lines = ["def solve(values):"]
    cache = {}
    count = 0

    def emit(term, indent="    ", state=None):
        nonlocal count
        key = term, state
        if key in cache:
            return cache[key]
        op, *args = term
        if op == "state":
            if state is None:
                raise ValueError("unbound state")
            return state
        count += 1
        name = f"v{count}"
        cache[key] = name

        def write(line):
            lines.append(indent + line)

        if op in ("nodes", "left", "right"):
            expr = f"set(values['{op}'])"
        elif op == "edges":
            expr = "set(map(tuple, values['edges']))"
        elif op in ("empty", "none"):
            expr = "set()"
        elif op == "id":
            expr = "{(x, x) for x in values['nodes']}"
        elif op == "grow":
            initial = emit(args[0], indent)
            write(f"{name} = {initial}.copy()")
            write("while True:")
            step = emit(args[1], indent + "    ", name)
            write(f"    if {step} <= {name}:")
            write("        break")
            write(f"    {name}.update({step})")
            return name
        elif op == "flip":
            a = emit(args[0], indent, state)
            expr = f"{{(y, x) for x, y in {a}}}"
        else:
            a = emit(args[-2], indent, state)
            b = emit(args[-1], indent, state)
            if op in ("|", "&", "-"):
                expr = f"{a} {op} {b}"
            elif op == "image":
                expr = f"{{y for x, y in {a} if x in {b}}}"
            elif op == "rule":
                first, second, head = args[0]
                shared, = set(first) & set(second)
                i, j = first.index(shared), second.index(shared)
                # Index the right premise by the shared variable. Repeated
                # occurrences in the head refer to the same binding.
                def get(variable):
                    if variable in first:
                        return f"p[{first.index(variable)}]"
                    return f"q[{second.index(variable)}]"

                write("index = {}")
                write(f"for q in {b}:")
                write(f"    index.setdefault(q[{j}], []).append(q)")
                pair = f"({get(head[0])}, {get(head[1])})"
                expr = f"{{{pair} for p in {a} for q in index.get(p[{i}], ())}}"
            else:
                raise ValueError(op)
        write(f"{name} = {expr}")
        return name

    output = emit(program)
    lines.append(f"    return sorted({output})")
    return "\n".join(lines) + "\n"


def execute(path, programs, inputs):
    return run_drafts(path, source(programs[0]), [source(p) for p in programs[1:]], inputs)
