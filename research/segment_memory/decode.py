"""Exact maximization of a shared segmentation under left and right role readers."""

import numpy as np
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load
from role_feedback.circuit import model
from role_feedback.fit import summary
from role_feedback.path_study import branch, BASE
from role_memory.corpus import decode
from role_memory.integration import combine
from role_memory.signals import currents, extract
from .fit import flipped, mirror


class Joint:
    """Closed states are outside, single, last. Open states are first and middle.
    Numbering preserves the forward BIO tag within each of the two groups.
    """

    def __init__(self, left, right, share):
        m = left.shape[1]
        check(
            m >= 3 and m % 2 and left.shape == right.shape == (m + 1, m) and 0 <= share <= 1,
            "bad readers",
        )
        self.m = m
        self.share = share
        odd = np.arange(1, m, 2)
        even = odd + 1
        self.f = np.r_[np.arange(m), np.arange(1, m)]
        self.r = np.r_[0, np.repeat(odd, 2), np.repeat(even, 2)]
        # First or only word of a span, or an outside word.
        self.start = s = np.r_[0, odd, m + odd - 1]
        # Subsequent words, with the two possible predecessors of the same role.
        self.follow = t = np.column_stack((even, m + even - 1))
        self.parents = p = np.arange(m, 2 * m - 1).reshape(-1, 2)
        a, b = (1 - share) * left, share * right
        self.begin = a[m, self.f[s]]
        self.end = b[m, self.r[:m]]
        self.cross = a[:m, self.f[s]] + b[self.r[s, None], self.r[None, :m]].T
        self.carry = (
            a[self.f[p[:, :, None]], self.f[t[:, None, :]]]
            + b[self.r[t[:, None, :]], self.r[p[:, :, None]]]
        )
        self.columns = np.arange(m)

    def path(self, forward, backward):
        m = self.m
        check(
            len(forward) > 0 and forward.shape == backward.shape and forward.shape[1] == m,
            "emissions",
        )
        words = (1 - self.share) * forward[:, self.f] + self.share * backward[::-1, self.r]
        score = np.full(2 * m - 1, -np.inf)
        score[self.start] = self.begin + words[0, self.start]
        history = []
        for word in words[1:]:
            prev = np.empty(2 * m - 1, dtype=np.int64)
            candidates = score[:m, None] + self.cross
            i = candidates.argmax(axis=0)
            prev[self.start] = i
            more = score[m:].reshape(-1, 2, 1) + self.carry
            j = more[:, 1, :] > more[:, 0, :]
            prev[self.follow] = self.parents[:, :1] + j
            score[self.start] = candidates[i, self.columns]
            score[self.follow] = np.maximum(more[:, 0, :], more[:, 1, :])
            score += word
            history.append(prev)
        final = score[:m] + self.end
        k = int(final.argmax())
        value = float(final[k])
        result = [k]
        for table in reversed(history):
            k = int(table[k])
            result.append(k)
        path = result[::-1]
        return self.f[path].tolist(), self.r[path][::-1].tolist(), value


def combine_readers(lines, ids, roles, original, extra, direction, share):
    a, e = original
    b, g = extra
    if direction == "forward":
        return extract(lines, ids, roles, (1 - share) * a + share * b, (1 - share) * e + share * g)
    check(direction == "reverse", "direction")
    if share == 1:
        opposite = extract([flipped(q) for q in lines], ids, roles, b, g)
        return [
            [i, [list(s) for s in mirror(len(q.terms), marks)]]
            for q, (i, marks) in zip(lines, opposite, strict=True)
        ]
    dp = Joint(e, g, share)
    result = []
    pos = 0
    for q, i in zip(lines, ids, strict=True):
        end = pos + len(q.terms)
        x, y, _ = dp.path(a[pos:end], b[pos:end])
        spans = decode(x, roles)
        check(spans == mirror(end - pos, decode(y, roles)), "conflicting segmentations")
        result.append([i, [list(s) for s in spans]])
        pos = end
    check(pos == len(a) == len(b), "wrong word count")
    return result


def metadata(base, trained):
    files = load(trained / "models.json")
    info = load(base / "models/readers.json")
    config = load(base / "tuning/choice.json")
    check(
        files["info"] == signature(info) and files["choice"] == signature(config), "changed reader"
    )
    return files, info, config


def signals(binary, base, trained, lines, ids, direction):
    files, info, config = metadata(base, trained)
    setting = BASE if config["chosen"] == "original" else config["settings"]["new"]
    rows = [flipped(q) for q in lines] if direction == "reverse" else lines

    def net(mode):
        if direction == "original":
            if mode == "sequence" and config["chosen"] == "new_fresh":
                return branch(base / "trajectory", info)
            return model(base / "models", info, mode)
        tag = direction + "_" + mode
        reader = read(trained / (tag + ".json.gz"))
        check(
            summary(reader) == files["files"][tag]
            and reader["names"] == info["roles"]
            and reader["intents"] == info["intents"]
            and reader["mode"] == mode,
            "different reader",
        )
        return reader

    direct, _ = currents(binary, net("joint"), rows, ids)
    seq, m = currents(binary, net("sequence"), rows, ids)
    return combine(direct, seq, m, setting["mix"], setting["offset"])
