"""E-21: separate the effect of an exterior cue from an action's feedback."""
import argparse
import json
from pathlib import Path

from .h275_consolidation import score
from .h275_decaying_confirmation import DecayingConfirmation


WINDOWS = 512
INITIAL = 0.5
TOLERANCE = 0.001


def observe(stimulus, action, stimulus_gain=0.25, action_gain=0.25, interaction=0.0):
    return 0.25 + stimulus_gain * stimulus + action_gain * action + interaction * stimulus * action


def action_for(stimulus, prediction):
    return int(stimulus == 1 and prediction >= 3 / 8)


def diagonal(state):
    samples = [(stimulus, action_for(stimulus, state.magnitude)) for stimulus in (0, 1, 0, 1)]
    observed = [observe(stimulus, action) for stimulus, action in samples]
    return (observed[1] + observed[3] - observed[0] - observed[2]) / 2


def factorial(samples):
    if any((stimulus, action) not in samples for stimulus in (0, 1) for action in (0, 1)):
        return None, None, None
    stimulus_effect = [samples[1, action] - samples[0, action] for action in (0, 1)]
    action_effect = [samples[stimulus, 1] - samples[stimulus, 0] for stimulus in (0, 1)]
    first, second = stimulus_effect
    reference = (first + second) / 2 if first == second else None
    return stimulus_effect, action_effect, reference


def panel(interaction=0.0):
    return {(stimulus, action): observe(stimulus, action, interaction=interaction)
            for stimulus in (0, 1) for action in (0, 1)}


def run():
    natural = DecayingConfirmation(INITIAL)
    crossed = DecayingConfirmation(INITIAL)
    assert all(observe(value, value) == observe(value, value, 0.0, 0.5) for value in (0, 1))

    stimulus_effect, action_effect, reference = factorial(panel())
    assert stimulus_effect == action_effect == [0.25, 0.25]
    assert reference == 0.25
    for _ in range(WINDOWS):
        natural.observe(score(natural.magnitude, diagonal(natural)))
        crossed.observe(score(crossed.magnitude, reference))

    assert natural.magnitude == INITIAL
    assert abs(crossed.magnitude - reference) <= TOLERANCE
    effects, _, invalid = factorial(panel(interaction=-0.5))
    assert effects == [0.25, -0.25]
    assert invalid is None
    before = crossed.magnitude
    assert not crossed.observe(invalid)
    assert crossed.magnitude == before
    incomplete = panel()
    del incomplete[1, 0]
    assert factorial(incomplete) == (None, None, None)

    return {
        "windows": WINDOWS,
        "true_stimulus_effect": reference,
        "action_effect_at_fixed_stimulus": action_effect,
        "natural_prediction": natural.magnitude,
        "independent_prediction": crossed.magnitude,
        "natural_actions_at_0_and_1": [action_for(x, natural.magnitude) for x in (0, 1)],
        "independent_actions_at_0_and_1": [action_for(x, crossed.magnitude) for x in (0, 1)],
        "interaction_stimulus_effects": effects,
        "interaction_common_reference": invalid,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x") as stream:
        json.dump(run(), stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
