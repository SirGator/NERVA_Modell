from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from sensory_organization.inputs import HASHES
from sensory_organization.trials import write

from .cohort import checked, compact, records


def row(n, k, fingerprint="common"):
    d = {
        "seed": n,
        "name": k,
        "engine": fingerprint,
        "revision": "version",
        "spec": {},
        "inputs": HASHES,
    }
    return {"description": d, "records": [[n, k]]}


class StreamingCohort(TestCase):
    def test_lossless_rows_preserve_all_addresses_and_metadata(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            items = []
            plans = {"a": {}, "b": {}}
            for n in (33, 34):
                for k in plans:
                    item = row(n, k)
                    items.append(item)
                    write(d / f"{k}-{n}.json.gz", item)
            old = d / "full.json.gz"
            new = d / "new.jsonl.xz"
            write(old, items)
            compact(d, new, [33, 34], plans)
            compact(d, new, [33, 34], plans)
            self.assertEqual(list(records(new)), list(records(old)))
            with self.assertRaises(ValueError):
                compact(d, new, [34, 33], plans)
            self.assertEqual(list(records(new)), items)
            self.assertEqual(self.read(items), items)

    def read(self, rows):
        def check(seed, spec, rr):
            self.assertEqual(rr[0][0], seed)
            self.assertEqual(spec, {})

        return list(checked(iter(rows), [33, 34], {"a": {}, "b": {}}, "version", check))

    def test_missing_duplicate_reordered_and_cross_start_binary_change_fail(self):
        a, b, c, d = [row(n, k) for n in (33, 34) for k in ("a", "b")]
        for rows in (
            [a, b, c],
            [a, a, c, d],
            [c, d, a, b],
            [a, b, c, d, d],
            [a, b, row(34, "a", "other"), row(34, "b", "other")],
        ):
            with self.assertRaises(ValueError):
                self.read(rows)
