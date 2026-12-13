//! The same plastic system with or without simultaneous prior sensory events.
//! No target inputs or supervised activity in either internal pool.
use super::{Result, STEP, id, native};
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, Polarity, SimTime, Synapse, SynapseId},
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{RecruitmentMatch, RecruitmentPool, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

const FIRST: usize = 16;
const SECOND: usize = 48;
type Sim = Simulation<PairStdp>;
type Lesson = ([usize; 4], usize);

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Continuation {
    size: usize,
    available: usize,
    lessons: Vec<Lesson>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Task {
    window: u64,
    exposure: Vec<Vec<usize>>,
    lessons: [Vec<Lesson>; 2],
    probes: Vec<[usize; 4]>,
    #[serde(default)]
    review: Option<Vec<Lesson>>,
    #[serde(default)]
    continuation: Option<Continuation>,
}

fn tissue(window: u64, motor: usize, available: usize) -> Result<Sim> {
    let mut net = Network::new();
    for i in 0..motor + 6 {
        let cfg = NeuronConfig {
            threshold: if i >= motor { 32. } else { 1. },
            resting_potential: 0.,
            reset_potential: 0.,
            membrane_tau_us: 300.,
            refractory_period_us: 100,
            ..Default::default()
        };
        net.add_neuron(Neuron::new(
            id(i),
            Position3D::ORIGIN,
            Polarity::Excitatory,
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
    }
    let mut next = 0;
    let mut wire = |a, b, w, delay| -> Result<()> {
        net.add_synapse(Synapse::new(
            SynapseId(next),
            id(a),
            id(b),
            Weight::new(w)?,
            delay,
            true,
        )?)?;
        next += 1;
        Ok(())
    };
    for (pre, post) in [(0..FIRST, FIRST..SECOND), (FIRST..SECOND, SECOND..motor)] {
        for j in post {
            for i in pre.clone() {
                wire(i, j, 0., 10)?;
            }
        }
    }
    for i in FIRST..motor {
        let lower = i < SECOND;
        for head in [usize::from(!lower), 2] {
            for side in 0..2 {
                wire(
                    i,
                    motor + head * 2 + side,
                    0.5,
                    if lower { 20 + window } else { 10 },
                )?;
            }
        }
    }
    let mut pools = [FIRST..SECOND, SECOND..SECOND + available].map(|r| RecruitmentPool {
        members: r.map(id).collect(),
        minimum_sources: 2,
        match_rule: RecruitmentMatch::ContinualPoolCover,
    });
    // Higher rank wins a vacant-cell tie. Keep the original 128 addresses
    // first in line so all initial traces can be compared without relabeling.
    pools[1].members.rotate_left(128);
    let sim = Simulation::new(net, native(), RuntimeConfig::default(), 1024.)?;
    Ok(sim.with_recruitment_window(pools.to_vec(), window)?)
}

fn stimulate(sim: &mut Sim, t: u64, window: u64, keys: &[usize]) -> Result<()> {
    if keys.is_empty()
        || keys.len() > 4
        || keys
            .iter()
            .enumerate()
            .any(|(i, &a)| a >= 16 || keys[..i].contains(&a))
    {
        return Err("invalid sensory volley".into());
    }
    for &a in keys {
        sim.schedule_external_input(SimTime(t - 30 - 2 * window), id(a), 1.2)?;
    }
    Ok(())
}

fn teach(
    sim: &mut Sim,
    step: u64,
    window: u64,
    motor: usize,
    late: bool,
    lesson: &Lesson,
) -> Result<()> {
    let (keys, chosen) = lesson;
    if *chosen > 1 {
        return Err("invalid teacher".into());
    }
    let t = step * STEP;
    stimulate(sim, t, window, keys)?;
    for head in 0..3 {
        if late && head != 1 {
            continue;
        }
        let base = motor + head * 2;
        sim.schedule_external_input(SimTime(t - 1000), id(base + 1 - chosen), 36.)?;
        sim.schedule_external_input(SimTime(t + 1000), id(base + chosen), 36.)?;
    }
    sim.run_until(SimTime(t + 1000))?;
    Ok(())
}

fn inner(sim: &Sim, motor: usize) -> Vec<(u64, u64, f32)> {
    (0..16 * 32 + 32 * (motor - SECOND))
        .filter_map(|j| {
            let e = sim.network().synapse(SynapseId(j as u64)).unwrap();
            let w = e.weight().get();
            (w > 0.).then(|| (e.pre().0, e.post().0, w))
        })
        .collect()
}

fn probe(sim: &Sim, probes: &[[usize; 4]], steps: u64, window: u64, motor: usize) -> Result<Value> {
    let mut reader = sim.diagnostic_fork()?;
    reader.freeze_learning();
    let mut volts = Vec::new();
    let mut active = Vec::new();
    for (index, cue) in probes.iter().enumerate() {
        let t = (steps + 1 + index as u64) * STEP;
        stimulate(&mut reader, t, window, cue)?;
        reader.run_until(SimTime(t))?;
        let cells = (FIRST..motor)
            .filter(|&j| {
                let time = t - if j < SECOND { 20 + window } else { 10 };
                reader.network().neuron(id(j)).unwrap().last_spike() == Some(SimTime(time))
            })
            .collect::<Vec<_>>();
        let mut v = [0_f32; 6];
        for (i, p) in v.iter_mut().enumerate() {
            // With no incoming event the stored potential can still refer to
            // an earlier probe. Evaluate a copy at the actual readout time.
            let mut out = reader.network().neuron(id(motor + i)).unwrap().clone();
            out.advance_to(SimTime(t))?;
            *p = out.membrane_potential();
            if !p.is_finite()
                || out.spike_count() != sim.network().neuron(id(motor + i)).unwrap().spike_count()
            {
                return Err("unintended motor pulse".into());
            }
        }
        active.push(cells);
        volts.push(v);
    }
    if inner(&reader, motor) != inner(sim, motor) {
        return Err("probe changed features".into());
    }
    Ok(json!({"active":active,"volts":volts,"inner":inner(sim,motor)}))
}

fn execute(task: Task) -> Result<Value> {
    if task.window > 1
        || task.exposure.len() > 64
        || task.exposure.iter().any(|g| g.len() > 2)
        || task.lessons.iter().any(|s| s.len() > 128)
        || !(1..=256).contains(&task.probes.len())
    {
        return Err("bad task dimensions".into());
    }
    let (size, available) = if let Some(extra) = &task.continuation {
        if task.review.is_none()
            || !(128..=256).contains(&extra.size)
            || !(128..=extra.size).contains(&extra.available)
            || extra.lessons.len() != 128
        {
            return Err("invalid continuation".into());
        }
        (extra.size, extra.available)
    } else {
        (128, 128)
    };
    let motor = SECOND + size;
    let mut sim = tissue(task.window, motor, available)?;
    let contacts = sim.network().synapses().len();
    let mut clock = 0;
    for keys in &task.exposure {
        clock += 1;
        stimulate(&mut sim, clock * STEP, task.window, keys)?;
        sim.run_until(SimTime(clock * STEP + 1000))?;
    }
    let before = inner(&sim, motor);
    let mut states = Vec::new();
    let mut seen = 0_u64;
    for group in task.lessons {
        for lesson in group {
            clock += 1;
            seen += 1;
            teach(&mut sim, clock, task.window, motor, false, &lesson)?;
        }
        if (motor..motor + 6).any(|j| sim.network().neuron(id(j)).unwrap().spike_count() != seen) {
            return Err("unmatched teacher count".into());
        }
        states.push(probe(&sim, &task.probes, clock, task.window, motor)?);
    }
    let mut result = json!({"neurons":motor+6,"contacts":contacts,"before":before,"states":states});
    if let Some(revisions) = task.review {
        if revisions.len() > 256 || revisions.iter().any(|(_, b)| *b > 1) {
            return Err("unsupported review".into());
        }
        let mut trials = serde_json::Map::new();
        for (name, late, repeats) in [
            ("silent", true, 0),
            ("late", true, 1),
            ("all", false, 1),
            ("late3", true, 3),
            ("all3", false, 3),
        ] {
            // The stress test starts only from the single late correction.
            if task.continuation.is_some() && name != "late" {
                continue;
            }
            let mut s = sim.diagnostic_fork()?;
            let mut steps = clock;
            for _ in 0..repeats {
                for lesson in &revisions {
                    steps += 1;
                    teach(&mut s, steps, task.window, motor, late, lesson)?;
                }
            }
            for j in motor..motor + 6 {
                let expected = seen
                    + if !late || (j - motor) / 2 == 1 {
                        steps - clock
                    } else {
                        0
                    };
                if s.network().neuron(id(j)).unwrap().spike_count() != expected {
                    return Err("unexpected review pulse".into());
                }
            }
            // Same elapsed time for one or three passes. At least one second of silence.
            let stop = clock + 3 * revisions.len() as u64 + 1_000_000 / STEP;
            s.run_until(SimTime(stop * STEP + 1000))?;
            let record = probe(&s, &task.probes, stop, task.window, motor)?;
            trials.insert(name.into(), record);
            if let Some(extra) = &task.continuation {
                let mut later = Vec::new();
                let mut next = stop;
                for stage in extra.lessons.as_chunks::<64>().0 {
                    for lesson in stage {
                        next += 1;
                        teach(&mut s, next, task.window, motor, false, lesson)?;
                    }
                    for j in motor..motor + 6 {
                        let count = if (j - motor) / 2 == 1 {
                            steps - clock
                        } else {
                            0
                        };
                        if s.network().neuron(id(j)).unwrap().spike_count()
                            != seen + count + (next - stop)
                        {
                            return Err("unmatched continuation pulse".into());
                        }
                    }
                    later.push(probe(&s, &task.probes, next, task.window, motor)?);
                }
                result["continued"] = Value::Array(later);
            }
        }
        result["review"] = Value::Object(trials);
    }
    Ok(result)
}

pub(crate) fn run() -> Result<()> {
    let mut output = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let request = serde_json::from_str(&line?)?;
        serde_json::to_writer(&mut output, &execute(request)?)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn spare_contacts_are_silent_until_recruited() -> Result<()> {
        let task = |size, available| Task {
            window: 1,
            exposure: vec![vec![0, 5], vec![10, 15], vec![9, 15]],
            lessons: [vec![([0, 5, 10, 15], 0)], vec![]],
            probes: vec![[0, 5, 10, 15], [0, 5, 9, 15]],
            review: Some(vec![]),
            continuation: Some(Continuation {
                size,
                available,
                lessons: vec![([0, 5, 9, 15], 1); 128],
            }),
        };
        assert!(execute(task(256, 257)).is_err());
        let narrow = execute(task(128, 128))?;
        let wide = execute(task(256, 128))?;
        let open = execute(task(256, 256))?;
        assert_eq!(narrow["states"], open["states"]);
        assert_eq!(narrow["continued"], open["continued"]);
        assert_eq!(narrow["review"], wide["review"]);
        assert_eq!(narrow["continued"], wide["continued"]);
        assert_eq!(
            wide["continued"][1]["active"][1].as_array().unwrap().len(),
            3
        );
        assert_eq!(wide["contacts"], 9856);
        Ok(())
    }

    #[test]
    fn late_review_preserves_other_readouts_while_sensory_contacts_learn() -> Result<()> {
        let x = [0, 5, 10, 15];
        let result = execute(Task {
            window: 1,
            exposure: vec![vec![0, 5], vec![10, 15]],
            lessons: [vec![(x, 0)], vec![]],
            probes: vec![x],
            review: Some(vec![(x, 1)]),
            continuation: None,
        })?;
        let prior = &result["states"][1];
        let tested = &result["review"];
        assert_eq!(prior, &tested["silent"]);
        let after = &tested["late3"];
        // Sensory replay still strengthens the active inner contacts.
        // The absence of teacher pulses applies only to the other heads.
        assert_ne!(after["inner"], prior["inner"]);
        assert_eq!(after["active"], prior["active"]);
        assert_eq!(after["inner"], tested["all3"]["inner"]);
        for i in [0, 1, 4, 5] {
            assert_eq!(prior["volts"][0][i], after["volts"][0][i]);
        }
        assert!(after["volts"][0][3].as_f64().unwrap() > after["volts"][0][2].as_f64().unwrap());
        Ok(())
    }

    #[test]
    fn joint_needs_both_stages() -> Result<()> {
        let task = |exposure| Task {
            window: 1,
            exposure,
            lessons: [vec![([0, 5, 10, 15], 1)], vec![]],
            probes: vec![[0, 5, 10, 15], [0, 5, 10, 14]],
            review: None,
            continuation: None,
        };
        let mut no_window = task(vec![vec![0, 5], vec![10, 15]]);
        no_window.window = 0;
        let old = execute(no_window)?;
        assert_eq!(old["states"][0]["active"][0], json!([]));
        assert!(old["states"][0]["inner"].as_array().unwrap().len() > 6);
        let result = execute(task(vec![vec![0, 5], vec![10, 15]]))?;
        assert_eq!(result["before"].as_array().unwrap().len(), 4);
        let state = &result["states"][0];
        assert_eq!(state["active"][0].as_array().unwrap().len(), 3);
        assert!(state["volts"][0][3].as_f64().unwrap() > state["volts"][0][2].as_f64().unwrap());
        assert_eq!(state["volts"][1], json!([0., 0., 0., 0., 0., 0.]));
        let control = execute(task(vec![vec![0], vec![5], vec![10], vec![15]]))?;
        assert_eq!(control["before"], json!([]));
        assert_eq!(control["states"][0]["active"][0], json!([]));
        Ok(())
    }
}
