"""Private CPU-only reference on untouched prompts."""

import argparse
from pathlib import Path
import time
from binding_reader import data
from fast_memory import local_reference as local
from passage_memory import corpus as source, reference
from visual_reader.compare import DIGEST, OPTIONS
from . import corpus, lessons

INSTRUCTION = (
    "Formuliere aus den folgenden Fragen und den jeweils gegebenen Antworten genau einen "
    "vollständigen deutschen Aussagesatz. Übernimm jeden Antwortwert unverändert. Verknüpfe die "
    "Angaben zum selben Ereignis, wenn es mehrere Fragen sind. Ergänze keine weiteren Informationen. "
    "Gib ausschließlich diesen Satz aus."
)


def select(rows, n):
    return sorted(rows, key=lambda x: source.digest("11717:" + x.key))[:n]


def prompt(row):
    return (
        INSTRUCTION
        + "\n\n"
        + "\n\n".join(
            f"Frage\n{q}\nAntwortwert\n{a}"
            for q, a in zip(row.prompt.questions, row.prompt.evidence, strict=True)
        )
        + "\n\nAussagesatz\n"
    )


def verify(item, row):
    reply = item["reply"]
    data.check(
        item["key"] == row.key
        and item["prompt"] == source.digest(prompt(row))
        and item["model"] == DIGEST
        and reply["done"]
        and reply["model"] == local.MODEL
        and 0 < reply["prompt_eval_count"] < OPTIONS["num_ctx"] - OPTIONS["num_predict"],
        "bad response",
    )
    return reply["response"] if reply.get("done_reason") == "stop" else ""


def series(raw, base):
    return dict(
        real=corpus.german(raw, base, "test"),
        known=select(lessons.samples("test"), 48),
        novel=select(lessons.samples("test", novel=True), 48),
    )


def run(raw, base, models, out):
    inputs = series(raw, base)
    data.check(DIGEST in reference.manifest(models), "different reference")
    start = time.monotonic()
    with local.local(models, out) as (port, meta):
        data.check(meta["digest"] == DIGEST, "wrong model")
        settings = dict(digest=DIGEST, options=OPTIONS, server=local.request(port, "/api/version"))
        path = out / "settings.json"
        if not path.exists():
            data.write(path, settings)
        data.check(data.read(path) == settings, "different parameters")
        for group, rows in inputs.items():
            dest = out / group
            dest.mkdir(exist_ok=True)
            for i, r in enumerate(rows):
                target = dest / f"{i:04d}.json"
                if not target.exists():
                    text = prompt(r)
                    reply = local.request(
                        port,
                        "/api/generate",
                        dict(
                            model=local.MODEL,
                            prompt=text,
                            stream=False,
                            options=OPTIONS,
                            keep_alive="2m",
                        ),
                    )
                    record = dict(
                        key=r.key,
                        prompt=source.digest(text),
                        model=DIGEST,
                        reply={k: v for k, v in reply.items() if k != "context"},
                    )
                    verify(record, r)
                    data.write(target, record)
                saved = data.read(target)
                verify(saved, r)
                print(
                    group,
                    i + 1,
                    len(rows),
                    saved["reply"].get("done_reason"),
                    round(time.monotonic() - start, 1),
                    flush=True,
                )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "base", "models", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
