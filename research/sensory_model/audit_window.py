"""Verify the time-constant controls including the learned and frozen tissue."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.trials import read

from .audit_orienting import audit

if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    names = ("joint", "early", "trigger", "memory", "recovery", "old", "tissue", "fixed")
    print(audit(read(a.archive), read(a.estimates), range(30961, 30965), names))
