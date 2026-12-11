"""One continuous take with two separate exposures in a disposable Debian guest."""
import json
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image
from pilot_qmp import request, session

PILOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PILOT.parent))
from discovery import navigation
from discovery.engine import recall
from discovery.reuse import load


def perceive(image):
    # Register the task logo and use the same seven positions as the million
    # probe. Neither the score nor the textual coordinates are read.
    orange, mint = (255, 113, 72), (175, 249, 207)
    rgb = image.tobytes()
    i = 0
    while (i := rgb.find(bytes(orange), i)) >= 0:
        y, x = divmod(i // 3, image.width)
        i += 1
        if x < 50 or y < 20 or x + 910 > image.width or y + 492 > image.height:
            continue
        if (image.getpixel((x - 10, y + 6)) != orange
                or image.getpixel((x + 10, y + 12)) != orange
                or image.getpixel((x, y - 1)) == orange
                or image.getpixel((x - 1, y)) == orange):
            continue
        def read(offset, color):
            spots = [j for j in range(7) if image.getpixel(
                (x - 50 + 32 + 14 * (offset + 8 * j), y - 20 + 66 + 7 * 28)) == color]
            if len(spots) != 1:
                raise RuntimeError("ambiguous marker")
            return spots[0]
        return read(8, orange), read(5, mint)
    raise RuntimeError("navigation task is not visible")


def experiment(state, out, library, launch):
    out.mkdir()
    observations = []
    transitions = []
    with session(state / "qmp.sock") as stream:
        def press(*keys, delay=0.8):
            request(stream, "send-key", keys=[{"type": "qcode", "data": k} for k in keys],
                    **{"hold-time": 70})
            time.sleep(delay)

        def scene():
            frame = out / "screen.ppm"
            request(stream, "screendump", filename=str(frame.resolve()))
            with Image.open(frame) as image:
                return perceive(image)

        press("alt", "f2")
        for letter in launch:
            press({"-": "minus", " ": "spc"}.get(letter, letter), delay=0.14)
        press("ret", delay=2.3)
        scene()
        press("r")
        for episode in range(12):
            if episode:
                press("spc")
            x, goal = scene()
            row = dict(start=x, goal=goal, steps=[])
            observations.append(row)
            if episode == 4:
                memory = navigation.fit(transitions)
                path = out / "transition.json"
                path.write_text(json.dumps(memory, indent=2) + "\n")
                policy = recall(json.loads(path.read_text()), navigation.candidates())
                algorithm = load(library)["program"]
            for _ in range(3 if episode < 4 else 12):
                if x == goal:
                    break
                if episode < 4:
                    key, forecasts = "ad"[episode % 2], None
                else:
                    key, forecasts = navigation.choose(policy, algorithm, x, goal)
                press(key)
                successor, marker = scene()
                if marker != goal:
                    raise RuntimeError("unexpected scene transition")
                if episode < 4:
                    transitions.append((x, key, successor))
                row["steps"].append(dict(key=key, predicted=forecasts, actual=successor))
                x = successor
            row["reached"] = x == goal
            (out / "trace.json").write_text(json.dumps(observations, indent=2) + "\n")
            print(out.name, episode + 1, row["reached"], flush=True)
            time.sleep(0.55)
        time.sleep(2)
        press("esc")


def main():
    state, out, library = map(Path, sys.argv[1:])
    out.mkdir()
    stop = out / "finished"
    command = [sys.executable, PILOT / "record-desktop.py", state / "record.sock",
               out / "desktop.mp4", "--seconds", "2", "--stop-file", stop]
    with subprocess.Popen(command) as recording:
        try:
            time.sleep(2)
            if recording.poll() is not None:
                raise RuntimeError("recording failed to start")
            experiment(state, out / "first", library, "nerva-task")
            experiment(state, out / "second", library, "nerva-task --reversed")
        finally:
            stop.touch()
        if recording.wait() != 0:
            raise RuntimeError("recording failed")


if __name__ == "__main__":
    main()
