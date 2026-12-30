use nerva::core::NeuronRole;
use nerva_qemu::capture::Frame;
use nerva_vm::{
    Result,
    model::{
        Architecture, LearningRule, Model, ModelConfig, ModelKind, SensorConfig, SensorMode,
        SpikeCoding,
        hemispheres::{Hemispheres, Tissue},
    },
};
use std::collections::{BTreeMap, BTreeSet};

fn sensor() -> SensorConfig {
    SensorConfig {
        resolution: 8,
        mode: SensorMode::Rgb,
        coding: SpikeCoding::Deterministic,
        ..Default::default()
    }
}

fn config() -> ModelConfig {
    ModelConfig {
        processing_neurons: 256,
        feedback: false,
        development: false,
        homeostasis: false,
        ..Default::default()
    }
}

fn verify(layout: &Hemispheres, original: &Model) -> Result<()> {
    let model = Model::with_hemispheres(
        original.config().clone(),
        sensor(),
        LearningRule::PairStdp,
        layout,
    )?;
    let net = model.network();
    let groups = layout.members(model.processing_ids(), model.config().seed)?;
    let rank: BTreeMap<_, _> = groups
        .iter()
        .enumerate()
        .flat_map(|(i, g)| g.iter().enumerate().map(move |(r, &id)| (id, (i, r))))
        .collect();
    assert_eq!(rank.len(), 256);
    assert!(net.neurons().eq(original.network().neurons()));
    assert_eq!(net.synapse_count(), original.network().synapse_count());
    for edge in net.synapses() {
        let old = original.network().synapse(edge.id()).unwrap();
        assert_eq!(old.pre(), edge.pre());
        assert_eq!(old.delay_us(), edge.delay_us());
        assert_eq!(old.weight(), edge.weight());
        if !rank.contains_key(&edge.pre()) || !rank.contains_key(&old.post()) {
            assert!(edge == old);
        } else {
            assert!(edge.is_plastic() && edge.is_enabled());
            let expected = if model.config().architecture == Architecture::Hippocampal {
                nerva::cell_profiles::short_term_profile(
                    model.area_weights(edge.pre()).unwrap(),
                    model.area_weights(edge.post()).unwrap(),
                    net.neuron(edge.pre()).unwrap().polarity(),
                )?
            } else {
                None
            };
            assert_eq!(edge.short_term_config(), expected);
        }
    }
    for (&id, &(group, row)) in &rank {
        let targets: BTreeSet<_> = net
            .outgoing_synapses(id)?
            .map(|e| e.post())
            .filter(|t| rank.contains_key(t))
            .collect();
        assert!(!targets.contains(&id));
        assert_eq!(targets.len(), 4);
        let mut bridges = 0;
        let mut other_cluster = 0;
        for t in targets {
            let (g, r) = rank[&t];
            if group != g {
                assert_eq!(g, (group + 1) % groups.len());
                bridges += 1;
            } else {
                match layout.tissue {
                    Tissue::Layers(n) => {
                        let width = groups[g].len() / n;
                        assert_eq!(r / width, (row / width + 1) % n);
                    }
                    Tissue::Clusters(n) => {
                        let width = groups[g].len() / n;
                        other_cluster += usize::from(r / width != row / width);
                    }
                    _ => {}
                }
            }
        }
        assert_eq!(bridges, layout.bridges);
        if matches!(layout.tissue, Tissue::Clusters(_)) {
            assert_eq!(other_cluster, usize::from(layout.bridges < 4));
        }
        if groups.iter().all(|g| g.len() == groups[0].len()) {
            let n = net
                .incoming_synapse_ids(id)
                .iter()
                .filter(|&&e| rank.contains_key(&net.synapse(e).unwrap().pre()))
                .count();
            assert_eq!(n, 4);
        }
    }
    Ok(())
}

#[test]
fn keep_all_external_contacts_and_identical_internal_slot_budgets() -> Result<()> {
    for architecture in [Architecture::Cortical, Architecture::Hippocampal] {
        let original = Model::with_sensor(
            ModelConfig {
                architecture,
                ..config()
            },
            sensor(),
        )?;
        for n in [1, 2, 3, 4, 6, 8, 16] {
            let recipe = Hemispheres::balanced(256, n, usize::from(n > 1))?;
            verify(&recipe, &original)?;
        }
        for tissue in [Tissue::Clusters(2), Tissue::Layers(4), Tissue::Mixed] {
            for bridges in [0, 1, 2] {
                verify(
                    &Hemispheres {
                        tissue,
                        ..Hemispheres::balanced(256, 4, bridges)?
                    },
                    &original,
                )?;
            }
        }
        verify(
            &Hemispheres {
                sizes: vec![64, 192],
                bridges: 1,
                tissue: Tissue::Mixed,
            },
            &original,
        )?;
    }
    Ok(())
}

#[test]
fn reject_invalid_splits_slots_and_unavailable_targets() -> Result<()> {
    assert!(Hemispheres::balanced(0, 0, 0).is_err());
    assert!(Hemispheres::balanced(256, 257, 0).is_err());
    assert!(Hemispheres::balanced(256, 1, 1).is_err());
    let layout = Hemispheres::balanced(256, 4, 1)?;
    for (sizes, bridges, tissue) in [
        (vec![256], 1, Tissue::Mixed),
        (vec![5, 7], 0, Tissue::Mixed),
        (vec![1, 255], 1, Tissue::Mixed),
        (vec![0, 256], 0, Tissue::Mixed),
        (vec![usize::MAX, 257], 1, Tissue::Mixed),
        (vec![128, 128], 5, Tissue::Mixed),
        (vec![64; 4], 1, Tissue::Layers(6)),
        (vec![128, 128], 1, Tissue::Layers(0)),
        (vec![64; 4], 1, Tissue::Clusters(32)),
    ] {
        assert!(
            Model::with_hemispheres(
                config(),
                sensor(),
                LearningRule::PairStdp,
                &Hemispheres {
                    sizes,
                    bridges,
                    tissue
                }
            )
            .is_err()
        );
    }
    assert!(
        Model::with_hemispheres(
            ModelConfig {
                kind: ModelKind::Direct,
                ..config()
            },
            sensor(),
            LearningRule::Automatic,
            &layout
        )
        .is_err()
    );
    Ok(())
}

#[test]
fn ordinary_checkpoint_preserves_partition_learning_and_exact_next_frame() -> Result<()> {
    let layout = Hemispheres {
        tissue: Tissue::Layers(4),
        ..Hemispheres::balanced(256, 4, 1)?
    };
    let mut m = Model::with_hemispheres(config(), sensor(), LearningRule::Automatic, &layout)?;
    let mut twin = Model::with_hemispheres(config(), sensor(), LearningRule::Automatic, &layout)?;
    let frame = Frame::new(8, 8, vec![210; 192])?;
    assert_eq!(m.step(&frame)?, twin.step(&frame)?);
    assert!(m.same_replay_state(&twin));
    let initial = m.diagnostic_fork()?;
    m.step(&frame)?;
    assert!(m.network().synapses().any(|e| {
        let processing =
            |id| m.network().neuron(id).unwrap().role() == Some(NeuronRole::Processing);
        processing(e.pre())
            && processing(e.post())
            && initial.network().synapse(e.id()).unwrap().weight() != e.weight()
    }));
    let path = std::env::temp_dir().join(format!("nerva-hemispheres-{}.nvm", std::process::id()));
    m.save_checkpoint(&path)?;
    let copy = Model::load_checkpoint(&path);
    std::fs::remove_file(path)?;
    let mut copy = copy?;
    assert_eq!(copy.initial_hemispheres(), Some(&layout));
    assert!(m.same_replay_state(&copy));
    assert_eq!(m.step(&frame)?, copy.step(&frame)?);
    assert!(m.same_replay_state(&copy));
    Ok(())
}
