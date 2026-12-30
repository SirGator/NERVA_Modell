"""Prediction of a gate from local collaterals before the incoming images meet there."""

from .omission import capture, check_family, describe, original, run

SEEDS = list(range(30580, 30586))
REVISION = "6dc6c9e186b3a056d28fe1d6c81faa91e3bf1686"
SETTINGS = {
    "low": 0.26,
    "high": 0.54,
    "threshold": 0.5,
    "veto": 1.2,
    "primer": 2.4,
    "collateral": 4.5,
    "delay": 50,
    "opposite": True,
    "learn": True,
}


def regulated(**kwargs):
    return original(regulator=SETTINGS | kwargs)


def designs():
    return {
        "original": original(),
        "retuned": original(image=0.60, inhibition=0.30),
        "predict": regulated(),
        "inactive": regulated(veto=0.0),
        "locked": regulated(learn=False),
        "unpaired": regulated(collateral=0.0),
        "same": regulated(opposite=False),
        "late": regulated(delay=100),
        "early": regulated(delay=10),
        "weak": regulated(veto=0.15),
        "common": regulated(low=0.40, high=0.40),
        "small": regulated(low=0.14, high=0.42),
        "large": regulated(low=0.38, high=0.66),
        "broad": regulated(low=0.12, high=0.68),
        "two": regulated(threshold=1.5),
        "four": regulated(threshold=3.5),
        "no_lateral": original(inhibition=0.0, regulator=SETTINGS),
        "both": original(image=0.6, inhibition=0.3, regulator=SETTINGS),
    }


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
