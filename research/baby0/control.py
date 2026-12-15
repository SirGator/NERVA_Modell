"""A single local command with no queue. Accepted only at a physical tick boundary."""

import argparse
import json
import os
import select
import sys
import time
from pathlib import Path
from uuid import uuid4

from .state import atomic, load, safe_folder
from .vm import ACTIONS, require

CONTROL = ("run", "pause", "take", "save", "quit")


def valid(command):
    return command in (*CONTROL, *ACTIONS) or (
        command.startswith("text ") and command.isascii() and command.isprintable()
        and 1 <= len(command[5:]) <= 48
    )


def submit(folder, command):
    safe_folder(folder)
    require(valid(command), "invalid command")
    session = load(folder / "session.json")
    require(session["running"], "no live session")
    identifier = uuid4().hex
    pending = folder / ("offer-" + identifier)
    data = {"nonce": session["nonce"], "id": identifier, "command": command}
    atomic(pending, data)
    try:
        # link fails when a previous command is still awaiting a boundary.
        os.link(pending, folder / "command.json")
    finally:
        pending.unlink()
    for _ in range(1200):
        time.sleep(0.1)
        if (folder / "receipt.json").exists():
            receipt = load(folder / "receipt.json")
            if receipt["id"] == identifier:
                require(receipt["accepted"], "command rejected in this mode")
                return receipt
    raise TimeoutError("no operator acknowledgment; inspect session before another request")


class Operator:
    def __init__(self, path, batch):
        self.path = path
        self.nonce = uuid4().hex
        self.interactive = not batch
        self.mode = "run" if batch else "pause"
        self.stop = False
        self.pending = None
        self.offer = self.path / "command.json"
        if self.offer.exists():
            self.offer.unlink()
        atomic(path / "session.json", {"nonce": self.nonce, "running": True})

    def close(self):
        atomic(self.path / "session.json", {"nonce": self.nonce, "running": False})

    def poll(self):
        if self.stop:
            return "quit"
        if self.offer.exists():
            packet = load(self.offer)
            self.offer.unlink()
            if packet["nonce"] == self.nonce:
                self.pending = packet["id"]
                return packet["command"]
        if self.interactive and select.select([sys.stdin], [], [], 0)[0]:
            line = sys.stdin.readline()
            return line.rstrip("\n") if line else "quit"
        return None

    def accept(self, command):
        if not valid(command):
            return False
        return (command in CONTROL or self.mode == "take" or
                self.mode == "pause" and command.startswith("text "))

    def reply(self, step, accepted):
        if self.pending:
            atomic(self.path / "receipt.json",
                   {"id": self.pending, "accepted": accepted, "step": step, "mode": self.mode})
            self.pending = None
        elif self.interactive:
            print(self.mode, "OK" if accepted else "abgelehnt", step, flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("command", help="run | pause | take | save | quit | action | 'text ...'")
    args = parser.parse_args()
    print(json.dumps(submit(args.folder, args.command)))
