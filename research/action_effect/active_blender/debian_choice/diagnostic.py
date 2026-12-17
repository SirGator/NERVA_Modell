"""Exploratory post hoc comparison of actual pulses, forecast addresses, and motor times."""

from neural_scaling import runner

from . import live


def diagnose(session):
    train = {r["key"]: {a for _, a in r["pulse"]} for r in session["rows"][:live.WARM]}
    result = []
    for r in session["rows"][live.WARM:]:
        p, key = r["proposal"], r["key"]
        if key == "wait":
            continue
        winner = live.as_motor(key)
        cutoff = p["quorum_us"][winner]
        predicted = [{a for t, a in spikes if t < cutoff} for spikes in p["forecast"]]
        support = predicted[winner]
        actual = {a for _, a in r["pulse"]}
        result.append({"step": r["step"], "key": key, "predicted": len(support),
                       "actual": len(actual), "common": len(support & actual),
                       "outside_train": len(support - train[key]), "same_as_train": support == train[key],
                       "other_forecast": len(predicted[1 - winner]), "quorum_us": p["quorum_us"],
                       "opponent_us": p["opponent_us"]})
    return result


if __name__ == "__main__":
    for episode in runner.load(live.ARCHIVE)["sessions"]:
        if episode["arm"] == "gated":
            rows = diagnose(episode)
            print(episode["seed"], "new forecast addresses:", sum(r["outside_train"] for r in rows))
            for row in rows:
                print(row)
