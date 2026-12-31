//! Offline structural counterfactual on isolated copies of a frozen motor layer.
//! Replay original queued arrivals and clamp every presynaptic spike to the
//! frozen image replay. No diagnostic branch can drive the core or the desktop.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::{
    core::{
        EventKind, Network, NeuronId, NeuronRole, Polarity, SimTime, Spike, Synapse, SynapseId,
    },
    primitives::Weight,
    runtime::{ObservationEvent, plan_spike_propagation},
};
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{Model, WINDOW_US, weight_upper_bound};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    io,
    path::PathBuf,
};

#[derive(Deserialize)]
struct Plan {
    checkpoint: PathBuf,
    start: u64,
    inputs: Vec<protocol::Input>,
    expected: Vec<(Vec<usize>, usize)>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum Arm {
    Original,
    Boost,
    Matched,
    Growth,
    Split,
}
fn weights(arm: Arm, w: f32, birth: f32, limit: f32) -> (f32, f32) {
    match arm {
        Arm::Original => (w, 0.),
        Arm::Boost => ((w + birth).min(limit), 0.),
        Arm::Matched => (w, (limit - w).min(birth)),
        Arm::Growth => (w, birth),
        Arm::Split => (w / 2., w / 2.),
    }
}

// One extra source near the existing projection's core origin, selected
// before reading any image. Native core radius is measured at that origin.
// This is an explicit extension, not the native Core→Core formation rule.
fn projection(model: &Model, arm: Arm) -> Result<(Network, Value)> {
    let (radius, birth, delay) = model.diagnostic_formation_geometry();
    let graph = model.network();
    let mut copy = Network::new();
    let mut added = 0;
    let mut eligible = 0;
    let mut native = 0;
    let mut total = 0.;
    let mut sources = BTreeSet::new();
    let mut next = graph.synapses().map(|e| e.id().0).max().unwrap() + 1;
    for cell in graph
        .neurons()
        .filter(|n| matches!(n.role(), Some(NeuronRole::Motor | NeuronRole::Processing)))
    {
        copy.add_neuron(cell.clone())?;
    }
    let excitatory = || {
        model
            .processing_ids()
            .iter()
            .map(|&id| graph.neuron(id).unwrap())
            .filter(|n| n.polarity() == Polarity::Excitatory)
    };
    let mut n_motor = 0;
    for motor in graph
        .neurons()
        .filter(|n| n.role() == Some(NeuronRole::Motor))
    {
        n_motor += 1;
        let &[id] = graph.incoming_synapse_ids(motor.id()) else {
            return Err("expected one motor input".into());
        };
        let old = graph.synapse(id).unwrap();
        let source = graph.neuron(old.pre()).unwrap();
        if !old.is_enabled()
            || old.delay_us() != delay
            || !model.processing_ids().contains(&source.id())
            || source.polarity() != Polarity::Excitatory
            || old.short_term_config().is_some()
            || motor.intrinsic_current() > 0.
        {
            return Err("unsupported projection".into());
        }
        let mut old = old.clone();
        let w = old.weight().get();
        if motor.structural_drive() > 0.5 {
            eligible += 1;
            native += usize::from(excitatory().any(|n| {
                n.id() != source.id() && n.position().distance_to(motor.position()) <= radius
            }));
            let distance = |n: &nerva::core::Neuron| n.position().distance_to(source.position());
            if let Some(other) = excitatory()
                .filter(|n| n.id() != source.id() && distance(n) <= radius)
                .min_by(|a, b| {
                    distance(a)
                        .total_cmp(&distance(b))
                        .then(a.id().cmp(&b.id()))
                })
            {
                let (remain, new) = weights(arm, w, birth, weight_upper_bound(model.config()));
                old.set_weight_preserving_learning_residual(Weight::new(remain)?)?;
                if new > 0. {
                    copy.add_synapse(Synapse::new(
                        SynapseId(next),
                        other.id(),
                        motor.id(),
                        Weight::new(new)?,
                        delay,
                        false,
                    )?)?;
                    next += 1;
                    added += 1;
                    sources.insert(other.id());
                    total += f64::from(new);
                }
            }
        }
        total += f64::from(old.weight().get());
        copy.add_synapse(old)?;
    }
    if n_motor != 105 {
        return Err("expected 105 outputs".into());
    }
    Ok((
        copy,
        json!({"eligible":eligible,"within_target_radius":native,"added":added,"extra_sources":sources.len(),"mass":total,"birth":birth,"radius":radius,"delay":delay}),
    ))
}

type Arrivals = BTreeMap<(u64, NeuronId), f32>;
fn replay(
    graph: &mut Network,
    mut arrivals: Arrivals,
    spikes: &[Spike],
    decay: f32,
    end: u64,
    metrics: &mut Value,
    expected: Option<&Arrivals>,
) -> Result<Vec<(u64, NeuronId)>> {
    for &spike in spikes {
        for tx in plan_spike_propagation(graph, spike, decay)? {
            if tx.event.time.0 > end {
                continue;
            }
            if let EventKind::SynapticArrival {
                target, amplitude, ..
            } = tx.event.kind
            {
                *arrivals.entry((tx.event.time.0, target)).or_default() += amplitude;
            }
        }
    }
    if expected.is_some_and(|reference| reference != &arrivals) {
        return Err("frozen motor arrival times, targets or amplitudes differ".into());
    }
    metrics["target_time_batches"] = json!(arrivals.len());
    metrics["input_sum"] = json!(arrivals.values().copied().map(f64::from).sum::<f64>());
    let mut out = vec![];
    for ((t, id), x) in arrivals {
        if graph
            .neuron_mut(id)
            .unwrap()
            .integrate_input(SimTime(t), x)?
            .is_some()
        {
            out.push((t, id));
        }
    }
    Ok(out)
}

fn main() -> Result<()> {
    let Plan {
        checkpoint,
        start,
        inputs,
        expected,
    } = serde_json::from_reader(io::stdin().lock())?;
    let mut authentic = Model::load_checkpoint(&checkpoint)?;
    if authentic.next_observation_us() != start
        || inputs.is_empty()
        || inputs.len() != expected.len()
    {
        return Err("invalid replay".into());
    }
    let mut frozen = authentic.diagnostic_fork()?;
    frozen.freeze()?;
    let mut model = frozen.diagnostic_fork()?;
    let delay = model.diagnostic_formation_geometry().2;
    let motor: BTreeSet<_> = model
        .network()
        .neurons()
        .filter(|n| n.role() == Some(NeuronRole::Motor))
        .map(|n| n.id())
        .collect();
    let mut incoming = Arrivals::new();
    let mut spikes = vec![];
    let mut reference = vec![];
    for (input, (expected, core_count)) in inputs.iter().zip(expected) {
        let image = Frame::read_ppm(&input.frame)?;
        input.apply_feedback(&mut authentic, None)?;
        let live = authentic.step(&image)?;
        if authentic
            .config()
            .keyboard
            .keys()
            .iter()
            .map(|key| live.motor_counts[key.channel() as usize])
            .ne(expected)
            || live.core_events.len() != core_count
        {
            return Err("recorded output mismatch".into());
        }
        input.apply_feedback(&mut model, None)?;
        let step = model.step_observed(&image, WINDOW_US, |event| match *event {
            ObservationEvent::SynapticArrival {
                time,
                target,
                amplitude,
                ..
            } if motor.contains(&target) => {
                *incoming.entry((time.0, target)).or_default() += amplitude;
            }
            ObservationEvent::SpikeEmitted(s) if motor.contains(&s.neuron_id) => {
                reference.push((s.time.0, s.neuron_id))
            }
            _ => {}
        })?;
        spikes.extend(
            step.core_events
                .iter()
                .map(|&(n, t)| Spike::new(NeuronId(n), SimTime(t))),
        );
    }
    // Synapses added at the checkpoint cannot carry earlier emissions.
    // The original graph has one constant delay on all motor inputs.
    let pending: Arrivals = incoming
        .iter()
        .filter(|((t, _), _)| *t < start + delay)
        .map(|(&key, &x)| (key, x))
        .collect();
    reference.sort();
    let mut arms = json!({});
    let windows = inputs.len();
    let end = start + windows as u64 * WINDOW_US - 1;
    let counts = |events: &[(u64, NeuronId)]| {
        let mut out = vec![BTreeSet::new(); windows];
        for &(t, id) in events {
            out[((t - start) / WINDOW_US) as usize].insert(id);
        }
        out
    };
    let base = counts(&reference);
    for arm in [
        Arm::Original,
        Arm::Boost,
        Arm::Matched,
        Arm::Growth,
        Arm::Split,
    ] {
        let (mut graph, mut value) = projection(&frozen, arm)?;
        let events = replay(
            &mut graph,
            pending.clone(),
            &spikes,
            model.config().distance_decay_length(),
            end,
            &mut value,
            (arm == Arm::Original).then_some(&incoming),
        )?;
        if arm == Arm::Original && events != reference {
            return Err(format!(
                "frozen motor mismatch {} vs {}",
                events.len(),
                reference.len()
            )
            .into());
        }
        let cells = counts(&events);
        let pairs = || cells.iter().zip(&base);
        let mut frequency = BTreeMap::new();
        for &(_, id) in &events {
            *frequency.entry(id).or_insert(0usize) += 1;
        }
        value["top_cell_spikes"] = json!(frequency.values().max().copied().unwrap_or_default());
        value["spikes"] = json!(events.len());
        value["distinct_cells"] = json!(frequency.len());
        value["silent"] = json!(cells.iter().filter(|c| c.is_empty()).count());
        value["multi"] = json!(cells.iter().filter(|c| c.len() > 1).count());
        value["changed_sets"] = json!(pairs().filter(|(a, b)| a != b).count());
        value["lost"] = json!(
            pairs()
                .filter(|(a, b)| a.is_empty() && !b.is_empty())
                .count()
        );
        value["gained"] = json!(
            pairs()
                .filter(|(a, b)| !a.is_empty() && b.is_empty())
                .count()
        );
        arms[format!("{arm:?}")] = value;
    }
    println!(
        "{}",
        json!({"framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),"start":start,"windows":windows,"core_spikes":spikes.len(),"pending":pending.len(),"arms":arms})
    );
    Ok(())
}

#[test]
fn budget_controls() {
    for w in [0., 0.5, 1.9, 2.] {
        let (old, new) = weights(Arm::Matched, w, 0.25, 2.);
        assert_eq!(old + new, weights(Arm::Boost, w, 0.25, 2.).0);
        let (old, new) = weights(Arm::Split, w, 0.25, 2.);
        assert_eq!(old + new, w);
        assert_eq!(weights(Arm::Growth, w, 0.25, 2.), (w, 0.25));
    }
}
