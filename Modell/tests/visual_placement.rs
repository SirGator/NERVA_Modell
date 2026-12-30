use nerva::core::{NeuronId, Polarity, SynapseId};
use nerva_qemu::capture::Frame;
use nerva_vm::{
    Result,
    model::{
        Architecture, Model, ModelConfig, SensorConfig, SensorMode, SpikeCoding,
        sensory::placement::{Placement, Projection},
    },
};
use std::collections::BTreeMap;

fn source(architecture: Architecture) -> Result<Model> {
    Model::with_sensor(
        ModelConfig {
            architecture,
            processing_neurons: 96,
            development: false,
            homeostasis: false,
            ..ModelConfig::default()
        },
        SensorConfig {
            resolution: 8,
            mode: SensorMode::Rgb,
            coding: SpikeCoding::Deterministic,
            ..Default::default()
        },
    )
}

#[test]
fn unchanged_fork_matches_freezing_even_with_queued_activity() -> Result<()> {
    let mut model = source(Architecture::Cortical)?;
    let frame = Frame::new(8, 8, vec![200; 8 * 8 * 3])?;
    let first = model.step(&frame)?;
    assert!(first.sensory_spikes > 0);
    let initial = model.diagnostic_fork()?;
    let mut reference = model.diagnostic_fork()?;
    reference.freeze()?;
    for projection in [Projection::Visual, Projection::Recurrent] {
        let (mut probe, report) =
            model.diagnostic_placement_fork(projection, Placement::Unchanged)?;
        assert_eq!(report.changed, 0);
        assert!(reference.same_replay_state(&probe));
        assert_eq!(
            reference.diagnostic_fork()?.step(&frame)?,
            probe.step(&frame)?
        );
    }
    assert!(initial.same_replay_state(&model));
    Ok(())
}

#[test]
fn rotation_and_average_preserve_targets_sign_and_every_other_contact() -> Result<()> {
    for arch in [Architecture::Cortical, Architecture::Hippocampal] {
        let mut model = source(arch)?;
        let frame = Frame::new(8, 8, (0..192).map(|i| (i % 12 * 16) as u8).collect())?;
        model.step(&frame)?;
        let original = model.diagnostic_fork()?;
        let net = model.network();
        for projection in [Projection::Visual, Projection::Recurrent] {
            let mut rows = BTreeMap::<(NeuronId, bool), Vec<(SynapseId, f32)>>::new();
            for cell in model.processing_ids() {
                for &id in net.incoming_synapse_ids(*cell) {
                    let edge = net.synapse(id).unwrap();
                    let selected = match projection {
                        Projection::Visual => {
                            edge.pre().0 < model.sensor_config().channels() as u64
                        }
                        Projection::Recurrent => model.processing_ids().contains(&edge.pre()),
                    };
                    if selected && edge.is_plastic() && edge.is_enabled() {
                        let sign =
                            net.neuron(edge.pre()).unwrap().polarity() == Polarity::Excitatory;
                        rows.entry((*cell, sign))
                            .or_default()
                            .push((id, edge.weight().get()));
                    }
                }
            }
            for mode in [
                Placement::Mean,
                Placement::Rotate(314),
                Placement::Rotate(u64::MAX),
            ] {
                let (probe, report) = model.diagnostic_placement_fork(projection, mode)?;
                assert_eq!(report.groups, rows.len());
                assert!(report.changed > 0 && report.changed <= report.movable);
                assert!(
                    !probe.config().learning
                        && !probe.config().development
                        && !probe.config().homeostasis
                );
                let mut expected = BTreeMap::new();
                let mut movable = 0;
                for (&(target, _), row) in &rows {
                    let mut row = row.clone();
                    row.sort_by_key(|v| v.0);
                    let mut weights: Vec<_> = row.iter().map(|v| v.1).collect();
                    let n = row.len();
                    if n >= 2 {
                        movable += n;
                        match mode {
                            Placement::Mean => {
                                let average = (weights.iter().map(|w| f64::from(*w)).sum::<f64>()
                                    / n as f64)
                                    as f32;
                                weights.fill(average);
                            }
                            Placement::Rotate(key) => {
                                let shift = (u128::from(key) + 3 * u128::from(target.0))
                                    % ((n - 1) as u128);
                                weights.rotate_left(1 + shift as usize);
                            }
                            _ => unreachable!(),
                        }
                    }
                    expected.extend(row.iter().map(|v| v.0).zip(weights));
                }
                assert_eq!(report.movable, movable);
                assert_eq!(report.contacts, expected.len());
                assert!(net.neurons().eq(probe.network().neurons()));
                assert_eq!(net.synapse_count(), probe.network().synapse_count());
                let mut changes = 0;
                for edge in net.synapses() {
                    let actual = probe.network().synapse(edge.id()).unwrap();
                    let mut wanted = edge.clone();
                    if let Some(&next) = expected.get(&edge.id())
                        && next != edge.weight().get()
                    {
                        changes += 1;
                        wanted.set_weight(nerva::primitives::Weight::new(next)?)?;
                    }
                    assert_eq!(&wanted, actual);
                }
                assert_eq!(changes, report.changed);
                assert!(original.same_replay_state(&model));
            }
        }
    }
    Ok(())
}
