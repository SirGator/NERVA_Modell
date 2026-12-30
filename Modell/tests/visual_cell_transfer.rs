use nerva::core::{NeuronRole, SimTime};
use nerva_qemu::capture::Frame;
use nerva_vm::{
    Result,
    model::{
        Architecture, Model, ModelConfig, SensorConfig, SensorMode, SpikeCoding,
        sensory::cell_transfer::CellTransfer::{self, *},
    },
};

fn model() -> Result<Model> {
    Model::with_sensor(
        ModelConfig {
            architecture: Architecture::Hippocampal,
            processing_neurons: 96,
            development: false,
            homeostasis: false,
            feedback: false,
            learning: false,
            ..Default::default()
        },
        SensorConfig {
            resolution: 8,
            mode: SensorMode::Rgb,
            coding: SpikeCoding::Deterministic,
            ..Default::default()
        },
    )
}

fn quiet() -> Result<Frame> {
    Frame::new(8, 8, vec![0; 8 * 8 * 3])
}

fn histories() -> Result<(Model, Model)> {
    let mut a = model()?;
    let mut b = a.diagnostic_fork()?;
    for &id in a.processing_ids().iter().take(24) {
        b.schedule_core_pulse(id, 48_000, 2.)?;
    }
    b.diagnostic_motor_input(b.config().keyboard.keys()[1], 48_100, 0.8)?;
    for _ in 0..3 {
        for m in [&mut a, &mut b] {
            m.step(&quiet()?)?;
        }
    }
    Ok((a, b))
}

#[test]
fn rejects_active_or_mismatched_comparisons() -> Result<()> {
    let (a, b) = histories()?;
    let clean = a.diagnostic_fork()?;
    let rejects = |bad: &Model| {
        assert!(bad.diagnostic_cell_fork(&a, Core).is_err());
        assert!(a.diagnostic_cell_fork(bad, Core).is_err());
    };
    rejects(&model()?);
    let mut queued = b.diagnostic_fork()?;
    queued.schedule_core_pulse(queued.processing_ids()[0], 1, 2.)?;
    rejects(&queued);
    let mut changed = b.diagnostic_fork()?;
    let edge = changed.network().synapses().next().unwrap();
    changed.diagnostic_synapse_weight(edge.id(), edge.weight().get() / 2.)?;
    rejects(&changed);
    let mut advanced = b.diagnostic_fork()?;
    advanced.step(&quiet()?)?;
    rejects(&advanced);
    let mut active = b.diagnostic_fork()?;
    let mut settings = active.plasticity();
    settings.learning = true;
    active.set_plasticity(settings)?;
    rejects(&active);
    assert!(active.diagnostic_cell_fork(&active, Core).is_err());
    assert!(clean.same_replay_state(&a));
    Ok(())
}

#[test]
fn align_and_transfer_only_the_selected_coordinates() -> Result<()> {
    let (a, b) = histories()?;
    let parent = a.diagnostic_fork()?;
    let donor = b.diagnostic_fork()?;
    let at = SimTime(a.next_observation_us() - 1);
    let reference = a.diagnostic_cell_fork(&b, Aligned)?;
    let own = a.diagnostic_cell_fork(&a, CoreAndMotor)?;
    assert!(reference.same_replay_state(&own));
    for part in [
        Aligned,
        CoreVoltage,
        Burst,
        Adaptation,
        ThresholdAdaptation,
        Intrinsic,
        Core,
        MotorVoltage,
        CoreAndMotor,
    ] {
        let copy = a.diagnostic_cell_fork(&b, part)?;
        let mut modifications = 0;
        for original in a.network().neurons() {
            let id = original.id();
            let found = copy.network().neuron(id).unwrap();
            let mut expected = original.clone();
            let mut from = b.network().neuron(id).unwrap().clone();
            if matches!(
                original.role(),
                Some(NeuronRole::Motor | NeuronRole::Processing)
            ) {
                expected.advance_to(at)?;
                from.advance_to(at)?;
                let mut s = expected.numerical_state();
                let t = from.numerical_state();
                match original.role().unwrap() {
                    NeuronRole::Processing => match part {
                        Core | CoreAndMotor | Intrinsic => {
                            if part != Intrinsic {
                                s.membrane_potential = t.membrane_potential;
                            }
                            s.burst_drive = t.burst_drive;
                            s.adaptation_drive = t.adaptation_drive;
                            s.threshold_adaptation = t.threshold_adaptation;
                            s.rebound_drive = t.rebound_drive;
                        }
                        Burst => s.burst_drive = t.burst_drive,
                        Adaptation => s.adaptation_drive = t.adaptation_drive,
                        ThresholdAdaptation => s.threshold_adaptation = t.threshold_adaptation,
                        CoreVoltage => s.membrane_potential = t.membrane_potential,
                        _ => {}
                    },
                    NeuronRole::Motor if matches!(part, CoreAndMotor | MotorVoltage) => {
                        s.membrane_potential = t.membrane_potential
                    }
                    _ => {}
                }
                expected.apply_numerical_state(s)?;
            }
            assert!(found == &expected, "{part:?} at {id:?}");
            modifications += usize::from(found != reference.network().neuron(id).unwrap());
        }
        assert_eq!(modifications == 0, part == CellTransfer::Aligned);
        assert!(copy.network().synapses().eq(a.network().synapses()));
    }
    assert!(parent.same_replay_state(&a));
    assert!(donor.same_replay_state(&b));
    Ok(())
}
