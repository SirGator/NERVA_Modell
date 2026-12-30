use nerva::core::SynapseId;
use nerva_qemu::capture::Frame;
use nerva_vm::model::{
    DevelopmentPolicy, HomeostasisScope, Model, ModelConfig, PlasticitySettings,
};
#[test]
fn checkpoint_dynamics_reject_live_and_invalid_changes_and_identity_preserves_replay() {
    let cfg = ModelConfig {
        processing_neurons: 16,
        ..ModelConfig::default()
    };
    let mut model = Model::from_config(cfg.clone()).unwrap();
    assert!(model.diagnostic_core_dynamics(0.9, 1.).is_err());
    assert!(
        model
            .set_checkpoint_homeostasis_scope(HomeostasisScope::Sensor)
            .is_err()
    );
    model.freeze().unwrap();
    let mut same = Model::from_config(cfg).unwrap();
    same.freeze().unwrap();
    for (theta, tau) in [(f32::NAN, 1.), (0., 1.), (1., 3.)] {
        assert!(model.diagnostic_core_dynamics(theta, tau).is_err());
        assert!(model.same_replay_state(&same));
    }
    model.diagnostic_core_dynamics(1., 1.).unwrap();
    assert!(model.same_replay_state(&same));
    let weights = model.network().synapses().cloned().collect::<Vec<_>>();
    let sensor = model
        .network()
        .neurons()
        .filter(|n| !model.processing_ids().contains(&n.id()))
        .cloned()
        .collect::<Vec<_>>();
    model.diagnostic_core_dynamics(0.9, 2.).unwrap();
    assert_eq!(
        model.network().synapses().cloned().collect::<Vec<_>>(),
        weights
    );
    for n in sensor {
        assert_eq!(model.network().neuron(n.id()), Some(&n));
    }
    for id in model.processing_ids() {
        let n = model.network().neuron(*id).unwrap();
        let old = same.network().neuron(*id).unwrap();
        assert_eq!(n.base_threshold(), 0.9 * old.base_threshold());
        assert_eq!(
            n.params().membrane_tau_us,
            2. * old.params().membrane_tau_us
        );
    }
}

#[test]
fn development_audit_samples_only_maintenance_and_preserves_native_replay() {
    let config = ModelConfig {
        processing_neurons: 32,
        development: true,
        ..ModelConfig::default()
    };
    let mut traced = Model::from_config(config.clone()).unwrap();
    let mut native = Model::from_config(config).unwrap();
    let target = traced.processing_ids()[0];
    let focus = traced
        .network()
        .synapses()
        .find(|edge| {
            [edge.pre(), edge.post()]
                .iter()
                .all(|cell| traced.processing_ids().contains(cell))
        })
        .unwrap()
        .id();
    assert!(
        traced
            .enable_development_audit([target].into(), [SynapseId(u64::MAX)].into())
            .is_err()
    );
    traced
        .enable_development_audit([target].into(), [focus].into())
        .unwrap();
    let white = Frame::new(64, 64, vec![255; 64 * 64 * 3]).unwrap();
    assert_eq!(traced.step(&white).unwrap(), native.step(&white).unwrap());
    assert!(traced.take_development_audit().is_none());
    let observed = traced.step(&white).unwrap();
    assert_eq!(observed, native.step(&white).unwrap());
    let audit = traced.take_development_audit().unwrap();
    assert_eq!(audit["time_us"], observed.end_us);
    assert_eq!(audit["formation"][0]["target"], target.0);
    assert_eq!(audit["pruning"][0]["edge"], focus.0);
    assert!(traced.take_development_audit().is_none());
    assert!(traced.same_replay_state(&native));
}

#[test]
fn frozen_policy_can_retain_edges_during_active_development() {
    let config = ModelConfig {
        processing_neurons: 32,
        pruning_min_below_us: 100_000,
        ..ModelConfig::default()
    };
    let mut retained = Model::from_config(config.clone()).unwrap();
    let mut native = Model::from_config(config).unwrap();
    let retaining = DevelopmentPolicy {
        pruning: false,
        ..DevelopmentPolicy::default()
    };
    assert!(retained.diagnostic_development_policy(retaining).is_err());
    retained.freeze().unwrap();
    retained.diagnostic_development_policy(retaining).unwrap();
    retained
        .set_plasticity(PlasticitySettings {
            learning: true,
            development: true,
            homeostasis: true,
        })
        .unwrap();
    let white = Frame::new(64, 64, vec![255; 64 * 64 * 3]).unwrap();
    let black = Frame::new(64, 64, vec![0; 64 * 64 * 3]).unwrap();
    let mut removed = 0;
    let mut formed = 0;
    for frame in std::iter::repeat_n(&white, 8).chain(std::iter::repeat_n(&black, 100)) {
        let step = retained.step(frame).unwrap();
        assert!(step.pruned.is_empty());
        assert!(step.exploratory.is_empty());
        formed += step.formed.len();
        removed += native.step(frame).unwrap().pruned.len();
    }
    assert!(formed > 0);
    assert!(removed > 0);
}

#[test]
fn dynamics_probe_respects_silent_observation_boundaries() {
    use nerva_vm::model::SensorConfig;
    let mut model = Model::with_sensor(
        ModelConfig {
            processing_neurons: 32,
            ..ModelConfig::default()
        },
        SensorConfig {
            resolution: 8,
            ..SensorConfig::default()
        },
    )
    .unwrap();
    let before = model.diagnostic_fork().unwrap();
    assert!(
        model
            .diagnostic_core_dynamics_at_window_end(1., 2.)
            .is_err()
    );
    assert!(model.same_replay_state(&before));

    model.freeze().unwrap();
    let cell = model.processing_ids()[0];
    let blank = Frame::new(8, 8, vec![0; 8 * 8 * 3]).unwrap();
    model
        .diagnostic_replace_core_inputs(cell, &[(1, 0.25)])
        .unwrap();
    model.step_for(&blank, 10_000).unwrap();
    let unchanged = model.diagnostic_fork().unwrap();
    assert!(
        model
            .diagnostic_core_dynamics_at_window_end(1., 0.)
            .is_err()
    );
    model
        .diagnostic_core_dynamics_at_window_end(1., 1.)
        .unwrap();
    assert!(model.same_replay_state(&unchanged));

    model
        .diagnostic_core_dynamics_at_window_end(1., 2.)
        .unwrap();
    model.step_for(&blank, 40_000).unwrap();
    model
        .diagnostic_core_dynamics_at_window_end(1., 0.5)
        .unwrap();
    let neuron = model.network().neuron(cell).unwrap();
    assert_eq!(model.next_observation_us(), 50_001);
    assert_eq!(neuron.params().membrane_tau_us, 20_000.);
    let expected = 0.25 * (-9_999_f32 / 20_000. - 40_000. / 40_000.).exp();
    assert!((neuron.numerical_state().membrane_potential - expected).abs() < 1e-6);
    model.step(&blank).unwrap();
}

#[test]
fn regional_probe_rejects_non_core_and_duplicate_cells_without_mutation() {
    let mut model = Model::with_pixel_resolution(ModelConfig::default(), 8).unwrap();
    model.freeze().unwrap();
    let cells = model.processing_ids().to_vec();
    let before = model.diagnostic_fork().unwrap();
    for invalid in [
        vec![],
        vec![cells[0], cells[0]],
        vec![nerva::core::NeuronId(0)],
    ] {
        assert!(
            model
                .diagnostic_region_dynamics_at_window_end(&invalid, 1., 2.)
                .is_err()
        );
        assert!(model.same_replay_state(&before));
    }
    model
        .diagnostic_region_dynamics_at_window_end(&cells[..64], 1., 2.)
        .unwrap();
    for (i, &id) in cells.iter().enumerate() {
        let tau = model.network().neuron(id).unwrap().params().membrane_tau_us;
        assert_eq!(tau, if i < 64 { 40_000. } else { 20_000. });
    }
}
