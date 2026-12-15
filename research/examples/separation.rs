//! LR-0079. Physical stimuli, local primitive settings and timed gates only.
//! The observer computes identities and discrimination after the process exits.
#[path = "aesm/graph.rs"]
mod graph;
use nerva::{
    config::{HomeostasisConfig, LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, Polarity, ShortTermConfig, SimTime},
    framework::{
        GraphBuilder,
        aesm::{
            Aesm, AesmConfig, Budget, Conduction, ContactCompetition, DevelopmentPlan, EntryWeight,
            Protection, Wiring, WiringGate,
        },
    },
    learning::{LocalHomeostasis, PairStdp},
    primitives::Weight,
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const FRAME: u64 = 32_000;

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Inhibition {
    Base,
    Lateral,
    Forward,
    Feedback,
    Random,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    n: usize,
    seed: u64,
    ports: Vec<u64>,
    inhibition: Inhibition,
    short_term: bool,
    random_order: Vec<usize>,
    rate: f32,
    protection: bool,
    lock_schedule: Option<Protection>,
    competition: bool,
    homeostasis_us: Option<u64>,
    refill: Option<u64>,
    wiring: Option<Wiring>,
    exchange: bool,
    entry: EntryWeight,
    delay: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Frame {
    probe: bool,
    gate: bool,
    drive: bool,
    pulses: Vec<(usize, u64)>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Session {
    setup: Settings,
    frames: Vec<Frame>,
}

// Choose once before simulation. All neurons keep the native polarity rule.
fn prepare(net: &mut Network, j: &Settings) -> Result<Value> {
    let ports: BTreeSet<_> = j.ports.iter().copied().map(NeuronId).collect();
    if ports.len() != 64 || j.ports.len() != 64 || ports.iter().any(|id| net.neuron(*id).is_none())
    {
        return Err("invalid or duplicate receptor".into());
    }
    let mut groups: [Vec<_>; 3] = Default::default();
    let mut inhibitory = vec![];
    for e in net.synapses() {
        if net.neuron(e.pre()).unwrap().polarity() != Polarity::Inhibitory {
            continue;
        }
        inhibitory.push(e.id());
        let target = match (ports.contains(&e.pre()), ports.contains(&e.post())) {
            (false, false) if graph::distance(net, e.pre(), e.post()) <= 0.9 => 0,
            (true, false) => 1,
            (false, true) => 2,
            _ => continue,
        };
        groups[target].push(e.id());
    }
    let selected = match j.inhibition {
        Inhibition::Base => vec![],
        Inhibition::Lateral => groups[0].clone(),
        Inhibition::Forward => groups[1].clone(),
        Inhibition::Feedback => groups[2].clone(),
        Inhibition::Random => {
            if j.random_order.len() != net.synapse_count()
                || j.random_order
                    .iter()
                    .copied()
                    .collect::<BTreeSet<_>>()
                    .into_iter()
                    .ne(0..net.synapse_count())
            {
                return Err("invalid permutation".into());
            }
            let mut ids = inhibitory.clone();
            ids.sort_by_key(|id| j.random_order[id.0 as usize]);
            ids.truncate(groups[0].len());
            ids
        }
    };
    for &id in &selected {
        let edge = net.synapse_mut(id).unwrap();
        edge.set_weight(Weight::new(0.84)?)?;
        if j.short_term {
            edge.set_short_term(Some(ShortTermConfig {
                utilization: 0.8,
                facilitation_increment: 0.1,
                recovery_tau_us: 20000.,
                facilitation_tau_us: 40000.,
            }))?;
        }
    }
    Ok(
        json!({"inhibitory":inhibitory.len(),"eligible":groups.map(|x|x.len()),
      "selected":selected.iter().map(|id|id.0).collect::<Vec<_>>()}),
    )
}

fn run(session: Session) -> Result<Value> {
    let j = session.setup;
    let mut net = graph::build(j.n, j.seed, true)?;
    let anatomy = prepare(&mut net, &j)?;
    let start = graph::snapshot(&net);
    let params = LearningConfig {
        enabled: true,
        a_plus: 0.005 * j.rate,
        a_minus: 0.0056 * j.rate,
        tau_plus_us: 2000.,
        tau_minus_us: 2000.,
        stdp_window_us: 3500,
        max_weight: 1.,
        ..Default::default()
    };
    let rule = PairStdp::try_from_config(&params)?;
    let mut sim = GraphBuilder::new(net, rule, RuntimeConfig::default(), 5.).build()?;
    if j.competition {
        let ids = sim.network().neuron_ids().collect::<Vec<_>>();
        sim = sim.with_incoming_competition(&ids)?;
    }
    if let Some(interval) = j.homeostasis_us {
        let home = HomeostasisConfig {
            enabled: true,
            update_interval_us: interval,
            intrinsic_adjustment_rate: 1.,
            min_intrinsic_current: -50.,
            max_intrinsic_current: 50.,
            ..Default::default()
        };
        home.validate()?;
        sim = sim.with_homeostasis(LocalHomeostasis::new(&home))?;
    }
    let cfg = AesmConfig {
        weight_plasticity: j.rate > 0.,
        budget: j.refill.map(|refill| Budget {
            refill,
            ..Default::default()
        }),
        wiring: j.wiring,
        conduction: j.delay.then(Conduction::default),
        protection: j.lock_schedule.or_else(|| {
            j.protection.then_some(Protection {
                lock: true,
                ..Default::default()
            })
        }),
        ..Default::default()
    };
    let mut tissue = Aesm::new(sim, cfg)?.with_development(DevelopmentPlan {
        competition: j.exchange.then_some(ContactCompetition::ClosestArrival),
        entry_weight: j.entry,
        ..Default::default()
    })?;
    let mut events = vec![];
    let mut at = 0;
    for frame in session.frames {
        if frame.probe && (frame.gate || frame.drive) {
            return Err("probe intervention".into());
        }
        let mut pulses = vec![];
        for (port, time) in frame.pulses {
            if !(1..=FRAME).contains(&time) {
                return Err("outside window".into());
            }
            pulses.push((
                SimTime(at + time),
                NeuronId(*j.ports.get(port).ok_or("unknown port")?),
                1.6,
            ));
        }
        let report = if frame.probe {
            tissue.probe(SimTime(at + FRAME), pulses, &[])?
        } else {
            for (time, id, v) in pulses {
                tissue.schedule_external_input(time, id, v)?;
            }
            if frame.drive {
                for id in 0..j.n {
                    tissue.schedule_external_input(SimTime(at + 4200), NeuronId(id as u64), 0.2)?;
                }
            }
            tissue.run_controlled_window(
                SimTime(at + FRAME),
                true,
                if frame.gate {
                    WiringGate::OPEN
                } else {
                    WiringGate::CLOSED
                },
            )?
        };
        let spikes = report
            .events
            .iter()
            .filter_map(|e| match e {
                ObservationEvent::SpikeEmitted(s) => Some((s.time.0 - at, s.neuron_id.0)),
                _ => None,
            })
            .collect::<Vec<_>>();
        let home = report
            .events
            .iter()
            .filter(|e| matches!(e, ObservationEvent::HomeostasisChanged { .. }))
            .count();
        events.push(
            json!({"at":at,"stats":report.stats,"spikes":spikes,"home":home,
                           "contacts":tissue.network().synapse_count()}),
        );
        if !frame.probe {
            at += FRAME;
        }
    }
    tissue.validate_checkpoint()?;
    let end = graph::snapshot(tissue.network());
    if start["sites"] != end["sites"] {
        return Err("stationary network changed sites".into());
    }
    Ok(json!({"start":start,"end":end,"anatomy":anatomy,"events":events,"sim_us":at}))
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}
