"""A portable pair of NERVA readouts and the question codebook."""

from pathlib import Path
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load
from .groups import Gates
from .network import load_net, reply


class Reader:
    def __init__(self, binary, loc, groups, model, policy):
        self.binary = Path(binary)
        self.locate = load_net(loc, "locate")
        self.answer = load_net(model, "answer")
        self.mode = self.answer["mode"]
        data = read(groups / "gates.json.gz")
        selection = load(policy / "policy.json")
        check(
            selection["choice"] == self.mode
            and selection["nets"][self.mode] == signature(self.answer)
            and selection["groups"] == signature(data),
            "wrong reader or gates",
        )
        self.gates = Gates(data)

    def anchor(self, x):
        return [r["span"][0] for r in reply(self.binary, self.locate, x)]

    def route(self, x):
        doc, known = self.gates.route(x)
        if self.mode in ("blind", "wide"):
            return [0] * len(x), known
        return doc["grounded" if self.mode == "compact" else self.mode], known

    def query(self, x, p=None, codes=None, details=False):
        if p is None:
            p = self.anchor(x)
        if codes is None:
            codes, _ = self.route(x)
        return reply(self.binary, self.answer, x, p, codes, details)

    def read(self, x):
        codes, known = self.route(x)
        p = self.anchor(x)
        replies = self.query(x, p, codes)
        return [
            dict(**r, anchor=v, gate=k, familiar=f, answer=q["tokens"][r["span"][0] : r["span"][1]])
            for r, v, k, f, q in zip(replies, p, codes, known, x, strict=True)
        ]


def selected(binary, loc, groups, policy, models):
    from .course import MODES

    key = load(policy / "policy.json")["choice"]
    folder = models[MODES.index(key)]
    return Reader(binary, loc, groups, folder, policy), folder
