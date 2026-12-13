//! Isolated fast association measured through native NERVA impulse arrivals.
//! Inputs are sensory channel sets, structured paths, or raw byte streams.
#[path = "fast_memory/allocation.rs"]
mod allocation;
#[path = "fast_memory/corroboration.rs"]
mod corroboration;
#[path = "fast_memory/evidence.rs"]
mod evidence;
#[path = "fast_memory/language.rs"]
mod language;
#[path = "fast_memory/passage.rs"]
mod passage;
#[path = "fast_memory/paths.rs"]
mod paths;
#[path = "fast_memory/plastic.rs"]
mod plastic;
#[path = "fast_memory/reading.rs"]
mod reading;
#[path = "fast_memory/relay.rs"]
mod relay;
#[path = "fast_memory/sequence.rs"]
mod sequence;

use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    learning::NoPlasticity,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Rule {
    Delta,
    Add,
    Frozen,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Episode {
    inputs: usize,
    #[serde(default)]
    pair_inputs: usize,
    effects: Vec<Vec<usize>>,
    rule: Rule,
    lessons: Vec<Lesson>,
    probes: Vec<Vec<usize>>,
}

// A fixed layer, independent of teacher actions and downstream weights.
// One neuron per unordered pair. One isolated arrival stays below threshold.
struct Coincidence {
    sim: Simulation<NoPlasticity>,
    base: usize,
    end: usize,
    time: u64,
}

impl Coincidence {
    fn new(base: usize, inputs: usize) -> Result<Self> {
        if !(2..=128).contains(&base) || base * (base + 1) / 2 > inputs {
            return Err("invalid pair layer dimensions".into());
        }
        let end = base * (base + 1) / 2;
        let mut net = Network::new();
        for i in 0..end {
            let p = NeuronConfig {
                resting_potential: 0.,
                reset_potential: 0.,
                threshold: if i < base { 1. } else { 1.5 },
                membrane_tau_us: 300.,
                refractory_period_us: 1000,
                ..Default::default()
            };
            net.add_neuron(Neuron::new(
                id(i),
                Position3D::ORIGIN,
                Polarity::Excitatory,
                None,
                p,
                SimTime::ZERO,
            )?)?;
        }
        let mut post = base;
        for a in 0..base {
            for b in a + 1..base {
                for (j, pre) in [a, b].into_iter().enumerate() {
                    net.add_synapse(Synapse::new(
                        SynapseId((2 * post + j) as u64),
                        id(pre),
                        id(post),
                        Weight::new(1.)?,
                        10,
                        false,
                    )?)?;
                }
                post += 1;
            }
        }
        Ok(Self {
            sim: Simulation::new(net, NoPlasticity, RuntimeConfig::default(), 1024.)?,
            base,
            end,
            time: 0,
        })
    }

    fn expand(&mut self, cue: &mut Vec<usize>) -> Result<()> {
        check(cue, self.base)?;
        self.time += 50_000;
        for &i in cue.iter() {
            self.sim
                .schedule_external_input(SimTime(self.time), id(i), 1.2)?;
        }
        let at = SimTime(self.time + 10);
        self.sim.run_until(at)?;
        cue.extend(
            (self.base..self.end)
                .filter(|&i| self.sim.network().neuron(id(i)).unwrap().last_spike() == Some(at)),
        );
        Ok(())
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Lesson {
    cue: Vec<usize>,
    effect: Vec<usize>,
}

fn check(cells: &[usize], n: usize) -> Result<()> {
    if cells.is_empty()
        || cells.last().is_some_and(|&i| i >= n)
        || cells.windows(2).any(|p| p[0] >= p[1])
    {
        return Err("expected a nonempty sorted set of distinct sensory channels".into());
    }
    Ok(())
}

fn choose(scores: &[f32]) -> Option<usize> {
    let peak = scores.iter().copied().fold(f32::NEG_INFINITY, f32::max);
    // At large drives a few rounding units can exceed an absolute micro-unit.
    let tolerance = 1e-6 * peak.abs().max(1.0);
    let mut winners = scores
        .iter()
        .enumerate()
        .filter_map(|(i, &s)| (peak - s <= tolerance && peak > 1e-6).then_some(i));
    winners.next().filter(|_| winners.next().is_none())
}

fn id(n: usize) -> NeuronId {
    NeuronId(n as u64)
}

// Two presynaptic neurons per channel. Dale's signs never change.
struct Circuit {
    sim: Simulation<NoPlasticity>,
    inputs: usize,
    ports: usize,
    time: u64,
}

impl Circuit {
    fn new(inputs: usize, ports: usize) -> Result<Self> {
        if inputs == 0 || !(2..=256).contains(&ports) || inputs > 131072 / ports {
            return Err("unsupported circuit size".into());
        }
        let mut net = Network::new();
        for i in 0..2 * inputs + ports {
            let motor = i >= 2 * inputs;
            let sign = if !motor && i % 2 == 1 {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            };
            let params = NeuronConfig {
                resting_potential: 0.,
                reset_potential: 0.,
                threshold: if motor { 1e7 } else { 1. },
                membrane_tau_us: 300.,
                refractory_period_us: 1000,
                ..Default::default()
            };
            net.add_neuron(Neuron::new(
                id(i),
                Position3D::ORIGIN,
                sign,
                None,
                params,
                SimTime::ZERO,
            )?)?;
        }
        for pre in 0..2 * inputs {
            for j in 0..ports {
                net.add_synapse(Synapse::new(
                    SynapseId((pre * ports + j) as u64),
                    id(pre),
                    id(2 * inputs + j),
                    Weight::ZERO,
                    10,
                    false,
                )?)?;
            }
        }
        Ok(Self {
            sim: Simulation::new(net, NoPlasticity, RuntimeConfig::default(), 1024.)?,
            inputs,
            ports,
            time: 0,
        })
    }

    fn measure(&mut self, cue: &[usize]) -> Result<Vec<f32>> {
        check(cue, self.inputs)?;
        // A 50 ms interval at tau=300 us makes prior voltages vanish in f32.
        self.time += 50_000;
        for &i in cue {
            for pre in [2 * i, 2 * i + 1] {
                self.sim
                    .schedule_external_input(SimTime(self.time), id(pre), 1.2)?;
            }
        }
        let sample = SimTime(self.time + 10);
        self.sim.run_until(sample)?;
        let mut result = Vec::new();
        for j in 0..self.ports {
            let mut cell = self
                .sim
                .network()
                .neuron(id(2 * self.inputs + j))
                .unwrap()
                .clone();
            cell.advance_to(sample)?;
            result.push(cell.membrane_potential());
        }
        Ok(result)
    }

    fn weight(&self, rail: usize, port: usize) -> (SynapseId, f32) {
        let edge = SynapseId((rail * self.ports + port) as u64);
        (
            edge,
            self.sim.network().synapse(edge).unwrap().weight().get(),
        )
    }

    fn write(&mut self, cue: &[usize], port: usize, rule: Rule) -> Result<Vec<f32>> {
        if port >= self.ports {
            return Err("unknown port".into());
        }
        let old = self.measure(cue)?;
        if rule == Rule::Frozen {
            return Ok(old);
        }
        let mut edits = Vec::with_capacity(cue.len() * self.ports * 2);
        for (j, &v) in old.iter().enumerate() {
            let target = if j == port { 1.0 } else { 0.0 };
            let delta = (target - if rule == Rule::Delta { v } else { 0. }) / cue.len() as f32;
            for &i in cue {
                let (exc, positive) = self.weight(2 * i, j);
                let (inh, negative) = self.weight(2 * i + 1, j);
                let w = positive - negative + delta;
                edits.push((exc, Weight::new(w.max(0.))?));
                edits.push((inh, Weight::new((-w).max(0.))?));
            }
        }
        self.sim.set_synapse_weights(&edits)?;
        Ok(old)
    }
}

fn episode(mut ep: Episode) -> Result<Value> {
    let mut memory = Circuit::new(ep.inputs, ep.effects.len())?;
    if ep.lessons.len() > 4096 || ep.probes.len() > 16384 {
        return Err("episode too long".into());
    }
    for effect in &ep.effects {
        check(effect, ep.inputs)?;
    }
    if ep.pair_inputs != 0 {
        let mut layer = Coincidence::new(ep.pair_inputs, ep.inputs)?;
        for cue in ep
            .lessons
            .iter_mut()
            .map(|l| &mut l.cue)
            .chain(ep.probes.iter_mut())
        {
            layer.expand(cue)?;
        }
    }
    let mut training = Vec::new();
    for lesson in &ep.lessons {
        check(&lesson.effect, ep.inputs)?;
        // Reidentify a demonstrated motor consequence solely by receptor overlap.
        let overlap: Vec<f32> = ep
            .effects
            .iter()
            .map(|e| {
                lesson
                    .effect
                    .iter()
                    .filter(|i| e.binary_search(i).is_ok())
                    .count() as f32
            })
            .collect();
        let port = choose(&overlap).ok_or("ambiguous effect")?;
        let old = memory.write(&lesson.cue, port, ep.rule)?;
        let new = memory.measure(&lesson.cue)?;
        training.push(json!({"overlap":overlap,"port":port,"before":old,"after":new}));
    }
    let mut probes = Vec::new();
    for cue in &ep.probes {
        let scores = memory.measure(cue)?;
        probes.push(json!({"scores":scores,"port":choose(&scores)}));
    }
    Ok(json!({"training":training, "probes":probes}))
}

#[derive(Deserialize)]
#[serde(untagged)]
enum Request {
    Visual(Episode),
    Path(paths::Request),
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if let [cmd] = args.as_slice()
        && cmd == "allocate"
    {
        return allocation::run();
    }
    if let [cmd] = args.as_slice()
        && cmd == "corroboration"
    {
        return corroboration::run();
    }
    if let [cmd] = args.as_slice()
        && cmd == "relay"
    {
        return relay::run();
    }
    if let [cmd] = args.as_slice()
        && cmd == "capacity"
    {
        return plastic::capacity::run();
    }
    if let [cmd] = args.as_slice()
        && cmd == "hierarchy"
    {
        return plastic::hierarchy::run();
    }
    if let [cmd] = args.as_slice()
        && cmd == "plastic"
    {
        return plastic::run();
    }
    if let [cmd] = args.as_slice()
        && cmd == "explore"
    {
        return plastic::focus::exploration::run();
    }
    if let [cmd] = args.as_slice()
        && matches!(cmd.as_str(), "look" | "glimpse")
    {
        return plastic::focus::run(cmd == "look");
    }
    if let [cmd] = args.as_slice()
        && cmd == "passage"
    {
        return passage::run();
    }
    if let [cmd] = args.as_slice()
        && matches!(cmd.as_str(), "evidence-fit" | "evidence-test")
    {
        return evidence::run(cmd == "evidence-fit");
    }
    if let [cmd, model] = args.as_slice()
        && cmd == "sequence"
    {
        return sequence::run(model);
    }
    if let [cmd] = args.as_slice()
        && matches!(cmd.as_str(), "read-learn" | "read-test")
    {
        return reading::run(cmd);
    }
    if !args.is_empty() {
        return language::run(&args);
    }
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let response = match serde_json::from_str(&line?)? {
            Request::Visual(ep) => episode(ep)?,
            Request::Path(task) => paths::evaluate(task)?,
        };
        serde_json::to_writer(&mut out, &response)?;
        writeln!(out)?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exclusive_binding_depends_on_both_spikes_in_the_same_volley() -> Result<()> {
        let mut layer = Coincidence::new(4, 10)?;
        for (mut cue, expected) in [
            (vec![0], vec![0]),
            (vec![1], vec![1]),
            (vec![0, 1], vec![0, 1, 4]),
            (vec![1, 2, 3], vec![1, 2, 3, 7, 8, 9]),
            (vec![1], vec![1]),
        ] {
            layer.expand(&mut cue)?;
            assert_eq!(cue, expected);
        }
        assert!(layer.expand(&mut vec![0, 0]).is_err());
        assert!(layer.expand(&mut vec![4]).is_err());
        assert!(Coincidence::new(4, 9).is_err());
        Ok(())
    }

    #[test]
    fn overlap_routes_a_negative_correction_to_the_inhibitory_rail() -> Result<()> {
        let mut c = Circuit::new(3, 2)?;
        assert_eq!(c.write(&[0], 0, Rule::Delta)?, [0., 0.]);
        assert_eq!(c.write(&[0, 1], 1, Rule::Delta)?, [1., 0.]);
        assert_eq!(c.measure(&[0, 1])?, [0., 1.]);
        assert_eq!(c.measure(&[0])?, [0.5, 0.5]);
        assert_eq!(c.measure(&[1])?, [-0.5, 0.5]);
        assert_eq!(c.weight(2, 0).1, 0.);
        assert_eq!(c.weight(3, 0).1, 0.5);
        assert_eq!(c.measure(&[2])?, [0., 0.]);
        assert_eq!(c.measure(&[0, 1])?, [0., 1.]);
        Ok(())
    }

    #[test]
    fn disjoint_edits_survive_and_modes_differ_on_conflict() -> Result<()> {
        for (rule, result) in [
            (Rule::Frozen, [0., 0.]),
            (Rule::Add, [1., 1.]),
            (Rule::Delta, [0., 1.]),
        ] {
            let mut c = Circuit::new(4, 2)?;
            c.write(&[0, 1], 0, rule)?;
            c.write(&[2, 3], 0, Rule::Delta)?;
            c.write(&[0, 1], 1, rule)?;
            assert_eq!(c.measure(&[0, 1])?, result);
            assert_eq!(c.measure(&[2, 3])?, [1., 0.]);
            assert_eq!(choose(&result), (rule == Rule::Delta).then_some(1));
        }
        Ok(())
    }

    #[test]
    fn malformed_channels_and_ambiguous_teaching_are_rejected() -> Result<()> {
        let mut c = Circuit::new(3, 2)?;
        for values in [&[][..], &[0, 0], &[2, 1], &[0, 3]] {
            assert!(c.measure(values).is_err());
        }
        assert!(c.write(&[0], 2, Rule::Delta).is_err());
        let mut doc = json!({"inputs": 3,"rule":"delta","effects":[[1],[2]],
          "lessons":[{"cue":[0],"effect":[1,2]}],"probes":[[0]]});
        assert!(episode(serde_json::from_value(doc.clone())?).is_err());
        doc["lessons"][0]["expected"] = json!(0);
        assert!(serde_json::from_value::<Request>(doc).is_err());
        Ok(())
    }

    #[test]
    fn tie_threshold_handles_large_additive_roundoff() {
        assert_eq!(choose(&[12., 11.999998]), None);
        assert_eq!(choose(&[11.999, 12.]), Some(1));
        assert_eq!(choose(&[-1., 0.]), None);
    }
}
