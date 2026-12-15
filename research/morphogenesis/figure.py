"""Generate the spatial map and verification panels from a completed replay."""
import csv
import gzip
import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape


def color(start, end, ratio):
    return "#" + "".join(f"{round(a+(b-a)*min(1,ratio)):02x}" for a, b in zip(start, end))


def panel(folder, arm):
    rows = [[0] * 8 for _ in range(8)]
    shares = []
    for seed in range(101, 117):
        record = json.loads(gzip.decompress((folder / f"{seed}-{arm}.json.gz").read_bytes()))
        edges = record["end"]["grown"]
        shares.append(sum(p % 8 < 4 for _, _, p, _ in edges) / len(edges))
        for _, _, post, _ in edges:
            rows[post//64][post % 8] += 1
    return rows, sum(shares) / len(shares)


def render(root):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="670" viewBox="0 0 1040 670">',
           '<title>Räumliche Entwicklung und Wirkungsabruf</title>',
           '<rect width="1040" height="670" fill="#faf9f5"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#172f40">']

    def label(x, y, value, size=14, bold=400, anchor="start", ink="#172f40"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{bold}" '
                   f'font-size="{size}" fill="{ink}">{escape(value)}</text>')

    def tile(x, y, width, height, ink):
        svg.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="2" fill="{ink}"/>')

    label(45, 43, "Wo bleiben neue Kontakte erhalten?", 27, 700)
    label(45, 72, "Nach Block B  ·  16 gleiche Startwerte je Bedingung  ·  Bildschirmänderung mit Cursorbewegung", 15)
    for n, (arm, name) in enumerate([("left", "Stärkere Quelle links"),
                                     ("uniform", "Gleicher Zugang"),
                                     ("right", "Stärkere Quelle rechts")]):
        x0 = 85 + n*321
        matrix, share = panel(root / "main", arm)
        label(x0+116, 113, name, 17, 700, "middle")
        for z, row in enumerate(matrix):
            y = 131 + (7-z)*29
            if not n:
                label(x0-10, y+18, str(z), 13, 400, "end")
            for x, count in enumerate(row):
                tile(x0+x*29, y, 27, 27, color((232, 237, 233), (8, 92, 102), count/128/2.5))
        label(x0, 384, "links", 13)
        label(x0+230, 384, "rechts", 13, 400, "end")
        label(x0+116, 413, (f"{share*100:.1f} % enden links").replace(".", ","), 16, 700, "middle")
    label(32, 144, "z", 16, 700)
    label(45, 448, "Neue Eingänge je Zelle, über y gemittelt", 14)
    for x in range(20):
        tile(417+10*x, 435, 10, 14, color((232, 237, 233), (8, 92, 102), x/19))
    label(409, 448, "0", 13, 400, "end")
    label(624, 448, "2,5", 13)
    label(691, 448, "z = 0 Motor   ·   z = 1, 2 Bild", 14)
    tile(45, 471, 950, 1, "#bdcacb")
    label(45, 510, "Wann passt die Antwort zur Taste?", 23, 700)
    label(45, 538, "Neue Startwerte 201–216  ·  stärkere Quelle links  ·  Grundansicht  ·  eindeutige Treffer von 64", 14)
    for i, (name, title) in enumerate([("next", "Mit Cursorbewegung"), ("next-controlled", "Cursor ortsfest")]):
        x0 = 45 + i*491
        label(x0, 572, title, 16, 700)
        with (root / name / "timing.csv").open() as f:
            cohort = [r for r in csv.DictReader(f) if r["arm"] == "left"]
        for j, (field, text, ink) in enumerate([("first", "bis 2,1 ms", "#095d68"), ("full", "unter 16 ms", "#a34a24")]):
            y = 587+29*j
            correct = sum(r[f"after_{field}_base"].count("1") for r in cohort)
            label(x0, y+14, text, 14)
            tile(x0+110, y, 288, 17, "#e1e7e5")
            tile(x0+110, y, 4.5*correct, 17, ink)
            label(x0+411, y+14, str(correct), 15, 700)
    return "\n".join(svg + ["</g></svg>", ""])


if __name__ == "__main__":
    print(render(Path(sys.argv[1])), end="")
