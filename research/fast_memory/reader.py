"""Ask questions about one story in the learned bAbI sentence patterns."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from .reading import SKIP, check, encode, invoke

EXAMPLE = """Nila journeyed to the cabin.
Nila grabbed the compass.
Nila moved to the quay.
Nila dropped the compass.
Nila went to the station.
Where is the compass?
Where was the compass before the quay?
Where is Nila?"""


def compile_story(lines, grammar):
    story, queries = [], []
    for line in lines:
        text = line.strip()
        if not text:
            continue
        check(re.fullmatch(r"[A-Za-z]+(?: +[A-Za-z]+)*[.?]",text) is not None, "one English sentence per line")
        question = text.endswith("?")
        if question:
            queries.append(text)
        story.append((question, tuple(text[:-1].split()),None))
    check(queries,"missing question")
    events, _, names = encode([story], grammar)
    for i, row in enumerate(events[0],1):
        check(row["kind"]!=SKIP,f"unknown or ambiguous sentence pattern on line {i}")
    return events, names, queries


def answer(binary, frozen, lines):
    check(sha256(binary.read_bytes()).hexdigest()==frozen["binary"],"different executable")
    program = frozen["learned"]
    events, names, queries = compile_story(lines,frozen["grammar"])
    output = invoke(binary, "read-test", dict(actions=program["actions"],queries=program["queries"],stories=events))
    return [(question, None if choice is None else vocab[choice])
            for question,vocab,choice in zip(queries,names,output,strict=True)]


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("learned",type=Path)
    parser.add_argument("--demo",action="store_true")
    args = parser.parse_args()
    source = EXAMPLE.splitlines() if args.demo else sys.stdin
    try:
        frozen = json.loads(args.learned.read_text())
        for question, word in answer(args.binary.resolve(),frozen,source):
            print(question, word if word is not None else "[unknown]")
    except ValueError as exc:
        parser.error(str(exc))
