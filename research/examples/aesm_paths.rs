//! LR-0077. Controlled intervention on acquired contacts in isolated forks.
#[path = "aesm/graph.rs"]
mod graph;
#[path = "aesm_paths/protocol.rs"]
mod protocol;
use nerva::{
    core::{Network, NeuronId, SimTime, SynapseId},
    framework::aesm::{Aesm, AesmConfig, Budget, Conduction, Wiring},
    runtime::ObservationEvent,
};
use protocol::{FRAME, stimuli};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    ports: Vec<u64>,
    refill: Option<u64>,
    radius: Option<f32>,
    delay: bool,
}

fn measure(sys: &Aesm, ports: &[u64], mute: &[SynapseId]) -> Result<Vec<Value>> {
    let t = sys.completed_until().unwrap_or(SimTime::ZERO).0;
    [false, true]
        .into_iter()
        .map(|reverse| {
            let report = sys.probe(SimTime(t + FRAME), stimuli(ports, t, reverse, 2000), mute)?;
            let mut spikes = BTreeMap::<u64, Vec<u64>>::new();
            let mut arrivals = BTreeMap::new();
            for e in report.events {
                match e {
                    ObservationEvent::SpikeEmitted(s) => {
                        spikes.entry(s.neuron_id.0).or_default().push(s.time.0 - t)
                    }
                    ObservationEvent::SynapticArrival {
                        time,
                        target,
                        synapse_id,
                        amplitude,
                        ..
                    } if amplitude > 0. => {
                        arrivals
                            .entry(synapse_id.0)
                            .or_insert((target.0, time.0 - t));
                    }
                    _ => {}
                }
            }
            let mut gaps = vec![];
            for (id, (post, a)) in &arrivals {
                if let Some(dt) = spikes
                    .get(post)
                    .and_then(|p| p.iter().map(|x| x.abs_diff(*a)).min())
                {
                    gaps.push((*id, dt));
                }
            }
            Ok(json!({"spikes":spikes,"arrivals":arrivals.len(),"gaps":gaps,"stats":report.stats}))
        })
        .collect()
}

fn match_arms(net: &Network, earlier: &BTreeSet<SynapseId>) -> (Vec<SynapseId>, Vec<SynapseId>) {
    let mut near = BTreeMap::<NeuronId, Vec<SynapseId>>::new();
    let mut far = vec![];
    for &id in earlier {
        let Some(e) = net.synapse(id) else {
            continue;
        };
        let d = graph::distance(net, e.pre(), e.post());
        if d <= 0.9 {
            near.entry(e.pre()).or_default().push(id);
        } else if d >= graph::FAR {
            far.push(e);
        }
    }
    let mut selected = (vec![], vec![]);
    for e in far {
        let Some(pool) = near.get_mut(&e.pre()) else {
            continue;
        };
        let score = |id: SynapseId| {
            let other = net.synapse(id).unwrap();
            let diff = (other.weight().get() - e.weight().get()).abs();
            (diff.to_bits(), other.delay_us().abs_diff(e.delay_us()), id)
        };
        if let Some((index, _)) = pool.iter().enumerate().min_by_key(|&(_, id)| score(*id)) {
            selected.0.push(e.id());
            selected.1.push(pool.swap_remove(index));
        }
    }
    selected
}

fn run(j: Job) -> Result<Value> {
    let cfg = AesmConfig {
        budget: j.refill.map(|refill| Budget {
            refill,
            ..Default::default()
        }),
        wiring: j.radius.map(|radius| Wiring {
            radius,
            ..Default::default()
        }),
        conduction: j.delay.then(Conduction::default),
        ..Default::default()
    };
    let mut sys = protocol::build(j.seed, &j.ports, false, 1., cfg)?;
    let start = graph::snapshot(sys.network());
    let mut present = sys
        .network()
        .synapses()
        .map(|e| e.id())
        .collect::<BTreeSet<_>>();
    let original = present.clone();
    let mut earlier = BTreeSet::new();
    let mut probes = vec![measure(&sys, &j.ports, &[])?];
    let mut frames = vec![];
    for i in 0..30 {
        let t = i * FRAME;
        if i < 24 {
            protocol::stimulate(&mut sys, &j.ports, t, i >= 12, 2000)?;
        }
        let report = sys.run_window(SimTime(t + FRAME), true)?;
        let net = sys.network();
        let mut added = vec![];
        let mut now = BTreeSet::new();
        for e in net.synapses() {
            now.insert(e.id());
            if !present.contains(&e.id()) {
                added.push((
                    e.id().0,
                    e.pre().0,
                    e.post().0,
                    graph::distance(net, e.pre(), e.post()),
                ));
            }
        }
        let lost = present.difference(&now).map(|id| id.0).collect::<Vec<_>>();
        present = now;
        if i == 11 {
            earlier = present.difference(&original).copied().collect();
            probes.push(measure(&sys, &j.ports, &[])?);
        }
        frames.push(json!({"added":added,"lost":lost,"stats":report.stats}));
    }
    probes.push(measure(&sys, &j.ports, &[])?);
    let (far, near) = match_arms(sys.network(), &earlier);
    let muted_far = measure(&sys, &j.ports, &far)?;
    let muted_near = measure(&sys, &j.ports, &near)?;
    let details = |ids: &[SynapseId]| -> Result<Vec<_>> {
        let net = sys.network();
        ids.iter()
            .map(|&id| {
                let e = net.synapse(id).ok_or("lost selected edge")?;
                Ok((
                    id.0,
                    e.pre().0,
                    e.post().0,
                    e.weight().get(),
                    e.delay_us(),
                    net.synaptic_attenuation(id, 5.)?,
                ))
            })
            .collect()
    };
    sys.validate_checkpoint()?;
    Ok(
        json!({"start":start,"end":graph::snapshot(sys.network()),"probes":probes,
        "frames":frames,"far":details(&far)?,"near":details(&near)?,
        "muted_far":muted_far,"muted_near":muted_near}),
    )
}

fn main() -> Result<()> {
    let request = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(request)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_new_contacts_no_intervention() -> Result<()> {
        let result = run(Job {
            seed: 1602,
            ports: (0..32).collect(),
            refill: Some(29),
            radius: None,
            delay: true,
        })?;
        assert_eq!(result["near"], json!([]));
        assert_eq!(result["far"], json!([]));
        assert_eq!(result["muted_far"], result["probes"][2]);
        assert_eq!(result["muted_near"], result["probes"][2]);
        Ok(())
    }
}
