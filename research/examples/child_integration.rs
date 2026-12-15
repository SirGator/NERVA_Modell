//! LR-0078. All interventions follow development and run on separate forks.
#[path = "aesm/graph.rs"]
mod graph;
#[allow(dead_code)]
#[path = "aesm_paths/protocol.rs"]
mod protocol;

use nerva::{
    core::{Network, NeuronId, Polarity, SimTime, SynapseId},
    framework::aesm::{
        Aesm, AesmConfig, BirthContacts, Budget, Conduction, DevelopmentPlan, EntryWeight, Growth,
        Wiring,
    },
    runtime::ObservationEvent,
};
use protocol::{FRAME, N, stimuli};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    ports: Vec<u64>,
    birth: BirthContacts,
    weight: f32,
    budget: Budget,
    wiring: bool,
}

fn probe(sys: &Aesm, ports: &[u64], muted: &[SynapseId]) -> Result<Value> {
    let t = sys.completed_until().ok_or("unfinished development")?.0;
    let mut trials = vec![];
    for reverse in [false, true] {
        let r = sys.probe(SimTime(t + FRAME), stimuli(ports, t, reverse, 2000), muted)?;
        let mut spikes = vec![];
        let mut flying = 0;
        for ev in r.events {
            match ev {
                ObservationEvent::SpikeEmitted(s) => spikes.push((s.neuron_id.0, s.time.0 - t)),
                ObservationEvent::SynapticArrival { synapse_id, .. }
                    if muted.contains(&synapse_id) =>
                {
                    flying += 1
                }
                _ => {}
            }
        }
        trials.push(json!({"spikes": spikes, "flying": flying}));
        if ports.is_empty() {
            break;
        }
    }
    Ok(json!({"mute": muted.iter().map(|id| id.0).collect::<Vec<_>>(), "trials": trials}))
}

/// Compare to founding sources of like sign feeding the same target.
/// Match only on the last eight *training* windows and physical variables.
fn controls(
    net: &Network,
    outputs: &[SynapseId],
    history: &BTreeMap<NeuronId, u8>,
) -> (Vec<SynapseId>, Vec<SynapseId>) {
    let mut selected = vec![];
    let mut controls = Vec::<SynapseId>::new();
    let activity = |id| history.get(&id).copied().unwrap_or(0);
    for &id in outputs {
        let edge = net.synapse(id).unwrap();
        let pre = edge.pre();
        let post = edge.post();
        let sign = net.neuron(pre).unwrap().polarity();
        let d = graph::distance(net, pre, post);
        let best = net
            .incoming_synapse_ids(post)
            .iter()
            .filter(|s| !controls.contains(s))
            .map(|&s| net.synapse(s).unwrap())
            .filter(|e| {
                e.is_enabled() && e.pre().0 < N && net.neuron(e.pre()).unwrap().polarity() == sign
            })
            .min_by_key(|e| {
                (
                    activity(pre).abs_diff(activity(e.pre())),
                    (d - graph::distance(net, e.pre(), post)).abs().to_bits(),
                    (e.weight().get() - edge.weight().get()).abs().to_bits(),
                    edge.delay_us().abs_diff(e.delay_us()),
                    e.id(),
                )
            });
        if let Some(other) = best {
            selected.push(id);
            controls.push(other.id());
        }
    }
    (selected, controls)
}

fn run(j: Job) -> Result<Value> {
    let cfg = AesmConfig {
        budget: Some(j.budget),
        wiring: j.wiring.then(Wiring::default),
        conduction: Some(Conduction::default()),
        growth: Some(Growth {
            weight: j.weight,
            ..Default::default()
        }),
        ..Default::default()
    };
    let plan = DevelopmentPlan {
        birth_contacts: Some(j.birth),
        entry_weight: EntryWeight::Full,
        ..Default::default()
    };
    let mut sys =
        protocol::build(j.seed, &j.ports, true, 1.5, cfg.clone())?.with_development(plan)?;
    let start = graph::snapshot(sys.network());
    let mut positions: BTreeMap<_, _> = sys
        .network()
        .neurons()
        .map(|n| (n.id(), n.position()))
        .collect();
    let mut births = BTreeMap::new();
    let mut starters = BTreeSet::new();
    let mut train = vec![];
    let mut spikes = vec![];
    let mut arrivals = vec![];
    let mut history: BTreeMap<NeuronId, u8> = BTreeMap::new();

    for i in 0..50 {
        let t = i * FRAME;
        if i < 16 || (18..34).contains(&i) || i >= 42 {
            let reverse = (j.seed % 2 == 1) ^ (18..34).contains(&i);
            for (at, id, x) in stimuli(&j.ports, t, reverse, if i >= 42 { 0 } else { 2000 }) {
                sys.schedule_external_input(at, id, x)?;
            }
            // Background only on the original cells, as in LR-0077.
            for id in 0..N {
                sys.schedule_external_input(SimTime(t + 4200), NeuronId(id), 0.2)?;
            }
        }
        let report = sys.run_window(SimTime(t + FRAME), true)?;
        if report.stats.moved != 0 {
            return Err("unexpected movement".into());
        }
        for cell in sys.network().neurons() {
            if *positions.entry(cell.id()).or_insert(cell.position()) != cell.position() {
                return Err("position changed after birth".into());
            }
        }
        let mut active = BTreeSet::new();
        for ev in report.events {
            match ev {
                ObservationEvent::SpikeEmitted(s) => {
                    active.insert(s.neuron_id);
                    spikes.push((s.neuron_id.0, s.time.0));
                }
                ObservationEvent::SynapticArrival {
                    time,
                    target,
                    source,
                    synapse_id,
                    amplitude,
                } if target.0 >= N => {
                    arrivals.push((target.0, source.0, synapse_id.0, time.0, amplitude))
                }
                ObservationEvent::ExternalInput { target, .. } if target.0 >= N => {
                    return Err("direct stimulation of a child".into());
                }
                _ => {}
            }
        }
        if i >= 42 {
            for id in &active {
                *history.entry(*id).or_default() += 1;
            }
        }
        let net = sys.network();
        for n in net.neurons().filter(|n| n.id().0 >= N) {
            let std::collections::btree_map::Entry::Vacant(slot) = births.entry(n.id().0) else {
                continue;
            };
            let parent = sys
                .cell(n.id())
                .and_then(|c| c.parent)
                .ok_or("invalid lineage")?;
            let mut initial = vec![];
            for &id in net.incoming_synapse_ids(n.id()) {
                let edge = net.synapse(id).ok_or("missing birth contact")?;
                let src = edge.pre();
                starters.insert(id);
                initial.push((
                    id.0,
                    src.0,
                    graph::distance(net, src, n.id()),
                    active.contains(&src),
                    edge.weight().get(),
                    edge.delay_us(),
                ));
            }
            slot.insert(json!({"window":i, "parent":parent.0, "initial":initial,
                "exc":n.polarity() == Polarity::Excitatory}));
        }
        train.push(report.stats);
    }
    sys.validate_checkpoint()?;
    let net = sys.network();
    let natal: Vec<_> = starters
        .into_iter()
        .filter(|id| net.synapse(*id).is_some_and(|s| s.is_enabled()))
        .collect();
    let mut outputs: Vec<_> = net
        .synapses()
        .filter(|e| e.is_enabled() && e.pre().0 >= N)
        .map(|e| e.id())
        .collect();
    outputs.sort_unstable();
    let (paired, other) = controls(net, &outputs, &history);
    let mut probes = BTreeMap::new();
    for (name, mute) in [
        ("intact", &[][..]),
        ("natal", &natal),
        ("outputs", &outputs),
        ("paired", &paired),
        ("control", &other),
    ] {
        probes.insert(name, probe(&sys, &j.ports, mute)?);
    }
    // Post-hoc diagnostic. No edit to the original trajectory or its probes.
    let mut rested = sys.fork()?;
    for step in [51, 52] {
        rested.run_window(SimTime(step * FRAME), false)?;
    }
    let mut follow = BTreeMap::new();
    for (name, mute) in [("intact", &[][..]), ("outputs", &outputs)] {
        follow.insert(
            name,
            json!({
                "blank": probe(&sys, &[], mute)?,
                "blank64": probe(&rested, &[], mute)?,
                "stim64": probe(&rested, &j.ports, mute)?,
            }),
        );
    }
    // This study predates the entry-weight comparison. Its result schema
    // records the three original plan fields. Full is fixed above.
    let birth_plan = json!({"version": plan.version, "competition": plan.competition,
                            "birth_contacts": plan.birth_contacts});
    Ok(
        json!({"cfg":cfg, "plan":birth_plan, "start":start, "end":graph::snapshot(net),
        "follow":follow,
        "births":births, "train":train, "arrivals":arrivals, "spikes":spikes, "probes":probes}),
    )
}

#[test]
fn plan_checkpoint_keeps_the_starter_bundle_and_continuation() -> Result<()> {
    use nerva::framework::aesm::DevelopingTissue;
    let ports: Vec<_> = (0..32).collect();
    let cfg = AesmConfig {
        growth: Some(Growth {
            min_arrivals: 1,
            confirmations: 1,
            delay_us: 45_000,
            ..Default::default()
        }),
        ..Default::default()
    };
    let plan = DevelopmentPlan {
        birth_contacts: Some(BirthContacts {
            count: 3,
            radius: 0.9,
            active_only: true,
        }),
        ..Default::default()
    };
    let mut original = protocol::build(13, &ports, true, 1.5, cfg)?.with_development(plan)?;
    for step in 0..2 {
        for (t, id, x) in stimuli(&ports, step * FRAME, false, 2000) {
            original.schedule_external_input(t, id, x)?;
        }
        original.run_window(SimTime((step + 1) * FRAME), true)?;
    }
    assert!(original.network().neuron_count() > N as usize);
    let mut restored: DevelopingTissue = postcard::from_bytes(&postcard::to_stdvec(&original)?)?;
    restored.validate_checkpoint()?;
    assert_eq!(restored.plan(), &plan);
    let mut delivered = false;
    for i in 3..6 {
        let report = original.run_window(SimTime(i * FRAME), true)?;
        delivered |= report
            .events
            .iter()
            .any(|e| matches!(e, ObservationEvent::SynapticArrival {target, ..} if target.0 >= N));
        assert_eq!(report, restored.run_window(SimTime(i * FRAME), true)?);
        assert_eq!(
            postcard::to_stdvec(&original)?,
            postcard::to_stdvec(&restored)?
        );
        restored.validate_checkpoint()?;
    }
    assert!(delivered);
    Ok(())
}

fn main() -> Result<()> {
    let request = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(request)?)?;
    Ok(())
}
