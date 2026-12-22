use nerva::core::{NeuronRole, Polarity};
use nerva_qemu::{capture::Frame, keyboard::Key, vision_encoder::Encoding};
use nerva_vm::model::{KeyboardLayout, Model, ModelConfig, ModelKind};

fn config() -> ModelConfig {
    ModelConfig {
        processing_neurons: 32,
        keyboard: KeyboardLayout::Wasd,
        ..ModelConfig::default()
    }
}

#[test]
fn navigation_requires_a_unique_three_spike_winner_without_modifiers() {
    let mut model = Model::with_pixel_resolution(
        ModelConfig {
            keyboard: KeyboardLayout::Navigation,
            ..ModelConfig::default()
        },
        16,
    )
    .unwrap();
    assert!(!model.config().motor_timing);
    let allowed = [
        Key::Left,
        Key::Right,
        Key::Up,
        Key::Down,
        Key::Enter,
        Key::Escape,
        Key::Backspace,
    ];
    assert_eq!(model.config().keyboard.keys(), allowed);
    assert!(model.record_executed_keys(&[Key::LeftCtrl]).is_err());
    let frame = Frame::new(16, 16, vec![96; 16 * 16 * 3]).unwrap();
    let mut decisions = 0;
    for _ in 0..32 {
        let step = model.step(&frame).unwrap();
        let count = |key| step.motor_counts[key as usize];
        let winner = allowed.into_iter().find(|&key| {
            count(key) >= 3 && allowed.iter().all(|&k| k == key || count(k) < count(key))
        });
        assert_eq!(step.keys, winner.as_slice());
        assert_eq!(step.action, winner);
        model.record_executed_keys(&step.keys).unwrap();
        decisions += step.keys.len();
    }
    assert!((1..32).contains(&decisions));
}

#[test]
fn balanced_projection_only_changes_visual_endpoints_and_attains_coverage_bound() {
    for (resolution, n) in [(16, 256), (16, 1024), (8, 320), (8, 63)] {
        let config = ModelConfig {
            keyboard: KeyboardLayout::Ad,
            processing_neurons: n,
            ..ModelConfig::default()
        };
        let local = Model::with_pixel_resolution(config.clone(), resolution).unwrap();
        let balanced = Model::with_pixel_resolution(
            ModelConfig {
                balanced_visual_inputs: true,
                ..config
            },
            resolution,
        )
        .unwrap();
        let sensors = resolution * resolution;
        let mut counts = vec![0usize; n];
        let mut pairs = std::collections::BTreeSet::new();
        assert_eq!(
            local.network().synapse_count(),
            balanced.network().synapse_count()
        );
        for edge in balanced.network().synapses() {
            let original = local.network().synapse(edge.id()).unwrap();
            if edge.pre().0 < sensors as u64 {
                assert_eq!(edge.pre(), original.pre());
                assert_eq!(edge.weight(), original.weight());
                assert!(pairs.insert((edge.pre(), edge.post())));
                counts[edge.post().0 as usize - sensors] += 1;
            } else {
                assert_eq!(edge, original);
            }
        }
        assert_eq!(pairs.len(), 4 * sensors);
        assert_eq!(
            counts.iter().filter(|&&c| c == 0).count(),
            n.saturating_sub(4 * sensors)
        );
        assert!(counts.iter().max().unwrap() - counts.iter().min().unwrap() <= 1);
    }
}

#[test]
fn default_core_is_sparse_spatial_and_has_no_sensor_to_motor_shortcut() {
    let model = Model::from_config(ModelConfig::default()).unwrap();
    let network = model.network();
    assert_eq!(model.processing_ids().len(), 256);
    assert_eq!(
        network
            .neurons()
            .filter(|neuron| neuron.role() == Some(NeuronRole::Motor))
            .count(),
        105
    );
    assert_eq!(
        model
            .processing_ids()
            .iter()
            .filter(|id| network.neuron(**id).unwrap().polarity() == Polarity::Inhibitory)
            .count(),
        51
    );
    assert!(model.core_synapse_count() <= 256 * 4);
    assert!(model.core_synapse_count() > 0);
    for synapse in network.synapses() {
        let source = network.neuron(synapse.pre()).unwrap();
        let target = network.neuron(synapse.post()).unwrap();
        assert!(
            !(source.role() == Some(NeuronRole::Sensory)
                && target.role() == Some(NeuronRole::Motor))
        );
        if source.role() == Some(NeuronRole::Processing)
            && target.role() == Some(NeuronRole::Processing)
        {
            assert!(source.position().distance_to(target.position()) <= 0.25);
            assert!(synapse.is_plastic());
        }
    }
    let core = network.neuron(model.processing_ids()[0]).unwrap();
    assert!(
        network
            .neurons()
            .filter(|neuron| neuron.role() == Some(NeuronRole::Motor))
            .all(|neuron| neuron.position().distance_to(core.position()) > 0.25)
    );
}

#[test]
fn development_changes_only_core_edges_and_preserves_a_paired_fixed_control() {
    let mut control_config = config();
    control_config.development = false;
    let mut developing = Model::from_config(config()).unwrap();
    let mut fixed = Model::from_config(control_config).unwrap();
    assert_eq!(developing.network(), fixed.network());
    let initial_edges: Vec<_> = fixed
        .network()
        .synapses()
        .map(|synapse| (synapse.id(), synapse.pre(), synapse.post()))
        .collect();
    let initial_core = developing.core_synapse_count();
    let white = Frame::new(64, 64, vec![255; 64 * 64 * 3]).unwrap();
    let mut formations = 0;
    for _ in 0..8 {
        let step = developing.step(&white).unwrap();
        let fixed_step = fixed.step(&white).unwrap();
        assert!(fixed_step.formed.is_empty() && fixed_step.pruned.is_empty());
        for &(_, source, target) in &step.formed {
            let source = developing
                .network()
                .neuron(nerva::core::NeuronId(source))
                .unwrap();
            let target = developing
                .network()
                .neuron(nerva::core::NeuronId(target))
                .unwrap();
            assert_eq!(source.role(), Some(NeuronRole::Processing));
            assert_eq!(target.role(), Some(NeuronRole::Processing));
            assert!(source.position().distance_to(target.position()) <= 0.25);
        }
        formations += step.formed.len();
    }
    assert!(formations > 0);
    assert_eq!(fixed.core_synapse_count(), initial_core);
    assert_eq!(
        initial_edges,
        fixed
            .network()
            .synapses()
            .map(|synapse| (synapse.id(), synapse.pre(), synapse.post()))
            .collect::<Vec<_>>()
    );
}

#[test]
fn feedback_copies_are_self_action_observations_and_can_be_disabled() {
    let black = Frame::new(64, 64, vec![0; 64 * 64 * 3]).unwrap();
    let mut enabled = Model::from_config(config()).unwrap();
    let mut disabled_config = config();
    disabled_config.feedback = false;
    let mut disabled = Model::from_config(disabled_config).unwrap();
    for _ in 0..8 {
        enabled.record_executed_keys(&[Key::A]).unwrap();
        disabled.record_executed_keys(&[Key::A]).unwrap();
        assert_eq!(enabled.step(&black).unwrap().action_copy_arrivals, 3);
        let no_feedback = disabled.step(&black).unwrap();
        assert_eq!(no_feedback.action_copy_arrivals, 0);
        assert_eq!(no_feedback.feedback_arrivals, 0);
    }
    assert!(enabled.record_executed_keys(&[Key::F12]).is_err());
}

#[test]
fn direct_control_retains_original_wasd_behavior() {
    let mut model = Model::from_config(ModelConfig {
        kind: ModelKind::Direct,
        keyboard: KeyboardLayout::Wasd,
        encoding: Encoding::Brightness,
        ..ModelConfig::default()
    })
    .unwrap();
    assert!(model.processing_ids().is_empty());
    assert!(!model.config().development && !model.config().homeostasis && !model.config().feedback);
    assert_eq!(model.network().neuron_count(), 4096 + 5);
    assert_eq!(model.network().synapse_count(), 8192);
    assert!(
        model
            .step(&Frame::new(64, 64, vec![255; 64 * 64 * 3]).unwrap())
            .unwrap()
            .motor_spikes
            > 0
    );
}

#[test]
fn motor_prefix_preserves_the_complete_held_observation() {
    let mut reference = Model::with_pixel_resolution(config(), 16).unwrap();
    reference.enable_visual_exposure().unwrap();
    let mut previewed = reference.diagnostic_fork().unwrap();
    let frame = Frame::new(16, 16, vec![96; 16 * 16 * 3]).unwrap();
    assert!(
        previewed
            .step_with_motor_prefix(&frame, 0, |_, _| {})
            .is_err()
    );
    assert!(
        previewed
            .step_with_motor_prefix(&frame, 50_000, |_, _| {})
            .is_err()
    );
    assert!(reference.same_replay_state(&previewed));
    let mut seen_pulses = 0;
    for _ in 0..12 {
        let start = reference.next_observation_us();
        let mut prefix = None;
        let actual = previewed
            .step_with_motor_prefix(&frame, 10_000, |pulses, horizon| {
                assert!(prefix.is_none());
                prefix = Some((pulses.to_vec(), horizon));
            })
            .unwrap();
        let expected = reference.step(&frame).unwrap();
        let (pulses, horizon) = prefix.unwrap();
        assert_eq!(horizon, start + 9_999);
        let due = expected
            .motor_events
            .partition_point(|pulse| pulse.at_us <= horizon);
        assert_eq!(pulses, expected.motor_events[..due]);
        seen_pulses += pulses.len();
        assert_eq!(actual, expected);
        assert!(reference.same_replay_state(&previewed));
        reference.record_executed_keys(&expected.keys).unwrap();
        previewed.record_executed_keys(&actual.keys).unwrap();
    }
    assert!(seen_pulses > 0);
}
