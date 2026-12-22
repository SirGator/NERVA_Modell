use super::*;

#[test]
fn motor_current_recovery_is_scoped_and_rejects_live_changes() -> Result<()> {
    let mut model = Model::with_sensor(
        ModelConfig {
            processing_neurons: 32,
            keyboard: KeyboardLayout::Ad,
            ..ModelConfig::default()
        },
        SensorConfig {
            resolution: 8,
            ..SensorConfig::default()
        },
    )?;
    let negative = model.motor_neurons[0];
    let positive = model.motor_neurons[1];
    let core = model.processing[0];
    for (id, current) in [(negative, -4.0), (positive, 2.0), (core, -3.0)] {
        model
            .simulation
            .update_neuron(id, |n| n.set_intrinsic_current(current))?;
    }
    let live = model.diagnostic_fork()?;
    assert!(model.diagnostic_recover_motor_current(0.5).is_err());
    assert!(model.same_replay_state(&live));
    model.freeze()?;
    let frozen = model.diagnostic_fork()?;
    assert!(model.diagnostic_recover_motor_current(f32::NAN).is_err());
    assert_eq!(model.diagnostic_recover_motor_current(0.0)?, 0);
    assert!(model.same_replay_state(&frozen));
    assert_eq!(model.diagnostic_recover_motor_current(0.5)?, 1);
    for (id, expected) in [(negative, -2.0), (positive, 2.0), (core, -3.0)] {
        assert_eq!(
            model.network().neuron(id).unwrap().intrinsic_current(),
            expected
        );
    }
    assert_eq!(model.next_observation_us(), frozen.next_observation_us());
    assert_eq!(
        model.network().synapse_count(),
        frozen.network().synapse_count()
    );
    for edge in model.network().synapses() {
        assert_eq!(
            edge.weight(),
            frozen.network().synapse(edge.id()).unwrap().weight()
        );
    }
    assert_eq!(model.diagnostic_recover_motor_current(1.0)?, 1);
    assert_eq!(
        model
            .network()
            .neuron(negative)
            .unwrap()
            .intrinsic_current(),
        0.0
    );
    Ok(())
}

#[test]
fn motor_homeostasis_uses_only_motor_clocks_and_roundtrips() -> Result<()> {
    let mut model = Model::with_sensor(
        ModelConfig {
            processing_neurons: 32,
            keyboard: KeyboardLayout::Ad,
            ..ModelConfig::default()
        }
        .frozen(),
        SensorConfig {
            resolution: 8,
            ..SensorConfig::default()
        },
    )?;
    let baseline = model.diagnostic_fork()?;
    assert!(model.diagnostic_motor_homeostasis(f32::NAN).is_err());
    assert!(model.same_replay_state(&baseline));
    model.diagnostic_motor_homeostasis(35.0)?;
    assert!(model.plasticity().homeostasis);
    assert!(!model.plasticity().learning);
    assert!(!model.plasticity().development);
    for cell in model.network().neurons() {
        assert_eq!(
            model
                .simulation
                .next_homeostasis_update(cell.id())
                .is_some(),
            cell.role() == Some(NeuronRole::Motor)
        );
    }
    let path = std::env::temp_dir().join(format!(
        "nerva-motor-homeostasis-{}.nvm",
        std::process::id()
    ));
    model.save_checkpoint(&path)?;
    let restored = Model::load_checkpoint(&path);
    std::fs::remove_file(path)?;
    assert!(model.same_replay_state(&restored?));
    Ok(())
}
