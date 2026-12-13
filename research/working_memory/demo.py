"""Lokale Ausgabe aus den Impulsen des H100-Rings. Kein Zugriff auf eine VM."""

import argparse
import json
import os
from pathlib import Path
import sys
from .capture import process
from .stimuli import LETTERS, CUES, MEANINGS, Display, require

ORDERS = {"vorwaerts": "copy", "rueckwaerts": "reverse", "still": "hold"}
HEADER = b"P6\n1280 800\n255\n"


def pictures(paths):
    for path in paths:
        require(
            path.stat().st_size == len(HEADER) + 1280 * 800 * 3, "Falsche Größe des Kamerabilds"
        )
        data = path.read_bytes()
        require(data.startswith(HEADER), "Kamerabild benötigt den P6-Kopf 1280 800 und 255")
        yield data


def present(step, images):
    result = []
    for ppm in images:
        row = step(ppm)
        k = row["response"]["output"]
        result.append(
            dict(
                ms=row["end"] // 1000,
                letter=LETTERS[k] if k is not None else "",
                nachgesehen="probe" in row,
            )
        )
    return result


def demo(binary, policy, zellen, start, wort, auftrag, warten, schrift, bilder):
    if bilder is None:
        require(
            1 <= len(wort) <= 8 and all(c in LETTERS for c in wort),
            "Erwartet werden 1 bis 8 Buchstaben A bis Z",
        )
        display = Display(schrift)
    refocus = None
    if policy.is_dir():
        from .focus import center

        refocus = center
        require(
            zellen <= 1000000,
            "Für den zweiten Blick sind höchstens eine Million Zellen pro Ring vorgesehen",
        )
    with process(binary, zellen, start, policy, refocus=refocus) as step:
        if bilder is not None:
            rows = present(step, pictures(bilder))
            yield dict(auftrag="Bilder", ausgabe="".join(r["letter"] for r in rows), impulse=rows)
            return
        orders = ORDERS if auftrag == "alle" else [auftrag]
        for kind in orders:
            hint = CUES[MEANINGS.index(ORDERS[kind])]
            scene = wort + " " * warten + hint + " " * 10
            rows = present(step, (display.render(c) for c in scene))
            k = len(scene) - 10
            yield dict(
                auftrag=kind,
                hinweis=hint,
                bis_hinweis="".join(r["letter"] for r in rows[:k]),
                ausgabe="".join(r["letter"] for r in rows[k:]),
                impulse=rows,
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, help="Pfad zu recall_memory")
    parser.add_argument("policy", type=Path, help="Gelernte Gewichte")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--wort", default="NERVA", type=lambda s: s.upper() if s.isascii() else s)
    group.add_argument(
        "--bilder", nargs="+", type=Path, help="Fortlaufende P6-Bilder anstelle des Wortversuchs"
    )
    parser.add_argument("--auftrag", choices=(*ORDERS, "alle"), default="alle")
    parser.add_argument("--schrift", choices=("mono", "sans"), default="mono")
    parser.add_argument("--warten", type=int, choices=range(8, 17), default=12, metavar="8..16")
    parser.add_argument("--zellen", type=int, choices=(100000, 1000000, 100000000), default=100000)
    parser.add_argument("--start", type=int, default=985)
    parser.add_argument(
        "--zweiter-blick",
        action="store_true",
        help="Spezialisierte Leser mit zweiter Kamera aktivieren",
    )
    parser.add_argument(
        "--json", action="store_true", help="Alle Fenster mit Zeit und Motorimpuls anzeigen"
    )
    opt = vars(parser.parse_args())
    json_lines = opt.pop("json")
    if opt.pop("zweiter_blick"):
        if not os.getenv("FOCUS_BINARY") or not os.getenv("FOCUS_POLICY"):
            parser.error("FOCUS_BINARY und FOCUS_POLICY fehlen")
        opt.update(binary=Path(os.environ["FOCUS_BINARY"]), policy=Path(os.environ["FOCUS_POLICY"]))
    if not 0 <= opt["start"] < 2**64:
        parser.error("Startwert außerhalb des Bereichs")
    try:
        for response in demo(**opt):
            if json_lines:
                print(json.dumps(response, ensure_ascii=False), flush=True)
            else:
                if response.get("bis_hinweis"):
                    print("Ausgabe vor Freigabe", response["bis_hinweis"], file=sys.stderr)
                print(response["auftrag"], response["ausgabe"] or "–", flush=True)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
