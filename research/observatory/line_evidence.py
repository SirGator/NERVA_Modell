"""Cross-check the compact free01 tables. No local guest or media needed to verify."""

import gzip
import json
from argparse import ArgumentParser
from pathlib import Path

from .line_information import ARMS, LAGS, OFFSETS, PARTS, SIZE, stats

ARCHIVE = Path(__file__).with_name("line-results.json.gz")
ROOT = Path("target")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify_score(s, n):
    counts = s["counts"]
    check(sum(counts) == n and len(counts) == 4 and min(counts) >= 0, "invalid response table")
    pairs = [
        p for p, k in zip(((1, 0), (0, 1), (1, 1), (0, 0)), counts, strict=True) for _ in range(k)
    ]
    check(stats(pairs) == s, "information or null model mismatch")


def verify_routes(stage, previous):
    matrix = stage["hemispheres"]
    n = stage["core_contacts"]
    for key, total in (
        ("start", n - stage["births"] + stage["removed"]),
        ("end", n),
        ("births", stage["births"]),
        ("returning", stage["returning"]),
    ):
        rows = matrix[key]
        check(
            len(rows) == 4
            and all(len(row) == 4 and min(row) >= 0 for row in rows)
            and sum(map(sum, rows)) == total,
            "invalid route counts",
        )
    if previous is not None:
        check(matrix["start"] == previous, "hemisphere inventory changed between segments")
    for i in range(4):
        for j in range(4):
            births = matrix["births"][i][j]
            check(
                matrix["returning"][i][j] <= births
                and matrix["end"][i][j] <= matrix["start"][i][j] + births,
                "impossible route changes",
            )
    return matrix["end"]


def verify_age(a, *, transfer=False):
    check(set(a["arms"]) == set(ARMS if transfer else ARMS[:2]), "missing probe")
    expected = {f"{g}_{feature}" for g in PARTS for feature in ("pattern", "count", "centered")}
    for arm in a["arms"].values():
        check(len(arm["lag"]) == LAGS, "missing lag")
        for row in arm["lag"]:
            check(
                set(row["scores"]) == expected
                and set(row["fixed_readout"]) == {"core_pattern", "motor_pattern"},
                "incomplete readouts",
            )
            for s0 in (*row["scores"].values(), *row["fixed_readout"].values()):
                verify_score(s0, SIZE)
            if "no_residual" in row:
                verify_score(row["no_residual"], SIZE - a["residual_pairs"][1])


def verify(data):
    history = data["history"]
    stages = history["segments"]
    results = data["information"]
    panel = results["panel"]
    check(history["end_offset"] == OFFSETS[-1] and len(stages) == 3, "wrong horizon")
    check(panel["offsets"] == list(OFFSETS) and len(results["ages"]) == 3, "wrong ages")
    check(len(panel["images"]) == 2 * SIZE, "wrong sample size")
    for half in (panel["images"][:SIZE], panel["images"][SIZE:]):
        for sign in (-1, 1):
            check(
                len({i // 100 for i, d in half if sign * d >= 12}) == SIZE // 2,
                "unbalanced samples",
            )
    last_routes = None
    offset = history["start_offset"]
    for i, (s, a) in enumerate(zip(stages, results["ages"], strict=True)):
        check(
            s["from_window"] == offset and s["to_window"] == a["offset"] == OFFSETS[i],
            "wrong clock",
        )
        check(
            s["journal_sha256"] == panel["journals"][i]
            and s["model_sha256"] == panel["checkpoints"][i],
            "different sources",
        )
        offset = s["to_window"]
        births = sum(r["formed"] for r in s["phases"])
        removed = sum(r["removed"] for r in s["phases"])
        check(
            s["synapses_at_start"] + births - removed == s["synapses_at_end"], "synapse imbalance"
        )
        if i:
            pairs = data["pairs"]["sealed"][str(i + 1)]
            last_routes = verify_routes(pairs, last_routes)
            check(
                pairs["prefix_sha256"] == s["journal_sha256"]
                and pairs["births"] == births
                and pairs["removed"] == removed
                and pairs["core_contacts"] + 1759 == s["synapses_at_end"],
                "pair accounting",
            )
        verify_age(a, transfer=i == 2)
    preview = data["pairs"]["preview_segment_4"]
    verify_routes(preview, last_routes)
    check(
        preview["windows"] == 10000
        and preview["end_offset"] == offset + 10000
        and stages[-1]["synapses_at_end"] + preview["births"] - preview["removed"]
        == preview["core_contacts"] + 1759,
        "different provisional horizon",
    )
    check(data["growth"]["through_us"] == offset * 50000, "different growth horizon")
    lesion = data["lesion"]
    with gzip.open(ARCHIVE.with_name("open-results.json.gz")) as stream:
        previous = json.load(stream)
    check(
        lesion["checkpoint"] == previous["sync"][2]["model"]
        and lesion["framework"] == panel["framework"]
        and lesion["recorded_binary"] == previous["pause"]["binary"]
        and panel["checkpoints"][0] == previous["sync"][-1]["model"],
        "unmatched original study",
    )
    check(
        lesion["windows"] == 44 and lesion["groups"][0]["ids"] == [1044, 1045, 1046, 1047],
        "wrong lesion",
    )
    return offset


def assemble(information):
    result = {
        name: json.loads((ROOT / path / "report.json").read_bytes())
        for name, path in (
            ("pairs", "pair-turnover"),
            ("lesion", "contact-lesion"),
            ("growth", "line-growth"),
            ("history", "line-history"),
        )
    }
    result["information"] = json.loads(information.read_bytes())
    verify(result)
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--assemble", type=Path, help="read the offline information results and local reports"
    )
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.assemble:
        blob = json.dumps(
            assemble(args.assemble), allow_nan=False, sort_keys=True, separators=(",", ":")
        ).encode()
        with args.archive.open("xb") as stream:
            stream.write(gzip.compress(blob, mtime=0))
    with gzip.open(args.archive) as source:
        offset = verify(json.load(source))
    print("verified through", offset, "windows with separate 10000-window prefix")
