const QUIET_TICKS: usize = 25;

fn threshold_mean(values: &[f32]) -> f32 {
    (values.iter().map(|&v| f64::from(v)).sum::<f64>() / values.len() as f64) as f32
}

fn set_uniform(sim: &mut Tissue, time: SimTime, threshold: f32) -> Result<()> {
    for id in SENSE_FIRST..CELLS {
        let id = NeuronId(id as u64);
        sim.update_neuron(id, |n| {
            n.advance_to(time)?;
            n.set_threshold(threshold)
        })?;
    }
    Ok(())
}

fn confirmation_arm(
    base: &Tissue,
    source_world: &LampWorld,
    job: &Job,
    rule: ThresholdRule,
    synchronous: Option<&[f32]>,
) -> Result<(Value, Vec<f32>)> {
    let mut sim = probe_state(base)?;
    let mut world = source_world.clone();
    if rule.initial() != 1. {
        let start = sim.current_time();
        set_uniform(&mut sim, start, rule.initial())?;
    }
    let before = probes(&sim, &world, job)?;
    let mut history = Vec::new();
    let mut schedule = Vec::new();
    let mut end = sim.current_time();
    let mut update = |sim: &mut Tissue, time| -> Result<_> {
        let (adjusted, adequate) = maintenance(sim, time, rule)?;
        if let Some(values) = synchronous {
            set_uniform(sim, time, values[schedule.len()])?;
        }
        schedule.push(threshold_mean(&thresholds(sim)?));
        Ok((adjusted, adequate))
    };
    for &(context, motor) in &job.exposure {
        end = SimTime(end.0 + PERIOD_US);
        let event = frame(&mut sim, &mut world, job, Some(context), Some(motor), false)?;
        let (adjusted, adequate) = update(&mut sim, end)?;
        history.push(json!({
            "executed": event["executed"], "effect": event["effect"],
            "changes": event["changes"], "feedback": event["feedback"],
            "adjusted": adjusted, "adequate": adequate
        }));
    }
    let settled = thresholds(&sim)?;
    let after = probes(&sim, &world, job)?;
    let mut idle = Vec::new();
    for _ in 0..QUIET_TICKS {
        end = SimTime(end.0 + PERIOD_US);
        let (adjusted, adequate) = update(&mut sim, end)?;
        idle.push([adjusted, adequate]);
        sim.drain_event_log();
    }
    let retained = probes(&sim, &world, job)?;
    Ok((
        json!({
            "before":before, "after":after, "retained":retained,
            "thresholds":settled, "retained_thresholds":thresholds(&sim)?,
            "history":history, "idle":idle, "schedule":schedule
        }),
        schedule,
    ))
}

pub(crate) fn run_confirmation() -> Result<()> {
    let job: Job = serde_json::from_reader(std::io::stdin().lock())?;
    validate(&job)?;
    let frozen = matches!(job.arm, Arm::Frozen);
    if !job.contextual || !matches!(job.arm, Arm::Normal | Arm::Frozen) {
        return Err("confirmation requires contextual normal or frozen acquisition".into());
    }
    let mut sim = build(job.seed, EARLY_COPY)?;
    let cells = sim.network().neurons().count();
    let edges: Vec<_> = sim
        .network()
        .synapses()
        .map(|s| (s.pre().0, s.post().0, s.weight().get(), s.is_plastic()))
        .collect();
    sim.set_learning_enabled(!frozen);
    let mut world = LampWorld {
        lamps: [false; 2],
        flip: job.flip,
        contextual: true,
    };
    let untrained = probes(&sim, &world, &job)?;
    let mut acquisition = Vec::new();
    for &(context, motor) in &job.exposure {
        acquisition.push(frame(
            &mut sim,
            &mut world,
            &job,
            Some(context),
            Some(motor),
            true,
        )?);
    }
    sim.run_until(SimTime(sim.current_time().0 + 1_000_000))?;
    sim.drain_event_log();

    let (local, schedule) =
        confirmation_arm(&sim, &world, &job, ThresholdRule::Local(0.004), None)?;
    let mut arms = vec![("local", local)];
    if !frozen {
        let controls = [
            ("disabled", ThresholdRule::Disabled, None),
            ("fixed084", ThresholdRule::Fixed(0.84), None),
            (
                "synchronous",
                ThresholdRule::Disabled,
                Some(schedule.as_slice()),
            ),
        ];
        for (name, rule, values) in controls {
            let (result, _) = confirmation_arm(&sim, &world, &job, rule, values)?;
            arms.push((name, result));
        }
    }
    serde_json::to_writer(
        std::io::stdout().lock(),
        &json!({
            "cells":cells, "edges":edges, "acquisition":acquisition, "untrained":untrained, "arms":arms
        }),
    )?;
    Ok(())
}
