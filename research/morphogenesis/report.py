"""Aggregate paired seeds. Each four-bit string is ordered i, m, c, x."""
import csv
from pathlib import Path
import sys
import statistics as stats


def report(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    print(path.name)
    print("arm n L% grown spent denial late quiet predicted A1 A2 both B1 B2 new all reversed joint zoom intJ intZ select")
    shares = {}
    for arm in dict.fromkeys(r["arm"] for r in rows):
        cohort = [r for r in rows if r["arm"] == arm]

        def count(col, part=slice(None)):
            return sum(r[col][part].count("1") for r in cohort)

        def mean(col):
            return round(stats.mean(float(r[col]) for r in cohort), 1)

        def both(old, part):
            return sum(a == old and b == "1" for r in cohort
                       for a, b in zip(r["before_base"][part], r["after_base"][part]))

        shares[arm] = {r["seed"]: int(r["left"]) / max(1, int(r["grown"])) for r in cohort}
        a, b = slice(2), slice(2, 4)
        print(arm, len(cohort), round(stats.mean(shares[arm].values())*100, 2),
              *(mean(k) for k in ("grown", "spent", "denied", "late", "quiet", "after_active")),
              count("before_base", a), count("after_base", a), both("1", a),
              count("before_base", b), count("after_base", b), both("0", b),
              count("after_base"), count("after_reversed"), count("after_joint"), count("after_zoom2"),
              count("internal_joint"), count("internal_zoom2"), mean("selective"))
    diff = [(p-shares["right"][s])*100 for s, p in shares["left"].items()]
    print("left minus right (percentage points), positive pairs, min/mean/max",
          sum(x > 0 for x in diff), *(round(f(diff), 3) for f in (min, stats.mean, max)))
    print("electrode hits", rows[0]["fixed_joint"], rows[0]["fixed_zoom2"])
    for a in ("cut", "matched", "thin_new", "thin_old"):
        group = [r for r in rows if r["arm"] == a]
        print(a, "mean contacts and mass",
              *(round(stats.mean(float(r[k]) for r in group), 3) for k in ("cut", "mass")))


def retention(rows):
    print("order gate second first correct retained newly correct eligible all four")
    for gate in ("first", "full"):
        for order in ("AB", "BA"):
            new = slice(2, 4) if order == "AB" else slice(2)
            for second in ("active", "fixed"):
                cohort = [r for r in rows if (r["order"], r["gate"], r["second"]) == (order, gate, second)]
                print(order, gate, second, *(sum(int(r[k]) for r in cohort)
                      for k in ("learned", "retained", "acquired")),
                      sum(r["before"][new].count("0") for r in cohort),
                      sum(int(r["all_four"]) for r in cohort))


def timing(rows):
    print("arm connected base joint zoom2 (first/full) graphs with return path and active new cells")
    for arm in dict.fromkeys(r["arm"] for r in rows):
        cohort = [r for r in rows if r["arm"] == arm]
        print(arm, sum(int(r["connected"]) for r in cohort),
              *(sum(r[f"after_{gate}_{view}"].count("1") for r in cohort)
                for view in ("base", "joint", "zoom2") for gate in ("first", "full")),
              *(sum(int(r[key]) > 0 for r in cohort) for key in ("back", "late_cells")))


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        path = Path(arg)
        with path.open() as f:
            data = list(csv.DictReader(f))
        if "learned" in data[0]:
            print(path.name)
            retention(data)
        elif "late_cells" in data[0]:
            print(path.name)
            timing(data)
        elif "first_background" in data[0]:
            print(path.name)
            for key in data[0]:
                if key not in ("seed", "channel"):
                    print(key, sum(int(r[key]) for r in data))
        else:
            report(path)
