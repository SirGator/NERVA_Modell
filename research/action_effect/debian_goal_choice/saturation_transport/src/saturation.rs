use std::collections::BTreeSet;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Transport {
    packets: Vec<Packet>,
    inspect: Vec<u64>,
}

fn read_transport(source: &Tissue, trial: Transport) -> Result<Value> {
    if trial.packets.len() > 768
        || trial
            .packets
            .iter()
            .any(|&(t, id, w)| !(1..=8_000).contains(&t) || id >= SENSOR || w != 1.125)
        || trial.inspect.iter().any(|&port| port >= SENSOR)
    {
        return Err("invalid saturation transport packet".into());
    }
    let watch = trial
        .inspect
        .into_iter()
        .flat_map(|port| [port + SENSOR, port + 2 * SENSOR, port + 1567])
        .collect::<BTreeSet<_>>();
    let mut branch = source.diagnostic_fork()?;
    branch.set_dynamics_auditing(true);
    for (time, port, weight) in trial.packets {
        branch.schedule_external_input(SimTime(FRAME + time), NeuronId(port), weight)?;
    }
    let end = SimTime(FRAME * 2);
    branch.run_until(end)?;
    if branch.current_time() != end {
        branch.apply_geometry(end, Default::default())?;
    }
    let mut spikes = Vec::new();
    let mut states = Vec::new();
    for event in branch.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(spike) => {
                if (1539..1567).contains(&spike.neuron_id.0) {
                    return Err("unexpected native action copy in a frozen fork".into());
                }
                spikes.push((spike.time.0 - FRAME, spike.neuron_id.0));
            }
            ObservationEvent::NeuronIntegrated {
                target,
                time,
                potential_before,
                threshold,
                refractory_until,
                summed_input,
                spiked,
                ..
            } if watch.contains(&target.0) => {
                states.push((
                    time.0 - FRAME,
                    target.0,
                    summed_input,
                    potential_before,
                    threshold,
                    time >= refractory_until,
                    spiked,
                ));
            }
            ObservationEvent::WeightChanged { .. } => {
                return Err("frozen fork changed weights".into());
            }
            _ => {}
        }
    }
    Ok(json!({
        "spikes": spikes,
        "integration": states,
        "cells": branch.network().neuron_count(),
        "contacts": branch.network().synapse_count(),
    }))
}

pub(crate) fn run_saturation() -> Result<()> {
    let path = std::env::args_os()
        .nth(1)
        .ok_or("expected frozen checkpoint")?;
    let source = read(Path::new(&path))?;
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        writeln!(
            out,
            "{}",
            read_transport(&source, serde_json::from_str(&line?)?)?
        )?;
        out.flush()?;
    }
    Ok(())
}
