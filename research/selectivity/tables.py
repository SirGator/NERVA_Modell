"""Stable tables. Missing transfer cells stay empty for synthetic arms."""
import csv
import gzip
import io


def write(path, rows):
    buf = io.StringIO()
    columns = dict.fromkeys(k for r in rows for k in r)
    writer = csv.DictWriter(buf, list(columns), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = buf.getvalue().encode()
    path.write_bytes(gzip.compress(data, 6, mtime=0) if path.suffix == ".gz" else data)
