use nerva_qemu::{capture::Frame, keyboard::Key};
use nerva_vm::model::{
    Architecture, KeyboardLayout, LearningRule, Model, ModelConfig, ModelKind, PlasticitySettings,
    SensorConfig, SensorMode, SpikeCoding, Step,
    hemispheres::{Hemispheres, Tissue},
};
use std::{env, fs, path::PathBuf, process::Command};

struct Lab(PathBuf);

impl Lab {
    fn new(name: &str) -> Self {
        let path = env::temp_dir().join(format!("nerva-checkpoint-{}-{name}", std::process::id()));
        fs::create_dir(&path).unwrap();
        Self(path)
    }
}

impl Drop for Lab {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}

fn model() -> Model {
    let config = ModelConfig {
        processing_neurons: 48,
        keyboard: KeyboardLayout::Ad,
        pruning_min_below_us: 100_000,
        distributed_io: true,
        ..ModelConfig::default()
    };
    Model::with_pixel_resolution(config, 8).unwrap()
}

fn step(model: &mut Model, i: usize) -> Step {
    let pixels = (0..16 * 16 * 3)
        .map(|p| ((p * 7 + i * 179) % 256) as u8)
        .collect();
    let frame = Frame::new(16, 16, pixels).unwrap();
    let duration = [50_000, 37_231, 49_999, 13_541][i % 4];
    let step = model.step_for(&frame, duration).unwrap();
    model.record_executed_keys(&step.keys).unwrap();
    step
}

#[test]
fn partitioned_checkpoint_restores_growth_and_preserves_the_original_assignment() {
    let dir = Lab::new("evolved-layout");
    let layout = Hemispheres {
        sizes: vec![96, 64, 48, 48],
        tissue: Tissue::Clusters(4),
        bridges: 1,
    };
    let mut model = Model::with_hemispheres(
        ModelConfig {
            architecture: Architecture::Hippocampal,
            neuromodulation: true,
            ..ModelConfig::default()
        },
        SensorConfig {
            resolution: 8,
            ..SensorConfig::default()
        },
        LearningRule::ThreeFactorAccumulated,
        &layout,
    )
    .unwrap();
    model.enable_desktop_direction_regulation().unwrap();
    model.enable_desktop_button_regulation().unwrap();
    model.enable_visual_exposure().unwrap();
    let mut added = 0;
    let mut removed = 0;
    for i in 0..15 {
        let changes = step(&mut model, i);
        added += changes.formed.len();
        removed += changes.pruned.len();
    }
    assert!(added > 0 && removed > 0);
    let path = dir.0.join("evolved.nvm");
    model.save_checkpoint(&path).unwrap();
    assert_eq!(fs::read(&path).unwrap()[8..12], 5_u32.to_le_bytes());
    let mut restored = Model::load_checkpoint(&path).unwrap();
    assert_eq!(restored.initial_hemispheres(), Some(&layout));
    assert!(restored.same_replay_state(&model));
    assert!(restored.same_replay_state(&model.diagnostic_fork().unwrap()));
    for i in 15..24 {
        assert_eq!(step(&mut model, i), step(&mut restored, i));
    }
    assert!(restored.same_replay_state(&model));
    let a = dir.0.join("straight.nvm");
    let b = dir.0.join("resumed.nvm");
    model.save_checkpoint(&a).unwrap();
    restored.save_checkpoint(&b).unwrap();
    assert_eq!(fs::read(a).unwrap(), fs::read(b).unwrap());
}

#[test]
fn plain_save_stays_legacy_and_invalid_partition_metadata_is_refused() {
    let dir = Lab::new("layout-format");
    let original = model();
    let old = dir.0.join("plain.nvm");
    original.save_checkpoint(&old).unwrap();
    assert_eq!(fs::read(&old).unwrap()[8..12], 1_u32.to_le_bytes());
    let loaded = Model::load_checkpoint(old).unwrap();
    assert!(loaded.initial_hemispheres().is_none());
    assert!(original.same_replay_state(&loaded));
    for (i, sizes, bridges, tissue) in [
        (0, vec![23, 24], 1, Tissue::Mixed),
        (1, vec![24, 24], 5, Tissue::Mixed),
        (2, vec![24, 24], 1, Tissue::Layers(7)),
    ] {
        let bad = dir.0.join(format!("invalid-{i}"));
        let layout = Hemispheres {
            sizes,
            bridges,
            tissue,
        };
        nerva_vm::model::checkpoint::save(
            &bad,
            *b"NERVA-VM",
            5,
            &(&original, &layout, None::<u8>, None::<u8>, None::<u8>),
        )
        .unwrap();
        assert!(Model::load_checkpoint(bad).is_err());
    }
}

#[test]
fn restart_in_separate_processes() {
    const KEY: &str = "NERVA_CHECKPOINT_TEST_DIRECTORY";
    if let Some(directory) = env::var_os(KEY) {
        let path = PathBuf::from(directory);
        let i: usize = env::var("NERVA_CHECKPOINT_TEST_STEP")
            .unwrap()
            .parse()
            .unwrap();
        let mut loaded = Model::load_checkpoint(path.join(i.to_string())).unwrap();
        for n in i..i + 5 {
            step(&mut loaded, n);
        }
        loaded
            .save_checkpoint(path.join((i + 5).to_string()))
            .unwrap();
        return;
    }
    let dir = Lab::new("sessions");
    let mut original = model();
    let mut changed = 0;
    let mut formed = 0;
    for n in 0..10 {
        let s = step(&mut original, n);
        changed += s.weight_changes;
        formed += s.formed.len();
    }
    assert!(changed > 0 && formed > 0);
    original.record_executed_keys(&[Key::D]).unwrap();
    original.save_checkpoint(dir.0.join("10")).unwrap();
    for i in [10, 15] {
        assert!(
            Command::new(env::current_exe().unwrap())
                .args(["--exact", "restart_in_separate_processes"])
                .env(KEY, &dir.0)
                .env("NERVA_CHECKPOINT_TEST_STEP", i.to_string())
                .status()
                .unwrap()
                .success()
        );
        let mut resumed = Model::load_checkpoint(dir.0.join((i + 5).to_string())).unwrap();
        for n in i..i + 5 {
            step(&mut original, n);
        }
        assert!(original.same_replay_state(&resumed));
        let copy = dir.0.join(format!("same-{i}"));
        original.save_checkpoint(&copy).unwrap();
        assert_eq!(
            fs::read(copy).unwrap(),
            fs::read(dir.0.join((i + 5).to_string())).unwrap()
        );
        let mut fork = original.diagnostic_fork().unwrap();
        for n in i + 5..i + 8 {
            assert_eq!(step(&mut fork, n), step(&mut resumed, n));
        }
    }
}

#[test]
fn restore_coding_modes_chemistry_frozen_and_competitive_networks() {
    let dir = Lab::new("modes");
    for (i, (mode, coding, kind)) in [
        (SensorMode::Pixels, SpikeCoding::OnOff, ModelKind::Recurrent),
        (SensorMode::Rgb, SpikeCoding::OnOff, ModelKind::Recurrent),
        (
            SensorMode::Rgb,
            SpikeCoding::Deterministic,
            ModelKind::Recurrent,
        ),
        (SensorMode::Pixels, SpikeCoding::Poisson, ModelKind::Direct),
    ]
    .into_iter()
    .enumerate()
    {
        let config = ModelConfig {
            processing_neurons: 32,
            kind,
            architecture: if i == 1 {
                Architecture::Hippocampal
            } else {
                Architecture::Cortical
            },
            neuromodulation: i == 1,
            keyboard: if i == 3 {
                KeyboardLayout::Full
            } else {
                KeyboardLayout::Navigation
            },
            ..ModelConfig::default()
        };
        let sensor = SensorConfig {
            resolution: 8,
            mode,
            coding,
            ..SensorConfig::default()
        };
        let rule = if i == 1 {
            LearningRule::ThreeFactorAccumulated
        } else {
            LearningRule::Automatic
        };
        let mut original = Model::with_sensor_and_learning(config, sensor, rule).unwrap();
        original.set_sensory_gain(0.75).unwrap();
        for n in 0..5 {
            step(&mut original, n);
        }
        if i == 0 || i == 2 {
            original.freeze().unwrap();
        }
        if i == 2 {
            original.install_checkpoint_competition().unwrap();
            original
                .set_plasticity(PlasticitySettings {
                    learning: true,
                    homeostasis: true,
                    development: false,
                })
                .unwrap();
        }
        let path = dir.0.join(i.to_string());
        original.save_checkpoint(&path).unwrap();
        let mut restored = Model::load_checkpoint(&path).unwrap();
        assert!(original.same_replay_state(&restored));
        for n in 5..10 {
            assert_eq!(step(&mut original, n), step(&mut restored, n));
            assert!(original.same_replay_state(&restored));
        }
    }
}

#[test]
fn reject_torn_wrong_version_appended_and_corrupt_checkpoints_without_replacing_files() {
    let dir = Lab::new("corrupt");
    let path = dir.0.join("state");
    let mut original = model();
    original.save_checkpoint(&path).unwrap();
    let bytes = fs::read(&path).unwrap();
    step(&mut original, 0);
    assert!(original.save_checkpoint(&path).is_err());
    assert_eq!(fs::read(&path).unwrap(), bytes);
    assert_eq!(fs::read_dir(&dir.0).unwrap().count(), 1);
    for index in [0, 8, 12, 20, bytes.len() / 2, bytes.len() - 1] {
        let mut bad = bytes.clone();
        bad[index] ^= 0x80;
        fs::write(&path, bad).unwrap();
        assert!(Model::load_checkpoint(&path).is_err());
    }
    for count in [0, 24, bytes.len() - 1] {
        fs::write(&path, &bytes[..count]).unwrap();
        assert!(Model::load_checkpoint(&path).is_err());
    }
    let mut extra = bytes;
    extra.push(0);
    let len = (extra.len() - 24) as u64;
    let crc = crc32fast::hash(&extra[24..]);
    extra[12..20].copy_from_slice(&len.to_le_bytes());
    extra[20..24].copy_from_slice(&crc.to_le_bytes());
    fs::write(&path, extra).unwrap();
    assert!(Model::load_checkpoint(&path).is_err());
}

#[test]
fn pending_confirmation_survives_circuit_checkpoint() -> nerva_vm::Result<()> {
    use nerva::{
        config::{LearningConfig, NeuronConfig, RuntimeConfig},
        core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
        development::{ConfirmedGrowthConfig, ConfirmedGrowthDomain},
        learning::PairStdp,
        math::Position3D,
        primitives::Weight,
        runtime::Simulation,
    };
    use nerva_vm::model::checkpoint;
    #[derive(serde::Serialize, serde::Deserialize)]
    struct Circuit {
        sim: Simulation<PairStdp>,
        next: u64,
    }
    let dir = Lab::new("confirmed");
    let path = dir.0.join("state");
    let mut net = Network::new();
    for id in 0..3 {
        net.add_neuron(Neuron::new(
            NeuronId(id),
            Position3D::ORIGIN,
            Polarity::Excitatory,
            None,
            NeuronConfig::default(),
            SimTime::ZERO,
        )?)?;
    }
    net.add_synapse(Synapse::new(
        SynapseId(0),
        NeuronId(1),
        NeuronId(2),
        Weight::new(0.1)?,
        10,
        false,
    )?)?;
    let rule = PairStdp::new(&LearningConfig::default());
    let mut sim = Simulation::new(net, rule, RuntimeConfig::default(), 1024.)?
        .with_confirmed_growth(ConfirmedGrowthConfig {
            delays_us: vec![10],
            window_us: 800,
            candidates_per_delay: 1,
            potentiation: 0.16,
            depression: 0.04,
            domains: vec![ConfirmedGrowthDomain {
                sources: vec![NeuronId(0), NeuronId(1)],
                observations: vec![SynapseId(0)],
            }],
        })?;
    for t in [1, 50_001, 100_001] {
        sim.schedule_external_input(SimTime(t), NeuronId(0), 20.0)?;
        sim.schedule_external_input(SimTime(t + 440), NeuronId(1), 20.0)?;
    }
    // One new afferent, its second volley observed, the confirmation still in flight.
    sim.run_until(SimTime(50_445))?;
    assert_eq!(sim.network().synapse_count(), 2);
    sim.drain_event_log();
    let mut original = Circuit { sim, next: 50_446 };
    checkpoint::save(&path, *b"NERVA-T1", 1, &original)?;
    assert!(Model::load_checkpoint(&path).is_err());
    let mut loaded: Circuit = checkpoint::load(&path, *b"NERVA-T1", 1)?;
    loaded.sim.validate_checkpoint()?;
    assert_eq!(loaded.next, original.next);
    assert!(original.sim.same_replay_state(&loaded.sim));
    for runtime in [&mut original.sim, &mut loaded.sim] {
        runtime.run_until(SimTime(150_000))?;
        assert!(
            runtime
                .network()
                .synapses()
                .any(|edge| edge.is_plastic() && edge.weight().get() > 0.0)
        );
    }
    assert!(original.sim.same_replay_state(&loaded.sim));
    assert_eq!(original.sim.event_log(), loaded.sim.event_log());
    Ok(())
}
