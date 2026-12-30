"""Prespecified repetition of two retained-association contrasts on independent graphs."""

from . import survey

SEEDS = list(range(29100, 29148))
SELECTED = ("h1b0", "h16b3", "h4b3", "h4-layers", "h1-layers", "no-inner", "fixed-inner", "label16")
PRIMARY = {"partition": ("h16b3", "h1b0"), "layers": ("h4-layers", "h4b3")}
SECONDARY = {
    "one_part_layers": ("h1-layers", "h1b0"),
    "vs_no_inner": ("h16b3", "no-inner"),
    "vs_fixed_inner": ("h16b3", "fixed-inner"),
    "flat_vs_no_inner": ("h1b0", "no-inner"),
    "flat_vs_fixed": ("h1b0", "fixed-inner"),
    "label_control": ("label16", "h1b0"),
}


def cases():
    cases = survey.cases()
    return {
        f"{prefix}{arm}-{order}": cases[f"{prefix}{arm}-{order}"]
        for prefix in ("", "frozen-")
        for arm in SELECTED
        for order in ("ab", "ba")
    }


if __name__ == "__main__":
    survey.series(__doc__, SEEDS, cases())
