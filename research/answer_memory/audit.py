"""Audit stored choices against addresses, sources, prompts and native currents."""

from binding_reader import data, infer
from passage_memory import corpus as source
from . import corpus, decode, encode, experiment, sources

check = data.check


def replay(raw, base, folder, reader):
    tok = data.Tokenizer(reader)
    counts = {}
    for name, rows in sources.original(raw, base).items():
        tasks = sources.tasks_for(rows)
        queries = [
            data.Case(f"{key}/{i}/{j}", "", source.Input(text, q))
            for key, qs, texts in tasks
            for i, q in enumerate(qs)
            for j, text in enumerate(texts)
        ]
        windows = [tok.windows(r.prompt) for r in queries]
        with (folder / name / "currents.bin").open("rb") as f:
            frames = (
                (i, k, infer.next_frame(f, True, windows[i][k].size))
                for i, k in infer.order(windows)
            )
            got = infer.run(queries, windows, True, reader / "binding_read", frames)
            check(
                not f.read(1) and got == data.read(folder / name / "answers.json"), "reader replay"
            )
        check(
            sources.choices(tasks, got) == data.read(folder / name / "selected.json"),
            "alternative choice",
        )
        counts[name] = len(queries)
    return counts


def one(row, w, lex, guard):
    ids, raw = w["ids"], w["raw"]
    count = len(row.prompt.evidence)
    n = len(corpus.layout(row.prompt, lex)[0])
    check(len(ids) <= corpus.STEPS and (ids[-1] == 0 or len(ids) == corpus.STEPS), "early stop")
    missing = set(range(1, 1 + count))
    for pick, best in zip(ids, raw, strict=True):

        def available(i):
            return 0 <= i < n and not (count == 1 and i == 2)

        def permitted(i):
            return not guard or (i == 0 and not missing) or i in missing or i > 2

        check(available(best) and available(pick) and permitted(pick), "address")
        check(best == pick or not permitted(best), "unmotivated constraint")
        missing.discard(pick)
    check(decode.present(row, lex, ids, raw, guard) == w, "wrong rendering")
    for p in w["pieces"]:
        if p["kind"] in (1, 2):
            check(
                w["sentence"][p["start"] : p["end"]] == row.prompt.evidence[p["kind"] - 1],
                "changed quote",
            )


def outputs(groups, trained, binary, blind):
    verified = {}
    trace = data.digest(binary)
    for name, rows in groups.items():
        check(all(not x.target and not x.contexts and not x.plan for x in rows), "test fields")
        f = encode.fingerprint(rows)
        verified[name] = {}
        for label, mode, seed, condition, guard in experiment.protocols(name):
            dest = trained / f"{mode}-{seed}"
            fit = data.read(dest / "fit.json")
            check(
                fit["seed"] == seed
                and fit["mode"] == mode
                and fit["weights"] == data.digest(dest / "writer.safetensors"),
                "fit",
            )
            record = data.read(blind / name / (label + ".json"))
            items = record.pop("items")
            check(
                record
                == dict(inputs=f, trace=trace, weights=fit["weights"], mode=condition, guard=guard),
                "unmatched protocol",
            )
            for r, w in zip(rows, items, strict=True):
                one(r, w, fit["lex"], guard)
            verified[name][label] = items
    return verified
