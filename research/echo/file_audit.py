"""Offline checks for F1. Optional model replay runs without a guest."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw


CONFIG = dict(seed=7171, cells=512, resolution=64, coding="poisson", rgb=False,
              keyboard="full", plastic=True, feedback=True, fanout=4, architecture="cortical",
              verify=True, pair_stdp=False, distributed=True, motor_scale=None)
MOD = set("shift shift_r ctrl ctrl_r alt alt_r meta_l meta_r".split())
MOVE = dict(kp_4=(-1, 0), kp_6=(1, 0), kp_8=(0, -1), kp_2=(0, 1))
CLICK = dict(kp_5="left", kp_decimal="right", kp_7="wheel-up", kp_1="wheel-down")
ARMS = ("closed-contents", "closed-location", "open-contents", "open-location")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def view(path):
    with Image.open(path) as image:
        require(image.mode == "RGB" and image.size == (1280, 800), str(path))
        return image.copy()


def setup(arm, sentence):
    """Reconstruct the exact authorized setup independently of the facilitator."""
    def tap(*codes):
        yield ("keys", list(codes))
        yield ("keys", [])

    def type_text(text):
        for char in text:
            prefix = ["shift"] if char.isupper() else []
            yield from tap(*prefix, {" ": "spc", ".": "dot", "/": "slash"}.get(char, char.lower()))

    yield ("document", [arm])
    yield from tap("alt", "f2")
    yield from tap("ctrl", "a")
    yield from type_text("mousepad")
    yield from tap("ret")
    yield ("compose", [])
    yield from type_text(sentence)
    yield ("save", [])
    yield from tap("ctrl", "s")
    yield from tap("ctrl", "a")
    yield from type_text("/home/user/Desktop/Aufgabe.txt")
    yield from tap("ret")
    if arm == "closed":
        yield from tap("alt", "f4")
        yield ("abs", [16384, 16384])
        yield ("button", ["left", True])
        yield ("button", ["left", False])
    yield ("handover", [])


def decode(layout, events, stop, pending):
    # All motor cells were recorded. Nerve transit takes 1 us, so a last-us
    # spike belongs to the next decoder window, even at a file boundary.
    spikes = pending + [(time + 1, layout[cell-4608]) for time, cell in events if 4608 <= cell < 4713]
    counts = Counter(key for time, key in spikes if time <= stop)
    first = {}
    for time, key in spikes:
        if time <= stop:
            first.setdefault(key, time)
    chosen = [k for k in layout if k in MOD and counts[k]]
    ranks = {k: (counts[k], -first[k]) for k in first if k not in MOD}
    leaders = [k for k in ranks if ranks[k] == max(ranks.values())]
    if len(leaders) == 1:
        chosen.extend(leaders)
    best = [k for k in counts if counts[k] == max(counts.values())]
    sent = [k for k in chosen if k not in MOD or best == [k]]
    return [counts[k] for k in layout], chosen, sent, [e for e in spikes if e[0] > stop]


def physical(sent, pointer):
    keys = [k for k in sent if k not in MOVE and k not in CLICK]
    yield ("keys", keys)
    for k in sent:
        if k in MOVE:
            pointer[:] = [min(32767, max(0, x+1024*d)) for x, d in zip(pointer, MOVE[k])]
            yield ("abs", pointer.copy())
        if k in CLICK:
            for down in (True, False):
                yield ("button", [CLICK[k], down])
    if keys:
        yield ("keys", [])


def sheet(path, frames):
    # Review aid only. Include timestamps or one-based observation numbers.
    page = Image.new("RGB", (4*320, ((len(frames)+3)//4)*218))
    draw = ImageDraw.Draw(page)
    for j, (label, frame) in enumerate(frames):
        x, y = 320*(j % 4), 218*(j // 4)
        page.paste(frame, (x, y))
        draw.text((x+4, y+201), label, fill="white")
    page.save(path)


def video(folder, output, meta, handover, last_action):
    clock = lines(folder / "clock.jsonl")
    previous, seen = -1, 0
    for c in clock:
        require(c["frame"] == previous+1+c["repeated"] and c["repeated"] >= 0 and
                c["start"] == meta["clock"] and c["fps"] == 10 and c["captured"] > seen, "camera log")
        previous, seen = c["frame"], c["captured"]
    require(seen > last_action and clock[0]["captured"] < handover, "camera does not cover trial")
    movie = folder / "guest.mp4"
    cmd = ["ffmpeg", "-v", "error", "-xerror", "-threads", "2", "-i", movie,
           "-vf", "scale=320:200", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    images = []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        count = 0
        while raw := proc.stdout.read(320*200*3):
            current = Image.frombytes("RGB", (320, 200), raw)
            # Sample by cumulative visible change as well as a regular cadence.
            if not images or count % 25 == 0 or count == previous or sum(
                    ImageChops.difference(current, images[-1][1]).convert("L").histogram()[40:]) > 75:
                images.append((f"{count/10:.1f} s", current))
            count += 1
        require(proc.wait() == 0 and count == previous + 1, "damaged or truncated camera footage")
    sheet(output / (folder.name+"-video.jpg"), images)
    return dict(frames=count, repeated=count-len(clock), sha256=digest(movie))


def audit(folder, output):
    arm, word = folder.name.split("-")
    sentence = f"Show the {word} of the current folder in the terminal."
    meta = json.loads((folder/"meta.json").read_text())
    require(meta.get("completed") and meta["observations"] == meta["steps"] == 120 and
            meta["journal_sha256"] == digest(folder/"journal.jsonl"), "unfinished or altered run")
    expected = dict(name="Aufgabe.txt", preopened=arm == "open",
                    setup_sha256=digest(folder.parent/"source/instruction.py"))
    if "task" in meta:
        require(meta["task"] == sentence, "evaluator text")
    else:
        expected["sha256"] = sha256(sentence.encode()).hexdigest()
    require(meta["config"] == CONFIG and meta["mode"] == "desktop-peak" and
            meta["delay"] == 0.30 and meta["apps"] == ["continue"] and not meta["parent"] and
            meta["binary"] == digest(folder.parent/"observe") and meta["document"] == expected, "protocol")
    with gzip.open(folder / "header.json.gz") as stream:
        header = json.load(stream)
    layout = header["keys"]
    groups = {c[0]: c[1] for c in header["cells"]}
    require(len(set(layout)) == len(layout) == 105 and MOD <= set(layout) and
            header["groups"] == [4096]+[64]*8+[105]*2 and
            all(cell in groups for cell in range(4096,4818)) and
            header["initial"]["synapses"] == 19272 and header["bin_us"] == 5000 and
            [c[0] for c in header["cells"] if c[1] == 9] == list(range(4608,4713)), "layout")
    events = lines(folder/"actions.jsonl")
    target = list(setup(arm, sentence))
    given = events[:len(target)]
    require([(e["type"],e["values"]) for e in given] == target and
            all(e["origin"] == "extern" for e in given) and
            all(e["origin"] == "neuronal" for e in events[len(target):]) and
            all(a["t"] <= b["t"] for a,b in zip(events,events[1:])), "unexpected intervention")
    cursor, copied, pending, pointer = len(target), [], [], [16384, 16384]
    rows = lines(folder/"journal.jsonl")
    require(len(rows) == 120 and given[-1]["t"] <= rows[0]["t"], "handover")
    totals, thumbs, verified = Counter(), [], set()
    synapses = header["initial"]["synapses"]
    for i, row in enumerate(rows):
        issue = f"{folder.name} window {i+1}"
        require(row["i"] == i and row["app"] == "continue" and row["phase"] == 0 and
                row["start"] == 50000*i+1 and row["end"] == 50000*(i+1) and
                row["identical"] is True and row["executed"] == copied, issue+" twin/copy")
        with gzip.open(folder / f"windows/{i}.json.gz") as stream:
            window = json.load(stream)
        events_neural = window["events"]
        bins = [[0]*10 for _ in header["groups"]]
        for t, cell in events_neural:
            require(row["start"] <= t <= row["end"], issue+" time")
            bins[groups[cell]][(t-row["start"])//5000] += 1
        synapses += len(window["growth"]) - len(window["pruned"])
        require(row["spikes"] == sum(g[0] for g in row["regions"]) == len(events_neural)+window["omitted"] and
                row["homeostasis"] == sum(g[3] for g in row["regions"]) and
                row["synapses"] == synapses and len(window["growth"]) == row["formed"] and
                len(window["pruned"]) == row["removed"] and len(events_neural) < 32768 and
                all(g[0] == sum(g[4]) for g in row["regions"]) and
                bins[1:] == [g[4] for g in row["regions"][1:]], issue+" measurements")
        motor, keys, copied, pending = decode(layout, events_neural, row["end"], pending)
        require((row["motor"],row["keys"],row["sent"]) == (motor,keys,copied), issue+" motor")
        expected = list(physical(copied, pointer))
        actual = events[cursor:cursor+len(expected)]
        limit = rows[i+1]["t"] if i+1 < len(rows) else float("inf")
        require([(a["type"],a["values"]) for a in actual] == expected and
                row["t"] <= row["decided"] <= actual[0]["t"] <= actual[-1]["t"] < limit, issue+" device")
        cursor += len(actual)
        totals.update({k:row[k] for k in ("spikes","homeostasis","increase","decrease","formed","removed")})
        key = row["image"]
        if key not in verified:
            image = view(folder / "frames" / (key+".png"))
            require(sha256(b"1280,800:"+image.tobytes()).hexdigest() == key, issue+" pixels")
            verified.add(key)
            thumbs.append((str(i+1), image.resize((320,200))))
    require(cursor == len(events) and pointer == meta["pointer"], "unmatched events")
    sheet(output / (folder.name+"-sensor.jpg"), thumbs)
    sent = [row["sent"] for row in rows]
    channels = Counter(k for codes in sent for k in codes)
    sequence = ["+".join(s) if s else "-" for s in sent]
    active = [(i+1, s) for i,s in enumerate(sequence) if s != "-"]
    pairs = [active[i:i+3] for i in range(len(active)-1)
             if [s for _,s in active[i:i+2]] == ["l","s"]]
    stages = {stage: digest(folder/(stage+".png"))
              for stage in ("initial","composed","destination","saved","start")}
    first = view(folder / "frames" / (rows[0]["image"]+".png"))
    diff = ImageChops.difference(view(folder/"start.png"), first).getbbox()
    camera = video(folder, output, meta, given[-1]["t"], events[-1]["t"])
    return dict(camera=camera, journal=meta["journal_sha256"], actions=digest(folder/"actions.jsonl"),
                handover_s=(given[-1]["t"]-meta["clock"])/1e6, distinct=len(verified),
                twin=len(rows), setup=len(given), device_events=cursor-len(given),
                sequence=sequence, channels=channels, idle=len(rows)-len(active),
                stages=stages, handover_bbox=diff, ls_pairs=pairs,
                ls_enter=[p for p in pairs if len(p)==3 and p[-1][1] in ("ret","kp_enter")],
                totals=totals, synapses=synapses), rows


def pixel_delta(a, b):
    """Recompute area-averaged luminance in the changed bins, rounding each f32 operation."""
    fmt = struct.Struct("f")

    def single(value):
        return fmt.unpack(fmt.pack(value))[0]

    cr, cg, cb = map(single, (0.2126, 0.7152, 0.0722))

    def gray(image, x, y):
        total = 0.
        n = 0
        for j in range(y*800//64, (y+1)*800//64):
            for i in range(x*20, (x+1)*20):
                r,g,b = image.getpixel((i,j))
                v = single(single(single(cr*r)+single(cg*g))+single(cb*b))
                total = single(total + single(v/255.))
                n += 1
        return min(1., single(total/n))

    diff = ImageChops.difference(a,b)
    x0,y0,x1,y1 = diff.getbbox()
    bins = set()
    pixels = 0
    for y in range(y0,y1):
        for x in range(x0,x1):
            if any(diff.getpixel((x,y))):
                pixels += 1
                bins.add((x//20, ((y+1)*64-1)//800))
    changed = {64*y+x: gray(a,x,y)-gray(b,x,y) for x,y in sorted(bins)}
    return dict(pixels=pixels, changed_bins={k:v for k,v in changed.items() if v},
                clock=diff.crop((1100,0,1170,26)).getbbox() is not None, bbox=diff.getbbox())


def compare(left, right, pair):
    require(digest(left/"header.json.gz") == digest(right/"header.json.gz"), "different initial measurement")
    a,b = pair
    delta = {}
    for key in ("image","regions","motor","keys","sent","executed","synapses","spikes","movement"):
        changed = [i+1 for i,(x,y) in enumerate(zip(a,b)) if x[key] != y[key]]
        delta[key] = dict(first=changed[0] if changed else None, count=len(changed))
    if n := delta["image"]["first"]:
        frames = [view(d/"frames"/(r[n-1]["image"]+".png")) for d,r in zip((left,right), pair)]
        delta["first_image"] = pixel_delta(*frames)
    if n := delta["sent"]["first"]:
        frames = [view(d/"frames"/(r[n-1]["image"]+".png")) for d,r in zip((left,right), pair)]
        delta["first_choice_bbox"] = ImageChops.difference(*frames).getbbox()
    if left.name == "open-contents":
        frames = [view(d/"frames"/(r[1]["image"]+".png")) for d,r in zip((left,right), pair)]
        delta["second_image"] = pixel_delta(*frames)
    # Complete core and motor spike samples. A motor spike can still arrive
    # one window later and the winner can coincide despite differing counts.
    for name, lo, hi in (("core",4096,4608),("output",4608,4713)):
        for i in range(len(a)):
            spikes = []
            for folder in (left,right):
                with gzip.open(folder / f"windows/{i}.json.gz") as stream:
                    spikes.append({(t,cell) for t,cell in json.load(stream)["events"] if lo <= cell < hi})
            difference = spikes[0] ^ spikes[1]
            if difference:
                delta[name+"_first_time_cell"] = min(difference)
                break
    return delta


def crossed_replay(root, output, history):
    """Exploratory 2x2 replay. No circuit is attached to a guest or receives a condition name."""
    binary = (root/"observe").resolve()
    require(digest(binary) == "68da371494217a170b113e0461d72c5e6e8a9230550fc98c731160aa8917953f",
            "unknown F1 executable")
    runs = ARMS[2:]
    results = []
    require([r["executed"] for r in history[runs[0]][:3]] ==
            [r["executed"] for r in history[runs[1]][:3]], "requires matched feedback")
    with TemporaryDirectory(dir=output) as temp:
        for plastic in (True, False):
            for prefix in runs:
                for last in runs:
                    requests = [dict(CONFIG, plastic=plastic)]
                    for i, name in enumerate((prefix, prefix, last)):
                        row = history[name][i]
                        frame = (Path(temp)/f"{i}.ppm").resolve()
                        view(root/name/"frames"/(row["image"]+".png")).save(frame)
                        requests.append(dict(frame=str(frame), feedback=row["executed"]))
                    p = subprocess.run([binary], check=True, stdout=subprocess.PIPE, text=True,
                                       input="".join(json.dumps(q)+"\n" for q in requests))
                    header, *windows = map(json.loads, p.stdout.splitlines())
                    require(len(windows) == 3 and all(w["identical"] for w in windows), "replay length/twin")
                    if not plastic:
                        require(not any(w[k] for w in windows for k in
                                        ("increase","decrease","movement","growth","pruned","homeostasis")),
                                "frozen circuit changed")
                    pending, sent = [], []
                    for i, w in enumerate(windows):
                        counts, keys, transmitted, pending = decode(header["keys"], w["events"], w["end"], pending)
                        require(counts == w["motor"] and keys == w["keys"], "replay decoder")
                        if plastic and (i < 2 or prefix == last):
                            require(all(w[k] == history[prefix][i][k] for k in
                                        ("keys","motor","regions","increase","decrease","movement")),
                                    "original replay mismatch")
                        sent.append(transmitted)
                    results.append(dict(plastic=plastic, first_two=prefix, third=last, sent=sent,
                                        motor=[w["motor"] for w in windows]))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("arms", nargs="*")
    parser.add_argument("--replay", action="store_true", help="run the fingerprinted local F1 model offline")
    args = parser.parse_args()
    output = args.archive/"auswertung"
    output.mkdir(exist_ok=True, mode=0o700)
    history, results = {}, {}
    for name in args.arms or ARMS:
        require(name in ARMS, "unknown F1 arm")
        result, history[name] = audit(args.archive/name, output)
        results[name] = result
        (output/(name+".json")).write_text(json.dumps(result, indent=2)+"\n")
        print(name, result["totals"], "camera frames", result["camera"]["frames"], flush=True)
    if set(results) == set(ARMS):
        require(len({json.loads((args.archive/n/"meta.json").read_text())["iso"] for n in ARMS}) == 1,
                "different guest images")
        require(len({digest(args.archive/n/"header.json.gz") for n in ARMS}) == 1, "initial networks")
        for stage in ("initial","destination"):
            require(len({r["stages"][stage] for r in results.values()}) == 1, "different setup: "+stage)
        for word in ("contents","location"):
            require(results["open-"+word]["stages"]["saved"] == results["closed-"+word]["stages"]["saved"],
                    "saved screen differs: "+word)
    for arm in ("closed","open"):
        names = [arm+"-"+word for word in ("contents","location")]
        if all(n in history for n in names):
            result = compare(*(args.archive/n for n in names), [history[n] for n in names])
            (output/(arm+".json")).write_text(json.dumps(result, indent=2)+"\n")
            print(arm, result)
    if args.replay:
        result = crossed_replay(args.archive, output, history)
        (output/"replay.json").write_text(json.dumps(result, indent=2)+"\n")
        for row in result:
            print(row["plastic"], row["first_two"], row["third"], row["sent"])
