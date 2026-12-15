//! Reachability after birth in LR-0077. No input is routed to a new cell.
#[path = "aesm/graph.rs"]
mod graph;
#[path = "aesm_paths/protocol.rs"]
mod protocol;
use nerva::{
    core::{Network, NeuronId, Polarity, SimTime, SynapseId},
    framework::aesm::{AesmConfig, Budget, Conduction, Growth, Wiring},
    runtime::ObservationEvent,
};
use protocol::N;
use protocol::{FRAME, stimuli};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    ports: Vec<u64>,
    starter: f32,
    maximum: f32,
}

fn run(j: Job) -> Result<Value> {
    let cfg = AesmConfig {
        budget: Some(Budget {
            refill: 29,
            ..Default::default()
        }),
        wiring: Some(Wiring::default()),
        conduction: Some(Conduction::default()),
        growth: Some(Growth {
            weight: j.starter,
            ..Default::default()
        }),
        ..Default::default()
    };
    let mut sys = protocol::build(j.seed, &j.ports, true, j.maximum, cfg)?;
    let start = graph::snapshot(sys.network());
    let mut positions: BTreeMap<_, _> = sys
        .network()
        .neurons()
        .map(|n| (n.id(), n.position()))
        .collect();
    let mut children = BTreeMap::new();
    let mut train = vec![];
    let mut arrivals = vec![];
    let mut spikes = vec![];
    for i in 0..50 {
        let t = i * FRAME;
        if i < 16 || (18..34).contains(&i) || i >= 42 {
            let reverse = (j.seed % 2 == 1) ^ (18..34).contains(&i);
            protocol::stimulate(
                &mut sys,
                &j.ports,
                t,
                reverse,
                if i >= 42 { 0 } else { 2000 },
            )?;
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
        for e in report.events {
            match e {
                ObservationEvent::SpikeEmitted(s) if s.neuron_id.0 >= N => {
                    spikes.push((s.neuron_id.0, s.time.0))
                }
                ObservationEvent::SynapticArrival {
                    time,
                    target,
                    source,
                    synapse_id,
                    amplitude,
                } if target.0 >= N => {
                    arrivals.push((target.0, source.0, synapse_id.0, time.0, amplitude));
                }
                ObservationEvent::ExternalInput { target, .. } if target.0 >= N => {
                    return Err("child received stimulus".into());
                }
                _ => {}
            }
        }
        for n in sys.network().neurons().filter(|n| n.id().0 >= N) {
            if let std::collections::btree_map::Entry::Vacant(slot) = children.entry(n.id().0) {
                let c = sys.cell(n.id()).ok_or("missing child")?;
                let parent = c.parent.ok_or("missing parent")?;
                slot.insert((
                    i,
                    parent.0,
                    c.starter.ok_or("missing starter")?.0,
                    n.polarity() == Polarity::Excitatory,
                ));
            }
        }
        train.push(report.stats);
    }
    let net = sys.network();
    let starters = net
        .neurons()
        .filter_map(|n| sys.cell(n.id())?.starter)
        .collect::<Vec<SynapseId>>();
    let mut probes = vec![];
    for mute in [&[][..], starters.as_slice()] {
        for reverse in [false, true] {
            let t = 50 * FRAME;
            let report = sys.probe(
                SimTime(t + FRAME),
                stimuli(&j.ports, t, reverse, 2000),
                mute,
            )?;
            let mut fired = vec![];
            let mut travelling = 0;
            for ev in report.events {
                match ev {
                    ObservationEvent::SpikeEmitted(s) => fired.push((s.neuron_id.0, s.time.0 - t)),
                    ObservationEvent::SynapticArrival { synapse_id, .. }
                        if mute.contains(&synapse_id) =>
                    {
                        travelling += 1
                    }
                    _ => {}
                }
            }
            probes.push(json!({"fired":fired,"travelling":travelling}));
        }
    }
    sys.validate_checkpoint()?;
    Ok(
        json!({"start":start,"end":graph::snapshot(net),"children":children,"train":train,
       "arrivals":arrivals,"spikes":spikes,"probes":probes}),
    )
}

fn main() -> Result<()> {
    let request = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(request)?)?;
    Ok(())
}
