//! LR-0079. The host fixes the time of insertion and the temporary
//! threshold. Neither intervention observes task responses.
#[path = "aesm/graph.rs"]
mod graph;
#[allow(dead_code)]
#[path = "aesm_paths/protocol.rs"]
mod protocol;

use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{GeometryUpdate, ObservationEvent, Simulation},
};
use protocol::{FRAME, N, stimuli};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    ports: Vec<u64>,
    anchors: Vec<u64>,
    birth: Option<u64>,
    threshold: f32,
    duration: u64,
    learning: bool,
}

fn build(seed: u64) -> Result<Tissue> {
    let c = LearningConfig {
        enabled: true,
        a_plus: 0.005,
        a_minus: 0.0056,
        tau_plus_us: 2000.,
        tau_minus_us: 2000.,
        stdp_window_us: 3500,
        max_weight: 1.5,
        ..Default::default()
    };
    Ok(GraphBuilder::new(
        graph::build(N as usize, seed, true)?,
        PairStdp::try_from_config(&c)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?)
}

/// Each cohort receives the same anatomy for a given initial seed.
/// Only geometry, founder identities and excitatory polarity enter.
fn insert(
    sim: &mut Tissue,
    at: SimTime,
    anchors: &[u64],
    threshold: f32,
) -> Result<Vec<SynapseId>> {
    let mut update = GeometryUpdate::default();
    let mut outputs = vec![];
    let net = sim.network();
    let start = net.synapse_ids().map(|k| k.0).max().ok_or("empty graph")? + 1;
    for (j, &anchor) in anchors.iter().enumerate() {
        let n = net.neuron(NeuronId(anchor)).ok_or("unknown founder")?;
        let site = n.position();
        let p = Position3D::new(site.x + 0.03, site.y, site.z);
        let id = NeuronId(N + j as u64);
        let mut cell = Neuron::new(id, p, Polarity::Excitatory, None, *n.params(), at)?;
        cell.set_threshold(threshold)?;
        update.neurons.push(cell);

        let mut near: Vec<_> = net.neurons().collect();
        near.sort_unstable_by_key(|v| (v.position().distance_to(p).to_bits(), v.id()));
        let sources: Vec<_> = near
            .iter()
            .filter(|v| v.polarity() == Polarity::Excitatory)
            .map(|v| v.id())
            .take(4)
            .collect();
        let targets: Vec<_> = near
            .iter()
            .map(|v| v.id())
            .filter(|k| !sources.contains(k))
            .take(3)
            .collect();
        if sources.len() != 4 || targets.len() != 3 {
            return Err("insufficient neighborhood".into());
        }
        for (pre, post) in sources
            .into_iter()
            .map(|i| (i, id))
            .chain(targets.into_iter().map(|i| (id, i)))
        {
            let k = SynapseId(start + update.synapses.len() as u64);
            update
                .synapses
                .push(Synapse::new(k, pre, post, Weight::new(0.4)?, 1000, true)?);
            if pre == id {
                outputs.push(k);
            }
        }
    }
    sim.apply_geometry(at, update)?;
    Ok(outputs)
}

fn mature(sim: &mut Tissue, at: SimTime) -> Result<()> {
    // A completely silent interval may not have advanced the event clock.
    sim.apply_geometry(at, GeometryUpdate::default())?;
    for id in N..N + 16 {
        sim.update_neuron(NeuronId(id), |n| n.set_threshold(1.))?;
    }
    Ok(())
}

fn drive(sim: &mut Tissue, ports: &[u64], t: u64, reverse: bool, background: bool) -> Result<()> {
    for (time, id, x) in stimuli(ports, t, reverse, 2000) {
        sim.schedule_external_input(time, id, x)?;
    }
    if background {
        for id in 0..N {
            sim.schedule_external_input(SimTime(t + 4200), NeuronId(id), 0.2)?;
        }
    }
    Ok(())
}

/// Each trial starts from the same boundary. Ignore response measurements
/// during training. New emissions alone are suppressed in the cut branches.
fn probes(sim: &Tissue, t: u64, ports: &[u64], mute: &[SynapseId]) -> Result<Vec<Value>> {
    let mut trials = vec![];
    for (group, reverse) in [
        (&ports[..32], false),
        (&ports[..32], true),
        (&ports[32..], false),
        (&ports[32..], true),
        (&[][..], false),
    ] {
        let mut fork = sim.diagnostic_fork()?;
        fork.set_learning_enabled(false);
        fork.apply_geometry(
            SimTime(t),
            GeometryUpdate {
                enabled: mute.iter().map(|&id| (id, false)).collect(),
                ..Default::default()
            },
        )?;
        drive(&mut fork, group, t, reverse, false)?;
        fork.run_until(SimTime(t + FRAME))?;
        let mut fired = vec![];
        let mut flying = 0;
        for e in fork.drain_event_log().into_events() {
            match e {
                ObservationEvent::SpikeEmitted(s) => fired.push((s.neuron_id.0, s.time.0 - t)),
                ObservationEvent::SynapticArrival { synapse_id, .. }
                    if mute.contains(&synapse_id) =>
                {
                    flying += 1
                }
                _ => {}
            }
        }
        trials.push(json!({"fired":fired,"flying":flying}));
    }
    Ok(trials)
}

fn run(j: Job) -> Result<Value> {
    let unique = |v: &[u64], n| {
        v.len() == n
            && v.iter().copied().collect::<BTreeSet<_>>().len() == n
            && v.iter().all(|&id| id < N)
    };
    if !unique(&j.ports, 64)
        || !unique(&j.anchors, 16)
        || !matches!(j.birth, None | Some(12 | 20))
        || !matches!((j.threshold, j.duration), (1., 0) | (0.6 | 1.3, 2 | 8))
        || (j.birth.is_none() && j.duration != 0)
    {
        return Err("invalid maturation schedule".into());
    }
    let mut sim = build(j.seed)?;
    let start = graph::snapshot(sim.network());
    let mut before = vec![];
    let mut outputs = vec![];
    let mut train = vec![];
    let mut created = Value::Null;
    for time in 0..44 {
        let t = time * FRAME;
        if time == 12 {
            before = probes(&sim, t, &j.ports, &[])?;
            sim.set_learning_enabled(j.learning);
        }
        if j.birth == Some(time) {
            outputs = insert(&mut sim, SimTime(t), &j.anchors, j.threshold)?;
            created = graph::snapshot(sim.network());
        }
        if j.duration > 0 && j.birth.is_some_and(|birth| time == birth + j.duration) {
            mature(&mut sim, SimTime(t))?;
        }
        if time < 12 {
            drive(&mut sim, &j.ports[..32], t, !j.seed.is_multiple_of(2), true)?;
        } else if (20..36).contains(&time) {
            drive(&mut sim, &j.ports[32..], t, j.seed.is_multiple_of(2), true)?;
        }
        sim.run_until(SimTime(t + FRAME))?;
        let mut fired = vec![];
        let mut changes = 0;
        let mut arrivals = 0;
        for e in sim.drain_event_log().into_events() {
            match e {
                ObservationEvent::SpikeEmitted(s) => fired.push((s.neuron_id.0, s.time.0 - t)),
                ObservationEvent::WeightChanged { .. } => changes += 1,
                ObservationEvent::SynapticArrival { .. } => arrivals += 1,
                ObservationEvent::ExternalInput { target, .. } if target.0 >= N => {
                    return Err("externally driven child".into());
                }
                _ => {}
            }
        }
        let threshold = sim
            .network()
            .neuron(NeuronId(N))
            .map(Neuron::base_threshold);
        train.push(
            json!({"fired":fired,"changes":changes,"arrivals":arrivals,"threshold":threshold}),
        );
    }
    sim.validate_checkpoint()?;
    if sim.network().neurons().any(|n| n.base_threshold() != 1.) {
        return Err("incomplete maturation".into());
    }
    let intact = probes(&sim, 44 * FRAME, &j.ports, &[])?;
    let cut = probes(&sim, 44 * FRAME, &j.ports, &outputs)?;
    Ok(
        json!({"start":start,"created":created,"end":graph::snapshot(sim.network()),
        "outputs":outputs.iter().map(|k|k.0).collect::<Vec<_>>(),
        "train":train,"before":before,"intact":intact,"cut":cut}),
    )
}

fn main() -> Result<()> {
    let j = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(j)?)?;
    Ok(())
}

#[test]
fn insertion_is_stationary_and_maturation_changes_only_thresholds() -> Result<()> {
    let mut s = build(19)?;
    let init = graph::snapshot(s.network());
    let anchors: Vec<_> = (0..16).collect();
    let outputs = insert(&mut s, SimTime(FRAME), &anchors, 0.6)?;
    assert_eq!(outputs.len(), 48);
    assert_eq!(
        s.network().neuron(NeuronId(N)).unwrap().base_threshold(),
        0.6
    );
    let at_birth = graph::snapshot(s.network());
    mature(&mut s, SimTime(3 * FRAME))?;
    assert_eq!(
        s.network().neuron(NeuronId(N)).unwrap().base_threshold(),
        1.
    );
    assert_eq!(graph::snapshot(s.network()), at_birth);
    assert_eq!(
        &at_birth["sites"].as_array().unwrap()[..128],
        init["sites"].as_array().unwrap()
    );
    Ok(())
}
