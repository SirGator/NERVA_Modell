//! Two local counters per plastic edge. The native timing rule supplies
//! directions, with a separate frozen interface for collecting observations.
use super::{Result, id};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, Polarity, SimTime, Synapse, SynapseId},
    learning::{NoPlasticity, PairStdp, PlasticityRule},
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

type Reports = Vec<[usize; 2]>;
const STEP: u64 = 50_000;
const LIMIT: usize = 512;
const TEACH: f32 = 1024.;

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Memory {
    Ordinary,
    Counts,
    Reset,
    Halve,
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Fit {
        sources: usize,
        adaptive: bool,
        lessons: Vec<(Reports, usize)>,
    },
    Probe {
        weights: Vec<[f32; 2]>,
        reports: Vec<Reports>,
    },
    Conflict {
        measurements: Vec<[f32; 4]>,
    },
    Stream {
        memory: Memory,
        events: Vec<([usize; 4], Option<usize>)>,
    },
}

struct Trust {
    base: PairStdp,
    // Counters record local pair proposals, not labels, sources or rewards.
    counts: Vec<[u32; 2]>,
    old: Vec<f32>,
    memory: Memory,
    run: Vec<i8>,
    switches: usize,
}
impl Trust {
    fn new(size: usize, memory: Memory) -> Self {
        Self {
            base: PairStdp::new(&LearningConfig {
                a_plus: 0.22,
                a_minus: 0.22,
                stdp_window_us: 6000,
                tau_plus_us: 20_000.,
                tau_minus_us: 20_000.,
                min_weight: 0.,
                max_weight: 1.,
                ..Default::default()
            }),
            counts: vec![[0, 0]; size],
            old: Vec::new(),
            memory,
            run: vec![0; size],
            switches: 0,
        }
    }
    fn update(&mut self, edge: &mut Synapse, old: f32) {
        let proposed = edge.weight().get();
        if proposed == old {
            return;
        }
        let i = edge.id().0 as usize;
        let c = &mut self.counts[i];
        let side = usize::from(proposed > old);
        match self.memory {
            Memory::Reset => {
                let direction = if side == 1 { 1 } else { -1 };
                let step = &mut self.run[i];
                *step = if *step * direction > 0 {
                    (*step + direction).clamp(-3, 3)
                } else {
                    direction
                };
                if *step * direction == 3 && c[side] < c[1 - side] {
                    *c = [0, 0];
                    c[side] = 2;
                    self.switches += 1;
                }
            }
            Memory::Halve if c[0] + c[1] >= 16 => {
                c[0] /= 2;
                c[1] /= 2;
            }
            _ => {}
        }
        c[side] += 1;
        if self.memory != Memory::Ordinary {
            let next = (1 + c[1]) as f32 / (2 + c[0] + c[1]) as f32;
            edge.set_weight(Weight::new(next).expect("positive finite fraction"))
                .expect("nonnegative weight");
        }
    }
}
impl PlasticityRule for Trust {
    fn accepts(&self, edge: &Synapse, sign: Polarity) -> bool {
        self.base.accepts(edge, sign)
    }
    fn on_pre_arrival(&mut self, edge: &mut Synapse, post: &Neuron, time: SimTime) {
        let old = edge.weight().get();
        self.base.on_pre_arrival(edge, post, time);
        self.update(edge, old);
    }
    fn on_post_spike(&mut self, cell: &Neuron, incoming: &mut [Synapse], time: SimTime) {
        self.old.clear();
        self.old
            .extend(incoming.iter().map(|edge| edge.weight().get()));
        self.base.on_post_spike(cell, incoming, time);
        for (i, e) in incoming.iter_mut().enumerate() {
            self.update(e, self.old[i]);
        }
    }
}

fn add(net: &mut Network, i: usize, threshold: f32) -> Result<()> {
    let config = NeuronConfig {
        threshold,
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
    Ok(())
}

fn network(weights: &[[f32; 2]], plastic: bool) -> Result<Network> {
    let n = weights.len();
    if !(2..=2 * LIMIT).contains(&n) || !n.is_multiple_of(2) {
        return Err("invalid channels".into());
    }
    let mut net = Network::new();
    for i in 0..n + 2 {
        add(&mut net, i, if i < n { 1. } else { TEACH - 1. })?;
    }
    for (i, pair) in weights.iter().enumerate() {
        for (j, &w) in pair.iter().enumerate() {
            if !(0.0..=1.0).contains(&w) {
                return Err("invalid weight".into());
            }
            net.add_synapse(Synapse::new(
                SynapseId((2 * i + j) as u64),
                id(i),
                id(n + j),
                Weight::new(w)?,
                10,
                plastic,
            )?)?;
        }
    }
    Ok(net)
}

// All reports in one window arrive at the same instant. Repeated inputs
// are actually delivered. Only the refractory sensory cell may merge them.
fn present<R: PlasticityRule>(
    sim: &mut Simulation<R>,
    t: u64,
    n: usize,
    signals: &Reports,
) -> Result<usize> {
    if signals.is_empty() || signals.len() > LIMIT {
        return Err("invalid observation length".into());
    }
    let mut seen = vec![None; n / 2];
    let mut total = 0;
    for &[src, bit] in signals {
        if src >= n / 2 || bit > 1 {
            return Err("invalid channel".into());
        }
        if let Some(old) = seen[src] {
            if old != bit {
                return Err("contradictory observation at one origin".into());
            }
        } else {
            total += 1;
            seen[src] = Some(bit);
        }
        sim.schedule_external_input(SimTime(t - 10), id(2 * src + bit), 1.2)?;
    }
    Ok(total)
}

fn fit(sources: usize, adaptive: bool, lessons: &[(Reports, usize)]) -> Result<Value> {
    if !(1..=LIMIT).contains(&sources) || !(1..=20000).contains(&lessons.len()) {
        return Err("invalid training dimensions".into());
    }
    let n = 2 * sources;
    let mut sim = Simulation::new(
        network(&vec![[0.5; 2]; n], true)?,
        Trust::new(
            2 * n,
            if adaptive {
                Memory::Counts
            } else {
                Memory::Ordinary
            },
        ),
        RuntimeConfig::default(),
        1024.,
    )?;
    let mut total = 0;
    for (i, (signals, post)) in lessons.iter().enumerate() {
        if *post > 1 {
            return Err("non-binary event".into());
        }
        let t = (1 + i as u64) * STEP;
        sim.schedule_external_input(SimTime(t - 1000), id(n + 1 - post), TEACH)?;
        total += present(&mut sim, t, n, signals)?;
        sim.schedule_external_input(SimTime(t + 1000), id(n + post), TEACH)?;
        sim.run_until(SimTime(t + 1000))?;
    }
    let count = |i| sim.network().neuron(id(i)).unwrap().spike_count();
    if count(n) != lessons.len() as u64
        || count(n + 1) != count(n)
        || (0..n).map(count).sum::<u64>() != total as u64
    {
        return Err("inconsistent training activity".into());
    }
    let c = &sim.plasticity_rule().counts;
    let mut weights = Vec::new();
    for i in 0..n {
        if adaptive
            && (u64::from(c[2 * i][0] + c[2 * i][1]) != count(i)
                || c[2 * i] != [c[2 * i + 1][1], c[2 * i + 1][0]])
        {
            return Err("missing timing response".into());
        }
        let w = |j: usize| {
            sim.network()
                .synapse(SynapseId((2 * i + j) as u64))
                .unwrap()
                .weight()
                .get()
        };
        weights.push([w(0), w(1)]);
    }
    Ok(json!({"weights":weights,"pair_counts":c,"arrivals":total,"steps":lessons.len()}))
}

// Five independent subthreshold probes are observed before scheduling
// either teacher spike. The omitted sixth window still elapses on silence.
fn stream(memory: Memory, events: &[([usize; 4], Option<usize>)]) -> Result<Value> {
    if !(1..=4096).contains(&events.len()) {
        return Err("invalid length".into());
    }
    let mut sim = Simulation::new(
        network(&[[0.5; 2]; 8], true)?,
        Trust::new(16, memory),
        RuntimeConfig::default(),
        1024.,
    )?;
    let mut volts = Vec::new();
    let mut states = Vec::new();
    let mut windows = 0;
    let mut taught = 0;
    for (signals, feedback) in events {
        let r: Reports = signals.iter().enumerate().map(|(i, &s)| [i, s]).collect();
        let mut block = Vec::new();
        for cue in r.iter().map(|&x| vec![x]).chain(std::iter::once(r.clone())) {
            windows += 1;
            let t = windows * STEP;
            present(&mut sim, t, 8, &cue)?;
            sim.run_until(SimTime(t))?;
            let read = |j| sim.network().neuron(id(j)).unwrap().membrane_potential();
            block.push([read(8), read(9)]);
        }
        volts.push(block);
        windows += 1;
        if let Some(post) = *feedback {
            if post > 1 {
                return Err("invalid confirmation".into());
            }
            let t = windows * STEP;
            sim.schedule_external_input(SimTime(t - 1000), id(9 - post), TEACH)?;
            present(&mut sim, t, 8, &r)?;
            sim.schedule_external_input(SimTime(t + 1000), id(8 + post), TEACH)?;
            sim.run_until(SimTime(t + 1000))?;
            taught += 1;
        }
        let weights: [f32; 16] = std::array::from_fn(|i| {
            sim.network()
                .synapse(SynapseId(i as u64))
                .unwrap()
                .weight()
                .get()
        });
        states.push(weights);
    }
    let count = |i| sim.network().neuron(id(i)).unwrap().spike_count();
    if count(8) != taught
        || count(9) != taught
        || (0..8).map(count).sum::<u64>() != 8 * events.len() as u64 + 4 * taught
    {
        return Err("unplanned spikes".into());
    }
    Ok(json!({"volts":volts,"weights":states,"switches":sim.plasticity_rule().switches}))
}

fn probe(weights: &[[f32; 2]], reports: &[Reports]) -> Result<Value> {
    if !(1..=20000).contains(&reports.len()) {
        return Err("invalid queries".into());
    }
    let n = weights.len();
    let mut sim = Simulation::new(
        network(weights, false)?,
        NoPlasticity,
        RuntimeConfig::default(),
        1024.,
    )?;
    let mut rows = Vec::new();
    let mut total = 0;
    for (i, r) in reports.iter().enumerate() {
        let t = (1 + i as u64) * STEP;
        total += present(&mut sim, t, n, r)?;
        sim.run_until(SimTime(t))?;
        let get = |j| sim.network().neuron(id(j)).unwrap().membrane_potential();
        rows.push([get(n), get(n + 1)]);
    }
    let count = |i| sim.network().neuron(id(i)).unwrap().spike_count();
    if count(n) + count(n + 1) != 0 || (0..n).map(count).sum::<u64>() != total as u64 {
        return Err("inconsistent frozen activity".into());
    }
    Ok(json!({"volts":rows,"arrivals":total}))
}

fn conflict(measurements: &[[f32; 4]]) -> Result<Value> {
    if !(1..=8192).contains(&measurements.len()) {
        return Err("invalid trace length".into());
    }
    let mut net = Network::new();
    for i in 0..6 {
        add(&mut net, i, if i < 4 { 0.00001 } else { 1.5 })?;
    }
    for (i, j) in [4, 5, 5, 4].into_iter().enumerate() {
        net.add_synapse(Synapse::new(
            SynapseId(i as u64),
            id(i),
            id(j),
            Weight::new(1.)?,
            10,
            false,
        )?)?;
    }
    let mut sim = Simulation::new(net, NoPlasticity, RuntimeConfig::default(), 1024.)?;
    let mut ask = Vec::new();
    for (i, &[a, b, c, d]) in measurements.iter().enumerate() {
        if [a, b, c, d].iter().any(|x| !(0.0..=2.0).contains(x)) {
            return Err("invalid trace".into());
        }
        let t = (i as u64 + 1) * STEP;
        for (j, v) in [a - b, b - a, c - d, d - c].into_iter().enumerate() {
            sim.schedule_external_input(SimTime(t), id(j), v)?;
        }
        sim.run_until(SimTime(t + 10))?;
        ask.push(
            [4, 5].into_iter().any(|j| {
                sim.network().neuron(id(j)).unwrap().last_spike() == Some(SimTime(t + 10))
            }),
        );
    }
    Ok(json!(ask))
}

fn execute(r: Request) -> Result<Value> {
    match r {
        Request::Fit {
            sources,
            adaptive,
            lessons,
        } => fit(sources, adaptive, &lessons),
        Request::Probe { weights, reports } => probe(&weights, &reports),
        Request::Conflict { measurements } => conflict(&measurements),
        Request::Stream { memory, events } => stream(memory, &events),
    }
}

pub(super) fn run() -> Result<()> {
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let result = execute(serde_json::from_str(&line?)?)?;
        serde_json::to_writer(&mut out, &result)?;
        writeln!(out)?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_confirmation_can_affect_its_own_probe() -> Result<()> {
        let s = [0, 1, 1, 0];
        for memory in [
            Memory::Reset,
            Memory::Halve,
            Memory::Counts,
            Memory::Ordinary,
        ] {
            let a = stream(memory, &[(s, Some(0)), (s, None), (s, Some(0))])?;
            let b = stream(memory, &[(s, Some(0)), (s, None), (s, Some(1))])?;
            assert_eq!(a["volts"], b["volts"]);
            assert_eq!(a["weights"][0], a["weights"][1]);
            assert_ne!(a["weights"][2], b["weights"][2]);
        }
        Ok(())
    }

    #[test]
    fn three_opposing_events_do_not_reset_an_unrelated_channel() -> Result<()> {
        let mut events = vec![([0, 0, 0, 0], Some(0)); 16];
        events.extend([([0, 1, 1, 1], Some(1)); 3]);
        let a = stream(Memory::Reset, &events)?;
        assert_eq!(a["switches"], 2);
        assert_eq!(a["weights"][18][1], json!(0.8_f32));
        assert_eq!(a["weights"][15][4], a["weights"][18][4]);
        Ok(())
    }
    #[test]
    fn copies_have_one_spike_and_do_not_dilute_the_next_window() -> Result<()> {
        let a = vec![[1, 1], [0, 0]];
        let b = vec![[1, 1], [0, 0], [1, 1], [1, 1]];
        let w = [[0.2, 0.8], [0.5, 0.5], [0.5, 0.5], [0.8, 0.2]];
        let v = probe(&w, &[a.clone(), b.clone(), vec![[0, 0]]])?;
        assert_eq!(v["arrivals"], 5);
        assert_eq!(v["volts"][0], v["volts"][1]);
        assert_eq!(v["volts"][2], json!([0.2_f32, 0.8_f32]));
        assert_eq!(fit(2, true, &[(a, 0)])?, fit(2, true, &[(b, 0)])?);
        Ok(())
    }
    #[test]
    fn local_timing_proposals_recover_counts_in_either_order() -> Result<()> {
        let mut lessons = vec![
            (vec![[0, 1]], 1),
            (vec![[0, 1], [1, 1]], 1),
            (vec![[0, 1]], 0),
        ];
        let v = fit(2, true, &lessons)?;
        assert_eq!(v["arrivals"], 4);
        assert_eq!(v["weights"][0], json!([0.5, 0.5]));
        assert_eq!(v["weights"][1], json!([0.4_f32, 0.6_f32]));
        assert_eq!(v["pair_counts"][2], json!([2, 1]));
        lessons.reverse();
        assert_eq!(fit(2, true, &lessons)?, v);
        assert_ne!(fit(2, false, &lessons)?["weights"], v["weights"]);
        Ok(())
    }
    #[test]
    fn asks_for_only_opposed_non_silent_groups() -> Result<()> {
        let v = [
            [0.0, 0.1, 1.0, 0.0],
            [0.1, 0.0, 0.2, 0.4],
            [0.0, 0.0, 1.0, 0.0],
            [0.2, 0.0, 0.0, 0.0],
            [0.3, 0.3, 0.2, 0.0],
            [0.2, 0.0, 1.0, 0.0],
        ];
        assert_eq!(
            conflict(&v)?,
            json!([true, true, false, false, false, false])
        );
        Ok(())
    }
    #[test]
    fn invalid_channels_and_target_leakage_are_rejected() {
        assert!(probe(&[[0.5; 2]; 2], &[vec![[0, 1], [0, 0]]]).is_err());
        assert!(probe(&[[0.5; 2]; 2], &[vec![[1, 0]]]).is_err());
        assert!(probe(&[[0.5; 2]; 2], &[vec![]]).is_err());
        assert!(fit(1, true, &[(vec![[0, 0]], 2)]).is_err());
        assert!(
            serde_json::from_str::<Request>(
                r#"{"op":"probe","reports":[],"weights":[],"labels":[1]}"#
            )
            .is_err()
        );
    }
}
