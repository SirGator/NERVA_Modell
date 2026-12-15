//! A single growing spiking graph. The host supplies camera bursts and
//! optional efference pulses. Scoring and trial identities stay outside.
use nerva::{
    NervousSystem, RegionConfig, SystemConfig,
    config::NeuronConfig,
    core::{NeuronId, Polarity, SimTime, SynapseId},
    development::Burst,
    math::Position3D,
    primitives::Weight,
    runtime::ObservationEvent,
    system::{DevelopmentField, GrowthSupply, RadialGrowthConfig},
};
use nerva_qemu::Result;
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::BTreeSet,
    io::{self, BufRead, Write},
    num::{NonZeroU8, NonZeroU16, NonZeroUsize},
};

const SIDE: usize = 8;
const PLANE: usize = SIDE * SIDE;
const CELLS: usize = SIDE * PLANE;
const DEGREE: usize = 16;
const INITIAL: u64 = (CELLS * DEGREE) as u64;
const WINDOW: u64 = 64_000;

#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Layout {
    Fixed,
    Open,
    Uniform,
    Left,
    Right,
    Local,
    Centered,
}

fn counts<'de, D: serde::Deserializer<'de>>(d: D) -> std::result::Result<Burst, D::Error> {
    let v = Value::deserialize(d)?;
    serde_json::from_value(v).map_err(serde::de::Error::custom)
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Start {
        seed: u64,
        layout: Layout,
        fast: bool,
    },
    Window {
        plastic: bool,
        #[serde(default, deserialize_with = "counts")]
        visual: Burst,
        #[serde(default)]
        motor: Option<u8>,
        #[serde(default)]
        noise: Vec<usize>,
    },
    Inspect,
    Extend,
    Topology,
    InterruptReturn,
    Cut {
        grown: bool,
        equal_mass: bool,
    },
}

fn build(seed: u64, layout: Layout, fast: bool) -> Result<NervousSystem> {
    let mut system = NervousSystem::new(SystemConfig {
        seed,
        fan_in: DEGREE,
        distance_decay_length: 20.,
        ..Default::default()
    })?
    .with_radial_growth(RadialGrowthConfig {
        min_distance: 0.,
        max_distance: 5.5,
        replacements_per_cell: 8,
        max_active_bins: 8,
    })?
    .with_growth_temporal_lead()
    .with_growth_coactivity_protection(NonZeroU16::new(1).unwrap(), NonZeroU8::new(4).unwrap())
    .with_growth_evidence_weight(0.5)?;
    if matches!(layout, Layout::Local | Layout::Centered) {
        let d = if matches!(layout, Layout::Local) {
            3.
        } else {
            0.
        };
        let centers = [
            [d, 0., 0.],
            [-d, 0., 0.],
            [0., d, 0.],
            [0., -d, 0.],
            [0., 0., d],
            [0., 0., -d],
        ];
        system =
            system.with_development_field(DevelopmentField::new(centers.map(|[x, y, z]| {
                GrowthSupply {
                    center: Position3D::new(x, y, z),
                    radius: if d == 0. { 10. } else { 6.4 },
                    capacity: 2,
                    refill_per_window: 1,
                }
            }))?)?;
    } else if !matches!(layout, Layout::Fixed | Layout::Open) {
        let offset = match layout {
            Layout::Left => -3.,
            Layout::Right => 3.,
            _ => 0.,
        };
        let supply = |x, rate| GrowthSupply {
            center: Position3D::new(x, 0., 0.),
            radius: 10.,
            capacity: 2 * rate,
            refill_per_window: rate,
        };
        system = system.with_development_field(DevelopmentField::new([
            supply(offset, 5),
            supply(-offset, 1),
        ])?)?;
    }
    let mut site = RegionConfig::new(CELLS);
    site.geometry.columns = SIDE;
    site.geometry.rows_per_layer = NonZeroUsize::new(SIDE);
    site.geometry.spacing = 1.;
    site.neurons.base = NeuronConfig {
        threshold: 1.,
        reset_potential: 0.,
        resting_potential: 0.,
        refractory_period_us: 6_000,
        membrane_tau_us: 4_000.,
        ..Default::default()
    };
    site.neurons.base.intrinsic.threshold_adaptation_gain = 0.08;
    site.neurons.base.intrinsic.threshold_adaptation_tau_us = 12_000.;
    site.synapses.weight = 0.36;
    site.regulation.inhibitory_gain = 1.5;
    let rate = if fast { 1. } else { 0.125 };
    site.plasticity.learning_rate = 0.025 * rate;
    site.plasticity.depression_rate = 0.028 * rate;
    site.plasticity.window_us = 3_500;
    site.plasticity.tau_us = 2_000.;
    site.plasticity.max_weight = 0.85;
    site.growth.length = 1.3;
    site.growth.adaptation = if matches!(layout, Layout::Fixed) {
        0.
    } else {
        1.
    };
    system.spawn_region(site)?;
    Ok(system)
}

// Fixed compressive electrodes for the existing visual transducer. Capping
// per-channel counts limits the leverage of long, uniform cursor edges.
fn receptors(input: &Burst) -> Vec<usize> {
    let mut drive = [0u64; 2 * PLANE];
    for (&address, &count) in input {
        let i = (address.wrapping_mul(0x9e3779b9) >> 25) as usize;
        drive[i] += u64::from(count.min(4));
    }
    let mut order: Vec<_> = (0..drive.len()).filter(|&i| drive[i] > 0).collect();
    order.sort_by_key(|&i| std::cmp::Reverse(drive[i]));
    order.into_iter().take(24).map(|i| i + PLANE).collect()
}

fn window(
    system: &mut NervousSystem,
    plastic: bool,
    input: Burst,
    motor: Option<u8>,
    noise: Vec<usize>,
) -> Result<Value> {
    if motor.is_some_and(|c| c >= 4) || noise.iter().any(|&i| i >= CELLS) {
        return Err("invalid electrode".into());
    }
    let start = system.completed_until().map_or(0, |t| t.0);
    system.set_learning_enabled(plastic);
    let visual = receptors(&input);
    for repeat in 0..3 {
        let t = start + 1_100 + repeat * 20_000;
        if let Some(channel) = motor {
            for i in (usize::from(channel)..PLANE).step_by(4) {
                system.schedule_external_input(SimTime(t), NeuronId(i as u64), 1.6)?;
            }
        }
        for &i in &noise {
            system.schedule_external_input(SimTime(t), NeuronId(i as u64), 1.6)?;
        }
        for &i in &visual {
            system.schedule_external_input(SimTime(t + 1_400), NeuronId(i as u64), 1.6)?;
        }
    }
    system.run_until(SimTime(start + WINDOW))?;
    let mut spikes = Vec::new();
    for event in system.drain_event_log().into_events() {
        if let ObservationEvent::SpikeEmitted(spike) = event {
            spikes.push((spike.time.0 - start, spike.neuron_id.0));
        }
    }
    Ok(json!({"electrodes":visual,"spikes":spikes}))
}

fn inspect(system: &NervousSystem) -> Value {
    let mut graph = Vec::new();
    let mut hash = 0xcbf29ce484222325u64;
    let mut fingerprint = |v: u64| hash = (hash ^ v).wrapping_mul(0x100000001b3);
    for cell in system.network().neurons() {
        let p = cell.position();
        for x in [p.x, p.y, p.z] {
            fingerprint(u64::from(x.to_bits()));
        }
        fingerprint(u64::from(cell.polarity() == Polarity::Excitatory));
    }
    for edge in system.network().synapses() {
        let row = [
            edge.id().0,
            edge.pre().0,
            edge.post().0,
            u64::from(edge.weight().get().to_bits()),
            u64::from(edge.is_enabled()),
        ];
        for v in row {
            fingerprint(v);
        }
        if edge.id().0 >= INITIAL {
            graph.push((
                edge.id().0,
                edge.pre().0,
                edge.post().0,
                edge.weight().get(),
            ));
        }
    }
    let field = system.development_field();
    let stocks: Vec<_> = field.into_iter().flat_map(|f| f.supplies()).map(|s| {
        json!({"remaining":s.remaining,"spent":s.spent,"refilled":s.refilled,"denied":s.denied})
    }).collect();
    json!({"digest":hash,"count":system.network().synapse_count(),"grown":graph,
           "stocks":stocks,"missed":field.map_or(0,|f| f.missed())})
}

// Match each surviving new contact to a distinct original excitatory one
// on the same target, greedily minimizing the difference in current weight.
fn cut(system: &mut NervousSystem, grown: bool, equal_mass: bool) -> Result<Value> {
    let net = system.network();
    let mut updates = Vec::new();
    let mut selected = Vec::<SynapseId>::new();
    let mut used = BTreeSet::new();
    let mut mass = 0.;
    let mut new: Vec<_> = net
        .synapses()
        .filter(|e| e.id().0 >= INITIAL && e.is_enabled())
        .collect();
    new.sort_unstable_by_key(|e| e.id());
    for edge in new {
        let Some(old) = net
            .incoming_synapses(edge.post())
            .unwrap()
            .filter(|s| {
                s.id().0 < INITIAL
                    && s.is_enabled()
                    && !used.contains(&s.id())
                    && net.neuron(s.pre()).unwrap().polarity() == Polarity::Excitatory
            })
            .min_by_key(|s| {
                (
                    (s.weight().get() - edge.weight().get()).abs().to_bits(),
                    s.id(),
                )
            })
        else {
            continue;
        };
        used.insert(old.id());
        let target = if grown { edge } else { old };
        selected.push(target.id());
        let w = target.weight().get();
        if equal_mass {
            let removed = edge.weight().get().min(old.weight().get());
            let retained = Weight::new(w - removed)?;
            updates.push((target.id(), retained));
            mass += f64::from(w) - f64::from(retained.get());
        } else {
            mass += f64::from(w);
        }
    }
    if equal_mass {
        system.set_synapse_weights(&updates)?;
    } else {
        system.disable_synapses_and_cancel_arrivals(&selected)?;
    }
    Ok(json!({"count":selected.len(),"mass":mass}))
}

// Appending a plane consumes no old contact. New cells are eligible
// sources of replacements under exactly the same rules as older cells.
fn extend(system: &mut NervousSystem) -> Result<Value> {
    if system.network().neuron_count() != CELLS {
        return Err("only one late plane is defined".into());
    }
    let mut site = system.regions()[0].config;
    site.population.size = PLANE;
    site.geometry.center.z = 4.5;
    system.spawn_region(site)?;
    topology(system)
}

fn returns(system: &NervousSystem) -> Vec<SynapseId> {
    system
        .network()
        .synapses()
        .filter(|e| e.is_enabled() && e.pre().0 >= CELLS as u64 && e.post().0 < CELLS as u64)
        .map(|e| e.id())
        .collect()
}

fn topology(system: &NervousSystem) -> Result<Value> {
    let net = system.network();
    net.validate_indices()?;
    let count = net.neuron_count();
    let mut reached = vec![false; count];
    let mut stack = vec![0usize];
    let mut feed = 0;
    let mut links = vec![Vec::new(); count];
    for edge in net.synapses().filter(|e| e.is_enabled()) {
        let (i, j) = (edge.pre().0 as usize, edge.post().0 as usize);
        links[i].push(j);
        links[j].push(i);
        feed += usize::from(i < CELLS && j >= CELLS);
    }
    while let Some(i) = stack.pop() {
        if !reached[i] {
            reached[i] = true;
            stack.extend(&links[i]);
        }
    }
    let stocks: Vec<_> = system
        .development_field()
        .into_iter()
        .flat_map(|f| f.supplies())
        .map(|s| (s.spent, s.remaining, s.refilled))
        .collect();
    Ok(json!({"cells":count,"connected":reached.iter().all(|&b| b),
              "feed":feed,"return":returns(system).len(), "stocks":stocks,
              "edges":net.synapse_count()}))
}

fn main() -> Result<()> {
    let mut tissue = None;
    for line in io::stdin().lock().lines() {
        let request = serde_json::from_str(&line?)?;
        let reply = match request {
            Request::Start { seed, layout, fast } => {
                let system = build(seed, layout, fast)?;
                let initial = inspect(&system);
                tissue = Some(system);
                initial
            }
            other => {
                let system = tissue.as_mut().ok_or("start a tissue first")?;
                match other {
                    Request::Window {
                        plastic,
                        visual,
                        motor,
                        noise,
                    } => window(system, plastic, visual, motor, noise)?,
                    Request::Extend => extend(system)?,
                    Request::Topology => topology(system)?,
                    Request::InterruptReturn => {
                        let ids = returns(system);
                        if !ids.is_empty() {
                            system.disable_synapses_and_cancel_arrivals(&ids)?;
                        }
                        topology(system)?
                    }
                    Request::Inspect | Request::Cut { .. }
                        if system.network().neuron_count() != CELLS =>
                    {
                        return Err("use topology after extension".into());
                    }
                    Request::Inspect => inspect(system),
                    Request::Cut { grown, equal_mass } => cut(system, grown, equal_mass)?,
                    Request::Start { .. } => unreachable!(),
                }
            }
        };
        println!("{reply}");
        io::stdout().flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn electrodes_accept_numeric_addresses_and_do_not_create_activity() {
        let w = r#"{"op":"window","plastic":true,"visual":{"1016":4}}"#;
        let Request::Window { visual, .. } = serde_json::from_str(w).unwrap() else {
            unreachable!()
        };
        let ids = receptors(&visual);
        assert_eq!(ids.len(), 1);
        assert!((PLANE..3 * PLANE).contains(&ids[0]));
        assert!(receptors(&Burst::new()).is_empty());
        assert!(
            serde_json::from_str::<Request>(r#"{"op":"window","plastic":true,"label":"i"}"#)
                .is_err()
        );
    }

    #[test]
    fn mirrored_supplies_leave_the_initial_graph_unchanged() -> Result<()> {
        let left = build(41, Layout::Left, false)?;
        let right = build(41, Layout::Right, false)?;
        assert_eq!(inspect(&left), inspect(&right));
        for n in left.network().neurons() {
            let x = n.position();
            let y = Position3D::new(-x.x, x.y, x.z);
            let a = left.development_field().unwrap().access(x)?;
            let b = right.development_field().unwrap().access(y)?;
            assert_eq!(a, b);
            assert!((a[0] + a[1] - 1.).abs() < 1e-12);
        }
        Ok(())
    }

    #[test]
    fn extension_has_no_forced_return_and_preserves_old_contacts() -> Result<()> {
        let mut tissue = build(5, Layout::Local, false)?;
        window(&mut tissue, true, Burst::new(), Some(0), vec![])?;
        let before = tissue.development_field().cloned();
        let old: Vec<_> = tissue
            .network()
            .synapses()
            .map(|s| (s.id(), s.pre(), s.post(), s.weight()))
            .collect();
        let state = extend(&mut tissue)?;
        assert_eq!(state["cells"], 576);
        assert_eq!(state["return"], 0);
        assert_eq!(state["connected"], true);
        assert_eq!(before.as_ref(), tissue.development_field());
        for (id, pre, post, w) in old {
            let s = tissue.network().synapse(id).unwrap();
            assert_eq!((s.pre(), s.post(), s.weight()), (pre, post, w));
        }
        assert!(extend(&mut tissue).is_err());
        Ok(())
    }
}
