"""Reconcile both exposures and all first actions with the uncut desktop video."""
import json
from pathlib import Path
import sys

from task_video import info, states

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from discovery import navigation
from discovery.engine import recall
from discovery.reuse import load

TRAIN = [(3, 0), (3, 0), (3, 6), (3, 6)]
TEST = [(3, 5), (2, 1), (4, 5), (3, 2), (3, 1), (2, 3), (4, 3), (3, 4)]


def check(root, library):
    video = root / "desktop.mp4"
    source = info(video)
    assert (source["width"], source["height"], source["r_frame_rate"]) == (1280, 800, "10/1")
    frame_count, changes = states(video)
    assert int(source["nb_frames"]) == frame_count
    expected = []
    first_actions = []
    print(frame_count, "frames,", source["duration"], "seconds")
    for run in ("first", "second"):
        path = root / run
        trace = json.loads((path / "trace.json").read_text())
        model = json.loads((path / "transition.json").read_text())
        policy = recall(model, navigation.candidates())
        transitions, actions = [], []
        print(run, "begins at", changes[len(expected)][0])
        for i, (row, scene) in enumerate(zip(trace, TRAIN + TEST, strict=True)):
            x, goal = row["start"], row["goal"]
            assert (x, goal) == scene
            expected.append(scene)
            if i == len(TRAIN):
                assert json.loads(json.dumps(navigation.fit(transitions))) == model
                print(run, "test begins at", changes[len(expected) - 1][0], policy)
            if i >= len(TRAIN):
                actions.append(row["steps"][0]["key"])
                assert len(row["steps"]) == abs(x - goal)
            else:
                assert len(row["steps"]) == 3
            for event in row["steps"]:
                key, actual = event["key"], event["actual"]
                if i < len(TRAIN):
                    assert key == "ad"[i % 2] and event["predicted"] is None
                    transitions.append((x, key, actual))
                else:
                    assert (key, event["predicted"]) == navigation.choose(
                        policy, library["program"], x, goal)
                    assert actual == navigation.predict(policy, (x, key))
                    assert abs(actual - goal) < abs(x - goal)
                expected.append((actual, goal))
                x = actual
            assert row["reached"] == (x == goal)
            assert i < len(TRAIN) or x == goal
        first_actions.append(actions)
    assert all(a != b for a, b in zip(*first_actions, strict=True))
    assert expected == [v for _, v in changes], (expected, changes)
    print(len(expected), "visible states verified, opposite first actions for all eight goals")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    check(Path(sys.argv[1]), load(sys.argv[2]))
