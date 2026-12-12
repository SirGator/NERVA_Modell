"""Lower a typed program to a standalone, single-pass Python function."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def source(program, tests):
    lines = ["def solve(values):", "    if not values:", "        return None",
             "    for index, item in enumerate(values):"]
    counter = 0

    def expression(expr, variables):
        if type(expr) is int and expr in (0, 1):
            return str(expr)
        if isinstance(expr, str):
            return variables[expr]
        op, a, b = expr
        x, y = expression(a, variables), expression(b, variables)
        if op in ("+", "-"):
            return f"({x} {op} {y})"
        _, left, right, yes, no = tests[op]
        args = {"state": x, "item": y}
        return f"({args[yes]} if {args[left]} < {args[right]} else {args[no]})"

    def emit(node, current):
        nonlocal counter
        tag, *args = node
        if tag == "pipe":
            return emit(args[1], emit(args[0], current))
        if tag == "join":
            op, a, b = args
            env = {"state": emit(a, current), "item": emit(b, current)}
            return expression((op, "state", "item"), env)
        if tag != "scan":
            raise ValueError(tag)
        seed, body = args
        counter += 1
        state = f"state{counter}"
        first = f"first{counter}"
        env = {"first": first, "item": current, "state": state}
        def reads(term, name):
            return term == name or (isinstance(term, tuple) and any(reads(t, name) for t in term[1:]))

        if reads(body, "first") or reads(body, "state"):
            lines.append("        if index == 0:")
            if reads(body, "first"):
                lines.append(f"            {first} = {current}")
            if reads(body, "state"):
                initial = current if seed == "first" else expression(seed, env)
                lines.append(f"            {state} = {initial}")
        lines.append(f"        {state} = " + expression(body, env))
        return state

    output = emit(program, "item")
    lines.append("    return " + output)
    return "\n".join(lines) + "\n"


def execute(path, program, tests, inputs, others=()):
    """Execute only this compiler's output. No user-supplied Python is imported."""
    return run_drafts(path, source(program, tests), [source(p, tests) for p in others], inputs)


def run_drafts(path, expected, alternatives, inputs):
    """Run trusted compiler output together with a checked copy of the active file."""
    contents = Path(path).read_text()
    if contents != expected:
        raise ValueError("working file differs from the generated program")
    sources = [contents, *alternatives]
    # Execute a byte-for-byte copy of the active file alongside the competing
    # drafts. There are no experiment responses or library files in this process.
    script = "import json, sys\ninputs = json.load(sys.stdin)\nanswers = []\n"
    for src in sources:
        script += src + "answers.append([solve(xs) for xs in inputs])\n"
    script += "json.dump(answers, sys.stdout)\n"
    with tempfile.TemporaryDirectory() as folder:
        runner = Path(folder) / "run.py"
        runner.write_text(script)
        proc = subprocess.run([sys.executable, "-I", "-S", "-B", runner], cwd=folder, timeout=8,
                              input=json.dumps(inputs), text=True, capture_output=True, check=True)
    return json.loads(proc.stdout)
