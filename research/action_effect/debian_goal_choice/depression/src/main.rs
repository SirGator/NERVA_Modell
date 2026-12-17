//! Replay an existing inverse model with an optional local synaptic decrement.
#[allow(dead_code)]
mod experiment {
    include!("../../native/src/main.rs");
    use std::collections::BTreeSet;

    const STEP: f32 = 0.022;
    const STOPS: [usize; 11] = [24, 25, 28, 36, 48, 72, 73, 76, 84, 96, 120];

    #[derive(Serialize, Default)]
    struct Update {
        eligible: usize,
        changed: usize,
        clipped: usize,
        removed: f64,
    }

    // Only local pre-spikes and postsynaptic motor arrivals. No action map.
    fn adjust(
        sim: &mut Tissue,
        active: &BTreeSet<NeuronId>,
        delivered: &[bool; MOTORS],
    ) -> Result<Update> {
        let mut report = Update::default();
        let mut edits = Vec::new();
        if !sim.learning_enabled() {
            return Ok(report);
        }
        let net = sim.network();
        for &source in active {
            for &id in net.outgoing_synapse_ids(source) {
                let edge = net.synapse(id).ok_or("missing output")?;
                if !edge.is_plastic() || !edge.is_enabled() {
                    continue;
                }
                let post = edge.post().0 as usize;
                if !(PLAN..SENSOR).contains(&post) {
                    return Err("unrelated plastic output".into());
                }
                if delivered[post - PLAN] {
                    continue;
                }
                report.eligible += 1;
                let old = edge.weight().get();
                let next = (old - STEP).max(0.);
                if old > next {
                    report.removed += f64::from(old) - f64::from(next);
                    report.clipped += usize::from(next == 0.);
                    edits.push((id, Weight::new(next)?));
                }
            }
        }
        report.changed = edits.len();
        if !edits.is_empty() {
            sim.set_synapse_weights(&edits)?;
        }
        Ok(report)
    }

    // Mirror native::frame for exposure only. The original trace omits synaptic arrivals.
    fn exposure(
        sim: &mut Tissue,
        episode: &Episode,
        enabled: bool,
    ) -> Result<(Trace, Vec<usize>, Update)> {
        validate_ports(&episode.motor_ports)?;
        if episode.feedback_us != 25_000
            || episode.pulses.windows(2).any(|p| p[0] >= p[1])
            || episode
                .pulses
                .iter()
                .any(|&(t, i)| t > 3_000 || i >= ADDRESSES)
            || episode.motor_ports.is_empty() != episode.pulses.is_empty()
        {
            return Err("unexpected exposure".into());
        }
        let start = sim.current_time().0;
        for &port in &episode.motor_ports {
            sim.schedule_external_input(SimTime(start + MOTOR_AT), NeuronId(port as u64), 1.15)?;
        }
        for &(t, i) in &episode.pulses {
            sim.schedule_external_input(
                SimTime(start + episode.feedback_us + t),
                NeuronId((SENSOR + i) as u64),
                1.125,
            )?;
        }
        sim.run_until(SimTime(start + FRAME))?;
        sim.apply_geometry(SimTime(start + FRAME), Default::default())?;
        let mut trace = Trace::default();
        let mut active = BTreeSet::new();
        let mut delivered = [false; MOTORS];
        for event in sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::SynapticArrival {
                    time,
                    source,
                    target,
                    amplitude,
                    synapse_id,
                } if source.0 < MOTORS as u64 => {
                    let p = source.0 as usize;
                    if target.0 != (PLAN + p) as u64
                        || synapse_id.0 != source.0
                        || time.0 != start + MOTOR_AT + TRACE_DELAY
                        || amplitude <= 0.
                        || delivered[p]
                    {
                        return Err("unexpected motor trace".into());
                    }
                    delivered[p] = true;
                }
                ObservationEvent::SpikeEmitted(spike) => {
                    let t = spike.time.0 - start;
                    let i = spike.neuron_id.0 as usize;
                    match i {
                        0..PLAN => trace.motors.push((t, i)),
                        PLAN..SENSOR => trace.plan.push((t, i - PLAN)),
                        SENSOR..ONSET => trace.receptors.push((t, i - SENSOR)),
                        ONSET..FEATURE => trace.onsets.push((t, i - ONSET)),
                        FEATURE..BRAKE => {
                            active.insert(spike.neuron_id);
                            trace.features.push((t, i - FEATURE));
                        }
                        BRAKE..CELLS => trace.inhibition.push((t, i - BRAKE)),
                        _ => return Err("unexpected neuron".into()),
                    }
                }
                ObservationEvent::WeightChanged { .. } => trace.changes += 1,
                _ => {}
            }
        }
        let receipt: Vec<_> = (0..MOTORS).filter(|&p| delivered[p]).collect();
        if receipt != episode.motor_ports {
            return Err("missing physical motor trace in replay".into());
        }
        let update = if enabled && !episode.motor_ports.is_empty() {
            adjust(sim, &active, &delivered)?
        } else {
            Update::default()
        };
        Ok((trace, receipt, update))
    }

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Request {
        depression: bool,
        job: Job,
    }

    pub(super) fn study() -> Result<()> {
        let Request { depression, job } = serde_json::from_reader(std::io::stdin().lock())?;
        job.motor_groups.validate()?;
        if !job.learning
            || !job.trace_enabled
            || !job.veto
            || job.episodes.len() != 360
            || job.probes.len() != 3
        {
            return Err("expected full active reversal protocol".into());
        }
        let mut sim = build(job.seed)?;
        let (cells, contacts, graph) = inventory(&sim);
        let before = probes(&sim, &job.probes, &job.motor_groups)?;
        sim.set_learning_enabled(true);
        let mut acquisition = Vec::new();
        let mut local = Vec::new();
        let mut checkpoints = Vec::new();
        for (i, e) in job.episodes.iter().enumerate() {
            let (trace, receipt, edits) = exposure(&mut sim, e, depression)?;
            acquisition.push(trace);
            local.push((receipt, edits));
            if (i + 1).is_multiple_of(3) && STOPS.contains(&((i + 1) / 3)) {
                checkpoints.push(serde_json::json!({
                    "blocks":(i+1)/3, "after":probes(&sim,&job.probes,&job.motor_groups)?
                }));
            }
        }
        serde_json::to_writer(
            std::io::stdout().lock(),
            &serde_json::json!({
                "cells":cells,"contacts":contacts,"graph":graph,"quorum":QUORUM,
                "before":before,"acquisition":acquisition,"local":local,"checkpoints":checkpoints
            }),
        )?;
        Ok(())
    }

    #[test]
    fn only_active_unpaired_outputs_and_floor() -> Result<()> {
        let mut sim = build(12)?;
        let pre = NeuronId((FEATURE + 1) as u64);
        let active = BTreeSet::from([pre]);
        let mut arrived = [true; MOTORS];
        arrived[3] = false;
        let old: Vec<_> = sim.network().synapses().map(|s| s.weight().get()).collect();
        let report = adjust(&mut sim, &active, &arrived)?;
        assert_eq!((report.changed, report.eligible), (1, 1));
        for (edge, w) in sim.network().synapses().zip(old) {
            let chosen = edge.pre() == pre && edge.post() == NeuronId((PLAN + 3) as u64);
            assert_eq!(edge.weight().get(), if chosen { w - STEP } else { w });
        }
        adjust(&mut sim, &active, &arrived)?;
        assert_eq!(adjust(&mut sim, &active, &arrived)?.clipped, 1);
        assert_eq!(adjust(&mut sim, &active, &arrived)?.changed, 0);
        sim.freeze_learning();
        assert_eq!(adjust(&mut sim, &active, &[false; MOTORS])?.changed, 0);
        Ok(())
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    experiment::study()
}
