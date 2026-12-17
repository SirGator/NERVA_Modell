//! Phase diagnostic. Only the acquisition threshold and motor trace are varied.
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

    #[derive(Deserialize, PartialEq, Copy, Clone)]
    #[serde(rename_all = "snake_case")]
    enum Mode {
        Reference,
        Strong,
        Separated,
        Frozen,
    }

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Request {
        mode: Mode,
        job: Job,
    }

    fn set_phase(sim: &mut Tissue, threshold: f32, trace: f32) -> Result<()> {
        for p in 0..MOTORS {
            let id = NeuronId((PLAN + p) as u64);
            if sim
                .network()
                .neuron(id)
                .ok_or("missing plan")?
                .base_threshold()
                != threshold
            {
                sim.update_neuron(id, |n| n.set_threshold(threshold))?;
            }
        }
        let value = Weight::new(trace)?;
        let fixed: Vec<_> = (0..MOTORS).map(|p| (SynapseId(p as u64), value)).collect();
        sim.set_synapse_weights(&fixed)?;
        check_phase(sim, threshold, trace)
    }

    fn check_phase(sim: &Tissue, threshold: f32, trace: f32) -> Result<()> {
        for p in 0..MOTORS {
            let id = NeuronId((PLAN + p) as u64);
            let edge = sim
                .network()
                .synapse(SynapseId(p as u64))
                .ok_or("missing delayed input")?;
            if edge.post() != id
                || edge.pre().0 != p as u64
                || edge.is_plastic()
                || edge.weight().get() != trace
                || edge.delay_us() != TRACE_DELAY
                || sim.network().neuron(id).ok_or("missing plan")?.threshold() != threshold
            {
                return Err("wrong phase configuration".into());
            }
        }
        Ok(())
    }

    fn read(base: &Tissue, job: &Job) -> Result<Vec<Decision>> {
        let mut copy = base.diagnostic_fork()?;
        copy.freeze_learning();
        set_phase(&mut copy, 1.0, 1.15)?;
        probes(&copy, &job.probes, &job.motor_groups)
    }

    pub(super) fn study() -> Result<()> {
        let Request { mode, job } = serde_json::from_reader(std::io::stdin().lock())?;
        job.motor_groups.validate()?;
        let train = mode != Mode::Frozen;
        if job.learning != train
            || !job.trace_enabled
            || !job.veto
            || job.episodes.len() != 360
            || job.probes.len() != 3
        {
            return Err("expected full phase protocol".into());
        }
        let mut sim = build(job.seed)?;
        let (cells, contacts, graph) = inventory(&sim);
        let before = read(&sim, &job)?;
        sim.set_learning_enabled(train);
        let (threshold, strength) = match mode {
            Mode::Reference => (1.0, 1.15),
            Mode::Strong => (1.0, 1.8),
            Mode::Separated | Mode::Frozen => (1.6, 1.8),
        };
        set_phase(&mut sim, threshold, strength)?;
        let mut acquisition = Vec::new();
        let mut local = Vec::new();
        let mut checkpoints = Vec::new();
        for (i, e) in job.episodes.iter().enumerate() {
            let (trace, receipt, edits) = exposure(&mut sim, e, train)?;
            acquisition.push(trace);
            local.push((receipt, edits));
            if (i + 1).is_multiple_of(3) && STOPS.contains(&((i + 1) / 3)) {
                checkpoints.push(serde_json::json!({
                    "blocks":(i+1)/3, "after":read(&sim,&job)?
                }));
                check_phase(&sim, threshold, strength)?;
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
    fn unchanged_exposure_and_depression() {
        fn exposure_part(source: &str) -> &str {
            source
                .split_once("    const STEP:")
                .unwrap()
                .1
                .split_once("    #[derive(Deserialize")
                .unwrap()
                .0
        }
        assert_eq!(
            exposure_part(include_str!("main.rs")),
            exposure_part(include_str!("../../depression/src/main.rs"))
        );
    }

    #[test]
    fn discarded_read_does_not_change_live_configuration() -> Result<()> {
        let mut sim = build(12)?;
        set_phase(&mut sim, 1.6, 1.8)?;
        let mut copy = sim.diagnostic_fork()?;
        copy.freeze_learning();
        set_phase(&mut copy, 1., 1.15)?;
        check_phase(&sim, 1.6, 1.8)?;
        check_phase(&copy, 1., 1.15)
    }
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    experiment::study()
}
