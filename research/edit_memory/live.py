"""Verify the stored-and-reopened application against sealed decisions and source spans."""

import argparse
from collections import defaultdict
from pathlib import Path
import tempfile

import numpy as np
from context_memory import pairs
from passage_memory import corpus as c, measure
from document_memory import corpus as files
from . import ask, encoding as enc, memory


def remembered(client, q, prior, mode):
    result = client.ask(q, mode)
    row = result.get("memory")
    actual = (row["key"], result["answer"]) if row else None
    c.check(actual == prior, "reopened memory differs from the frozen decision")
    return int(row is not None)


def run(base, slow, reader, study, out):
    model = study / "model"
    trace = model / "edit_trace"
    encoder = enc.Encoder(base / "representation")
    d = study / "data"
    cases = files.read(d / "test-inputs.json")
    keys = files.read(d / "keys.json")
    expected = files.read(study / "german/replies.json")
    taught = [(keys[k], s) for k, s in cases["lessons"]]

    def session(db):
        return memory.Reader(
            db, encoder, model / "edit_read", model / "gate.json", model / "care.json", model
        )

    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "local.sqlite"
        with memory.Memory(path, trace, create=True) as db:
            for q, value in taught:
                db.store(q, value, encoder, True)
        total = dict(vorsichtig=0, weit=0)
        with memory.Memory(path, trace) as db:
            client = session(db)
            for i, (idx, row) in enumerate(
                zip(cases["queries"], expected["transfer"], strict=True)
            ):
                for mode, name in (("vorsichtig", "guarded"), ("weit", "wide")):
                    prior = row[name]
                    total[mode] += remembered(
                        client, keys[idx], None if prior is None else taught[prior], mode
                    )
                if i % 500 == 499:
                    print("recall", i + 1, flush=True)
            n = db.db.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
            c.check(n == len(taught), "reading altered the number of records")
        print("recall", n, len(cases["queries"]), total, flush=True)
        streams = np.load(study / "regime/streams.npy", allow_pickle=False)
        correct = np.load(study / "regime/predictions.npy", allow_pickle=False)[0]
        names = files.read(study / "regime/values.json")
        steps = 0
        for cond, series in enumerate(streams):
            index = (67 * cond + 17) % len(taught)
            q = taught[index][0]
            with memory.Memory(path, trace) as db:
                db.store(q, names[index][0], encoder, True)
            for lo, hi in ((0, 64), (64, 128)):
                with memory.Memory(path, trace) as db:
                    for tick in range(lo, hi):
                        symbol = series[index, tick + 1]
                        result = db.store(q, names[index][symbol], encoder, False)
                        c.check(
                            result["answer"] == names[index][correct[cond, index, tick]],
                            "observation mismatch",
                        )
                        steps += 1
        print("observations with restarts", steps, flush=True)

        data = files.read(study / "german/input/lessons.json")
        stored = [
            (data["questions"][i], text)
            for i, text in zip(data["indices"], data["responses"], strict=True)
        ]
        addresses = set(data["indices"])
        separate = Path(work) / "other.sqlite"
        with memory.Memory(separate, trace, create=True) as db:
            for q, value in stored:
                db.store(q, value, encoder, True)
        readings = files.read(slow / "decisions.json")
        key = files.read(slow / "audit.json")["modes"]["selected"]
        groups = defaultdict(list)
        for i, sample in enumerate(c.read(base, "test")):
            c.check(
                readings[i]["key"] == pairs.address(sample.prompt), "changed question or source"
            )
            groups[sample.prompt.context].append((i, sample.prompt.question))
        direct = found = hints = 0
        verified = []
        with memory.Memory(separate, trace) as db:
            client = session(db)
            for group, (text, indices) in enumerate(groups.items(), 1):
                file = Path(work) / "Absatz.txt"
                file.write_bytes(text.encode("utf-8"))
                source = ask.Documents([file], True, True, reader, base / "representation")
                try:
                    for i, q in indices:
                        item = client.ask(q, source=source)
                        idx = expected["german"][i]["guarded"]
                        prior = stored[idx] if idx is not None else None
                        m = item["memory"]
                        c.check(
                            ((m["key"], m["answer"]) if m else None) == prior, "wrong suggestion"
                        )
                        if i in addresses:
                            c.check(
                                item["source"] == "exact" and item["answer"] == prior[1],
                                "missing fact",
                            )
                            direct += 1
                        else:
                            initial = readings[i]["outputs"][key]
                            evidence = item["document"]["evidence"]
                            c.check(
                                item["source"] == "document"
                                and item["document"]["candidate"] == initial["answer"]
                                and item["answer"]
                                == (initial["answer"] if evidence >= 0 else None),
                                f"different source output for case {i}",
                            )
                            verified.append((i, item["answer"] is not None, m is not None))
                            (pos,) = item["document"]["locations"]
                            c.check(
                                (pos["start"], pos["end"]) == (initial["start"], initial["end"]),
                                "wrong span",
                            )
                            found += 1
                            hints += int(m is not None)
                finally:
                    source.close()
                if group % 50 == 0:
                    print("documents", group, found, hints, flush=True)
        labels = c.read(base, "test", True)
        coverage = dict(returned=0, hints_withheld=0, exact_before=0, exact_returned=0)
        for i, shown, hint in verified:
            hit = measure.credit(readings[i]["outputs"][key]["answer"], labels[i].targets)["exact"]
            coverage["returned"] += int(shown)
            coverage["hints_withheld"] += int(hint and not shown)
            coverage["exact_before"] += hit
            coverage["exact_returned"] += int(hit and shown)
        files.write(
            out,
            dict(
                entries=n,
                reads=len(cases["queries"]),
                accepted=total,
                steps=steps,
                retained=direct,
                sources=found,
                hints=hints,
                documents=len(groups),
                evidence=coverage,
            ),
        )
        print("completed", direct, found, hints, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "slow", "reader", "study", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
