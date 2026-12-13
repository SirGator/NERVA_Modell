//! Matched two-channel stimulation. Only presynaptic identities, times and
//! output spikes enter the network. Test answers never cross this interface.
use super::{Rate, Regulated, Result, STEP, id, native};
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, Polarity, SimTime, Synapse, SynapseId},
    learning::PlasticityRule,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

const SIDE: usize = 16;
const BASE: usize = SIDE * 4;
const GRID: usize = SIDE * SIDE;
type Plane = [[usize; SIDE]; 2];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Trial {
    bins: usize,
    planes: Vec<Plane>,
    joint: bool,
    rate: Rate,
    blocks: Vec<Vec<[usize; 2]>>,
    probes: Vec<usize>,
    audit: Vec<usize>,
}

impl Trial {
    fn width(&self) -> usize {
        self.bins * self.bins * self.planes.len()
    }
    fn axis(&self, layer: usize, side: usize) -> usize {
        (layer + usize::from(self.joint) * side) % 2
    }
    fn address(&self, cue: usize, layer: usize) -> usize {
        let coords = [cue / SIDE, cue % SIDE];
        let index = |s: usize| self.planes[layer][s][coords[self.axis(layer, s)]];
        (layer * self.bins + index(0)) * self.bins + index(1)
    }
    fn validate(&self) -> Result<()> {
        if !matches!(self.bins, 2 | 4 | 8 | 16)
            || !(1..=64).contains(&self.planes.len())
            || self.width() > GRID
            || !(1..=8).contains(&self.blocks.len())
            || !(1..=GRID).contains(&self.probes.len())
            || self.probes.iter().any(|&a| a >= GRID)
            || self
                .blocks
                .iter()
                .any(|b| b.len() > 1024 || b.iter().any(|&[a, y]| a >= GRID || y > 1))
            || self.audit.is_empty()
            || self.audit.len() > GRID
            || self.audit.iter().any(|i| *i >= self.probes.len())
            || !matches!(self.rate, Rate::Native | Rate::Adaptive)
        {
            return Err("unsupported circuit, rate or stimulus".into());
        }
        let b = self.bins;
        for (i, p) in self.planes.iter().enumerate() {
            if p.iter().flatten().any(|&v| v >= b) {
                return Err("invalid cluster".into());
            }
            let mut visits = vec![0; b * b];
            for x in 0..GRID {
                visits[self.address(x, i) % (b * b)] += 1;
            }
            if visits.iter().any(|&n| n != GRID / (b * b)) {
                return Err("unbalanced partition".into());
            }
        }
        Ok(())
    }

    fn network(&self) -> Result<Network> {
        let mut net = Network::new();
        let m = self.width();
        let out = BASE + m;
        for i in 0..out + 2 {
            let config = NeuronConfig {
                threshold: if i < out { 1. } else { 96. },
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
                config,
                SimTime::ZERO,
            )?)?;
        }
        for i in 0..m {
            for j in 0..2 {
                net.add_synapse(Synapse::new(
                    SynapseId((2 * i + j) as u64),
                    id(BASE + i),
                    id(out + j),
                    Weight::new(0.5)?,
                    10,
                    true,
                )?)?;
            }
        }
        let mut next = 2 * m;
        let b = self.bins;
        for (i, p) in self.planes.iter().enumerate() {
            for (s, mapping) in p.iter().enumerate() {
                let wires = (2 * s + self.axis(i, s)) * SIDE;
                for (value, &cluster) in mapping.iter().enumerate() {
                    for other in 0..b {
                        let j = if s == 0 {
                            cluster * b + other
                        } else {
                            other * b + cluster
                        };
                        net.add_synapse(Synapse::new(
                            SynapseId(next as u64),
                            id(wires + value),
                            id(BASE + i * b * b + j),
                            Weight::new(0.6)?,
                            10,
                            false,
                        )?)?;
                        next += 1;
                    }
                }
            }
        }
        if next != m * (2 + 32 / b) || next != net.synapses().len() {
            return Err("unexpected contact count".into());
        }
        Ok(net)
    }
    fn run<R: PlasticityRule + Clone>(&self, rule: R) -> Result<Value> {
        let mut sim = Simulation::new(self.network()?, rule, RuntimeConfig::default(), 1024.)?;
        let out = BASE + self.width();
        let mut seen = 0_u64;
        let mut report = Vec::new();
        for block in &self.blocks {
            for &[cue, post] in block {
                seen += 1;
                let t = seen * STEP;
                sim.schedule_external_input(SimTime(t - 1000), id(out + 1 - post), 102.)?;
                present(&mut sim, t, cue)?;
                sim.schedule_external_input(SimTime(t + 1000), id(out + post), 102.)?;
                sim.run_until(SimTime(t + 1000))?;
            }
            let count = |i| sim.network().neuron(id(i)).unwrap().spike_count();
            if (0..BASE).map(count).sum::<u64>() != 4 * seen
                || (BASE..out).map(count).sum::<u64>() != self.planes.len() as u64 * seen
                || count(out) != seen
                || count(out + 1) != seen
            {
                return Err("unequal activity".into());
            }
            let weights = (0..self.width() * 2)
                .map(|i| {
                    sim.network()
                        .synapse(SynapseId(i as u64))
                        .unwrap()
                        .weight()
                        .get()
                })
                .collect::<Vec<_>>();
            if weights.iter().any(|w| !(0.0..=1.0).contains(w)) {
                return Err("out of range weight".into());
            }
            // Sum f32 weights in f64. The exact same arrivals are sampled
            // independently in diagnostic copies with learning frozen.
            let mut volts = Vec::new();
            for &cue in &self.probes {
                let mut v = [0_f64; 2];
                for i in 0..self.planes.len() {
                    let k = 2 * self.address(cue, i);
                    v[0] += f64::from(weights[k]);
                    v[1] += f64::from(weights[k + 1]);
                }
                volts.push(v);
            }
            let mut error = 0_f64;
            let mut disagreements = 0;
            let mut native = Vec::new();
            // At 50 ms the residual potential from a previous probe with
            // tau 300 us is below the smallest positive f32. Reuse a frozen
            // copy and cross-check previously isolated measurements.
            let mut copy = sim.diagnostic_fork()?;
            copy.freeze_learning();
            for (p, &pos) in self.audit.iter().enumerate() {
                let t = (seen + 1 + p as u64) * STEP;
                present(&mut copy, t, self.probes[pos])?;
                copy.run_until(SimTime(t))?;
                for i in 0..self.planes.len() {
                    let cell = id(BASE + self.address(self.probes[pos], i));
                    if copy.network().neuron(cell).unwrap().last_spike() != Some(SimTime(t - 10)) {
                        return Err("unexpected active set".into());
                    }
                }
                let mut pair = [0_f32; 2];
                for (j, v) in pair.iter_mut().enumerate() {
                    let cell = copy.network().neuron(id(out + j)).unwrap();
                    *v = cell.membrane_potential();
                    if !v.is_finite() || cell.spike_count() != seen {
                        return Err("invalid frozen probe".into());
                    }
                    error = error.max((f64::from(*v) - volts[pos][j]).abs());
                }
                disagreements +=
                    usize::from((pair[1] > pair[0]) != (volts[pos][1] > volts[pos][0]));
                native.push(pair);
            }
            if error > 0.0001 {
                return Err(format!("voltage mismatch {error}").into());
            }
            report.push(json!({"seen":seen,"volts":volts,"weights":weights,
                        "native":native,"error":error,"disagreements":disagreements}));
        }
        Ok(
            json!({"neurons":out+2,"plastic":self.width()*2,"active":self.planes.len(),
            "contacts":sim.network().synapses().len(),"states":report}),
        )
    }
}

fn present<R: PlasticityRule>(sim: &mut Simulation<R>, t: u64, cue: usize) -> Result<()> {
    for (j, x) in [cue / SIDE, cue % SIDE, cue / SIDE, cue % SIDE]
        .into_iter()
        .enumerate()
    {
        sim.schedule_external_input(SimTime(t - 20), id(j * SIDE + x), 1.2)?;
    }
    Ok(())
}

fn request(line: &str) -> Result<Value> {
    let trial: Trial = serde_json::from_str(line)?;
    trial.validate()?;
    if trial.rate == Rate::Native {
        trial.run(native())
    } else {
        trial.run(Regulated::new(trial.rate, trial.width() * 2))
    }
}

pub(crate) fn run() -> Result<()> {
    let mut output = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        serde_json::to_writer(&mut output, &request(&line?)?)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn example() -> Trial {
        let map = std::array::from_fn(|i| i / 4);
        Trial {
            bins: 4,
            planes: vec![[map, map]],
            joint: true,
            rate: Rate::Native,
            blocks: vec![vec![[0, 1], [255, 0]]],
            probes: vec![0, 255, 1],
            audit: vec![0, 1, 2],
        }
    }

    #[test]
    fn each_sensor_reaches_the_expected_branch() {
        let task = example();
        task.validate().unwrap();
        assert_eq!(task.address(0, 0), 0);
        assert_eq!(task.address(255, 0), 15);
        assert_eq!(task.address(1, 0), 0);
        let out = task.run(native()).unwrap();
        let v = out["states"][0]["native"].as_array().unwrap();
        assert_eq!(v[0], v[2]);
        assert!(v[0][1].as_f64().unwrap() > v[0][0].as_f64().unwrap());
        assert!(v[1][1].as_f64().unwrap() < v[1][0].as_f64().unwrap());
    }

    #[test]
    fn reject_unreachable_groups_and_invalid_probe() {
        let mut t = example();
        t.joint = false;
        assert!(t.validate().is_err());
        t.planes[0][1] = std::array::from_fn(|i| i % 4);
        t.validate().unwrap();
        t.audit = vec![3];
        assert!(t.validate().is_err());
    }

    #[test]
    fn frozen_currents_match_single_forks_in_either_order() {
        let mut t = example();
        let run = |x: &Trial| {
            x.run(Regulated::new(Rate::Adaptive, 2 * x.width()))
                .unwrap()
        };
        t.audit = vec![1, 0, 2, 2, 0];
        let whole = run(&t);
        for (i, p) in t.audit.clone().into_iter().enumerate() {
            t.audit = vec![p];
            let single = run(&t);
            assert_eq!(
                whole["states"][0]["native"][i],
                single["states"][0]["native"][0]
            );
            assert_eq!(
                whole["states"][0]["weights"],
                single["states"][0]["weights"]
            );
        }
    }
}
