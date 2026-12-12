use nerva::core::{NeuronId, Polarity};
use nerva_qemu::capture::Frame;
use nerva_vm::model::{HomeostasisScope, KeyboardLayout, Model, ModelConfig, ModelKind};
use std::collections::BTreeSet;

fn config(size: usize) -> ModelConfig {
    ModelConfig {
        processing_neurons: size,
        keyboard: KeyboardLayout::Ad,
        homeostasis_scope: HomeostasisScope::Core,
        distributed_io: true,
        ..ModelConfig::default()
    }
}

#[test]
fn distributed_projection_covers_nonmultiples_without_duplicate_synapses() {
    for size in [4usize, 7, 17, 253, 256, 257, 1024, 4099] {
        let config = config(size);
        let decay = config.distance_decay_length();
        let model = Model::with_pixel_resolution(config.frozen(), 8).unwrap();
        let network = model.network();
        let mut contacts = vec![0; size];
        let mut sources = BTreeSet::new();
        let total = size.max(4 * 64);
        for id in 0..64 {
            let mut cells = BTreeSet::new();
            for e in network.outgoing_synapses(NeuronId(id)).unwrap() {
                assert!(cells.insert(e.post()));
                assert!(network.synaptic_attenuation(e.id(), decay).unwrap() >= 0.8);
                contacts[e.post().0 as usize - 64] += 1;
            }
            assert!((total / 64..=total.div_ceil(64)).contains(&cells.len()));
        }
        assert_eq!(contacts.iter().sum::<usize>(), total);
        assert!(contacts.iter().all(|&count| count > 0));
        for key in 0..2 {
            let id = NeuronId((64 + size + key) as u64);
            let mut count = 0;
            for e in network.incoming_synapses(id).unwrap() {
                assert!(sources.insert(e.pre()));
                assert!(model.processing_ids().contains(&e.pre()));
                assert_eq!(
                    network.neuron(e.pre()).unwrap().polarity(),
                    Polarity::Excitatory
                );
                assert!(network.synaptic_attenuation(e.id(), decay).unwrap() >= 0.8);
                count += 1;
            }
            assert_eq!(count, (size - size / 5).min(64) / 2);
        }
    }
}

#[test]
fn no_activity_creates_no_commands_or_wholesale_pruning() {
    let mut model = Model::with_pixel_resolution(config(1025), 16).unwrap();
    let black = Frame::new(16, 16, vec![0; 16 * 16 * 3]).unwrap();
    let initial = model.core_synapse_count();
    for _ in 0..16 {
        let s = model.step(&black).unwrap();
        assert_eq!(s.motor_spikes, 0);
        assert!(s.keys.is_empty());
        assert_eq!(s.core_synapses, initial);
        assert!(s.pruned.is_empty());
    }
}

#[test]
fn emitted_signals_reach_both_motor_ports_and_replay_after_development() {
    let mut model = Model::with_pixel_resolution(config(1025), 16).unwrap();
    let frame = Frame::new(16, 16, vec![76; 16 * 16 * 3]).unwrap();
    let mut total = 0;
    for _ in 0..16 {
        let s = model.step(&frame).unwrap();
        total += s.weight_changes;
    }
    assert!(total > 0);
    model.freeze().unwrap();
    let mut replay = model.diagnostic_fork().unwrap();
    let mut counts = [0; 2];
    for _ in 0..4 {
        let s = model.step(&frame).unwrap();
        assert_eq!(s, replay.step(&frame).unwrap());
        for (i, key) in KeyboardLayout::Ad.keys().iter().enumerate() {
            counts[i] += s.motor_counts[*key as usize];
        }
    }
    assert!(counts.into_iter().all(|n| n > 0));
}

#[test]
fn incompatible_profiles_are_rejected() {
    assert!(config(3).validate().is_err());
    assert!(
        ModelConfig {
            keyboard: KeyboardLayout::Full,
            ..config(64)
        }
        .validate()
        .is_err()
    );
    assert!(
        ModelConfig {
            kind: ModelKind::Direct,
            ..config(256)
        }
        .validate()
        .is_err()
    );
    assert!(
        ModelConfig {
            balanced_visual_inputs: true,
            ..config(256)
        }
        .validate()
        .is_err()
    );
}

#[test]
fn disjoint_readout_for_every_motor_layout() {
    for layout in [
        KeyboardLayout::Ad,
        KeyboardLayout::Wasd,
        KeyboardLayout::Navigation,
        KeyboardLayout::Full,
    ] {
        for resolution in [8, 16] {
            let config = ModelConfig {
                keyboard: layout,
                ..config(513)
            };
            let model = Model::with_pixel_resolution(config, resolution).unwrap();
            let mut selected = BTreeSet::new();
            let n = layout.keys().len();
            for i in 0..n {
                let id = NeuronId((resolution * resolution + 513 + i) as u64);
                let mut count = 0;
                for e in model.network().incoming_synapses(id).unwrap() {
                    assert!(selected.insert(e.pre()));
                    assert_eq!(
                        model.network().neuron(e.pre()).unwrap().polarity(),
                        Polarity::Excitatory
                    );
                    count += 1;
                }
                assert_eq!(count, (resolution * resolution).max(n) / n);
                assert!(count > 0);
            }
        }
    }
}
