const PERIOD_US: u64 = 80_000;
const MIN_INPUT: f32 = 2.;
const GOAL: f32 = 4.;
const LOW: f32 = 0.84;
const HIGH: f32 = 1.04;
const MAX_DELTA: f32 = 0.025;

#[derive(Clone, Copy)]
enum ThresholdRule {
    Fixed(f32),
    Local(f32),
    Disabled,
}

impl ThresholdRule {
    fn initial(self) -> f32 {
        match self {
            Self::Fixed(value) => value,
            Self::Local(_) | Self::Disabled => 1.,
        }
    }

    fn eta(self) -> f32 {
        match self {
            Self::Local(eta) => eta,
            Self::Fixed(_) | Self::Disabled => 0.,
        }
    }
}

fn bounded_update(threshold: f32, incoming: f32, firing: f32, eta: f32) -> f32 {
    if incoming < MIN_INPUT || eta == 0. {
        return threshold;
    }
    let step = (eta * (firing - GOAL)).clamp(-MAX_DELTA, MAX_DELTA);
    (threshold + step).clamp(LOW, HIGH)
}

fn maintenance(sim: &mut Tissue, time: SimTime, rule: ThresholdRule) -> Result<(usize, usize)> {
    // Seal the pause before reading each independently decaying trace.
    sim.apply_geometry(time, Default::default())?;
    let mut adjusted = 0;
    let mut adequate = 0;
    for id in SENSE_FIRST..CELLS {
        let id = NeuronId(id as u64);
        let mut cell = sim
            .network()
            .neuron(id)
            .ok_or("effect cell missing")?
            .clone();
        cell.advance_to(time)?;
        let threshold = cell.base_threshold();
        let incoming = cell.estimated_input_rate();
        let firing = cell.estimated_firing_rate_hz();
        adequate += usize::from(incoming >= MIN_INPUT);
        let next = bounded_update(threshold, incoming, firing, rule.eta());
        if next != threshold {
            sim.update_neuron(id, |n| {
                n.advance_to(time)?;
                n.set_threshold(next)
            })?;
            adjusted += 1;
        }
    }
    Ok((adjusted, adequate))
}

fn thresholds(sim: &Tissue) -> Result<Vec<f32>> {
    (SENSE_FIRST..CELLS)
        .map(|id| {
            sim.network()
                .neuron(NeuronId(id as u64))
                .map(Neuron::base_threshold)
                .ok_or_else(|| "effect cell missing".into())
        })
        .collect()
}

fn run_regulation(
    acquired: &Tissue,
    source_world: &LampWorld,
    job: &Job,
    arm: ThresholdRule,
) -> Result<Value> {
    let mut sim = acquired.diagnostic_fork()?;
    sim.freeze_learning();
    let mut world = source_world.clone();
    if arm.initial() != 1. {
        for id in SENSE_FIRST..CELLS {
            sim.update_neuron(NeuronId(id as u64), |n| n.set_threshold(arm.initial()))?;
        }
    }
    let before = probes(&sim, &world, job)?;
    let mut history = Vec::new();
    for &(context, motor) in &job.exposure {
        let end = SimTime(sim.current_time().0 + PERIOD_US);
        let event = frame(&mut sim, &mut world, job, Some(context), Some(motor), false)?;
        let observed = maintenance(&mut sim, end, arm)?;
        history.push(json!({"executed": event["executed"], "effect": event["effect"], "changes": event["changes"], "feedback": event["feedback"], "adequate": observed.1, "adjusted": observed.0}));
    }
    let settled = thresholds(&sim)?;
    let after = probes(&sim, &world, job)?;
    let mut idle = Vec::new();
    for _ in 0..25 {
        let end = SimTime(sim.current_time().0 + PERIOD_US);
        let (adjusted, adequate) = maintenance(&mut sim, end, arm)?;
        idle.push([adjusted, adequate]);
        sim.drain_event_log();
    }
    let retained = probes(&sim, &world, job)?;
    Ok(json!({
        "before":before, "after":after, "retained":retained,
        "thresholds":settled,"retained_thresholds":thresholds(&sim)?,
        "history":history,"idle":idle
    }))
}

pub(crate) fn run_local_experiment() -> Result<()> {
    let job: Job = serde_json::from_reader(std::io::stdin().lock())?;
    validate(&job)?;
    let mut sim = build(job.seed, EARLY_COPY)?;
    let cells = sim.network().neurons().count();
    let edges: Vec<_> = sim
        .network()
        .synapses()
        .map(|s| (s.pre().0, s.post().0, s.weight().get(), s.is_plastic()))
        .collect();
    sim.set_learning_enabled(!matches!(job.arm, Arm::Frozen));
    let mut world = LampWorld {
        lamps: [false; 2],
        flip: matches!(job.arm, Arm::Swapped) ^ job.flip,
        contextual: job.contextual,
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
    let conditions = [
        ("fixed1", ThresholdRule::Fixed(1.)),
        ("fixed084", ThresholdRule::Fixed(0.84)),
        ("local", ThresholdRule::Local(0.004)),
        ("faster", ThresholdRule::Local(0.008)),
        ("disabled", ThresholdRule::Disabled),
    ];
    let mut arms = Vec::new();
    for (name, rule) in conditions {
        arms.push(json!({
            "rule":name,
            "result":run_regulation(&sim, &world, &job, rule)?
        }));
    }
    serde_json::to_writer(
        std::io::stdout().lock(),
        &json!({
            "cells":cells,"edges":edges,"acquisition":acquisition,"untrained":untrained,"arms":arms,
        }),
    )?;
    Ok(())
}

#[cfg(test)]
mod local_tests {
    use super::*;

    #[test]
    fn bounded_rule_uses_input_and_target_rate_with_local_bounds() {
        assert_eq!(bounded_update(1., 1., 0., 0.004), 1.);
        assert!(bounded_update(1., 2., 0., 0.004) < 1.);
        assert!(bounded_update(1., 2., 8., 0.004) > 1.);
        assert_eq!(bounded_update(LOW, 2., 0., 0.004), LOW);
        assert_eq!(bounded_update(HIGH, 2., 25., 0.004), HIGH);
        assert_eq!(bounded_update(1., 3., 25., 0.), 1.);
    }
}
