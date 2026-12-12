"""H171. Reconstruct the camera, local contact updates, optical and motor paths offline."""
from functools import lru_cache

import numpy as np
from observatory import sensory_audit
from .audit import require
from . import letter_optics, order_build, order_replay, phase_check
from . import pool_check as optical, repeat_lesson as course, tail_motor
from .learning_lag import coefficient
from .local_check import history
from .local_pattern import patterns
from .terminal_audit import PORTS


@lru_cache(maxsize=48)
def image(folder, raw, sensor):
    rgb = letter_optics.sensor(folder, dict(image=raw,sensor=sensor))
    grid = rgb.sum(2,dtype=np.int16)
    gray = sensory_audit.features(rgb,optical.SIDE)["gray"]
    return grid,gray,course.image(grid)


def nz(x):
    return int(np.count_nonzero(x))


def check(root, phase, run, rows, exe):
    """Also distinguish possible connections, nonzero coefficients and actual input."""
    arm,tick = run["arm"],run["tick"]
    learn = phase == "train" and arm != "frozen"
    old,new = root/run["old"],root/run["save"]
    (model,last,spikes),initial,motors,fan = order_replay.source(old,run["before"],tick)
    saved,final_grid,counts = history(new,tick+32*len(rows))
    spikes = spikes.copy()
    d,expected = order_replay.memory(old),order_replay.memory(new)
    require(d.n == (96 if phase == "train" or arm == "frozen" else 192)
            and expected.n == (96 if arm == "frozen" else 192)
            and np.array_equal(model.w,saved.w), "wrong learning interval")
    x = course.image(last)
    prev = run["previous"]
    masks = [set(np.flatnonzero(w)) for w in model.w]
    used = np.zeros_like(model.w,dtype=bool)
    effective = np.zeros_like(d.sxz,dtype=bool)
    hits = events = 0
    for r in rows:
        net = r["net"]
        require(prev == r["executed"], "previous motor feedback")
        grid,_,present = image(root/phase,r["image"],r["sensor"])
        active = patterns(last,grid)
        raw = [len(active)-16*len(mask.symmetric_difference(active)) for mask in masks]
        drive = [v-128*int(prev == [PORTS[p]]) for p,v in enumerate(raw)]
        fired = [p for p,v in enumerate(drive) if v >= 8]
        require(net["local"] == dict(active=active,drive=drive,fired=fired,coupled=True,
                contacts=sum(map(len,masks)),up=0,down=0,formed=0,removed=0), "pattern or inhibition")
        for p in fired:
            spikes[p] += 1
        z = np.array([len(mask.intersection(active)) for mask in masks],dtype=np.int64)
        used[:,active] |= model.w[:,active] > 0
        hits += int(z.sum())
        contributing = (coefficient(d) != 0) & (d.n*x != d.sx)
        effective |= contributing
        events += nz(contributing)
        obs = d.advance(x,z,learn)
        require(net["dendritic"] == obs, "excitatory count, local update or readout")
        motors,_,_ = course.passive_motor.step(motors,exe,r,obs["current"],True)
        prev,last,x = r["sent"],grid,present
    require(course.same(d,expected) and tail_motor.m.same_state(motors,tail_motor.header(new,run["after"])),
            "learned or motor endpoint")
    require(np.array_equal(final_grid,last) and prev == run["pending"] and counts == spikes, "local endpoint")
    final = optical.checkpoint(new,run["after"],order_build.MAGIC.encode(),tick+32*len(rows))
    trace = phase_check.sensory("poisson",rows,tick,initial,(*final,None),
                               lambda a,b:image(root/phase,a,b)[1],fan)
    return dict(observations=d.n, local_available=nz(model.w), local_used=nz(used), local_events=hits,
                slots=d.sxz.size, nonzero_final=nz(coefficient(d)), contributing=nz(effective),
                contributions=events, **trace)
