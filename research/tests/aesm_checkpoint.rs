//! Host-side checks of the JSON recipe and the complete binary continuation.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::{
        GraphBuilder,
        aesm::{Aesm, AesmConfig, Budget, Conduction, Growth, Protection, Reservoir, Wiring},
    },
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::ObservationEvent,
};

fn recipe() -> AesmConfig {
    AesmConfig {
        budget: Some(Budget {
            capacity: 100,
            initial: 80,
            refill: 10,
        }),
        reservoirs: vec![Reservoir {
            center: Position3D::ORIGIN,
            radius: 2.,
            budget: Budget {
                capacity: 64,
                initial: 50,
                refill: 5,
            },
            transfer: 4,
        }],
        growth: Some(Growth {
            min_arrivals: 1,
            confirmations: 1,
            ..Default::default()
        }),
        conduction: Some(Conduction {
            min_us: 100,
            ..Default::default()
        }),
        protection: Some(Protection {
            confirmations: 1,
            ..Default::default()
        }),
        wiring: Some(Wiring {
            confirmations: 2,
            ..Default::default()
        }),
        ..Default::default()
    }
}

#[test]
fn json_recipe_validates_versions_and_rejects_unknown_options() {
    let cfg = recipe();
    let data = serde_json::to_vec(&cfg).unwrap();
    let restored: AesmConfig = serde_json::from_slice(&data).unwrap();
    restored.validate().unwrap();
    assert_eq!(cfg, restored);
    let mut invalid = restored;
    invalid.version += 1;
    assert!(invalid.validate().is_err());
    let mut json = serde_json::to_value(&cfg).unwrap();
    json["growth"]["min_arrival"] = 1.into();
    assert!(serde_json::from_value::<AesmConfig>(json).is_err());
    let mut json = serde_json::to_value(&cfg).unwrap();
    json["reservoirs"][0]["center"]["w"] = 1.into();
    assert!(serde_json::from_value::<AesmConfig>(json).is_err());
    let mut json = serde_json::to_value(&cfg).unwrap();
    json["undocumented_option"] = true.into();
    assert!(serde_json::from_value::<AesmConfig>(json).is_err());
}

fn drive(a: &mut Aesm, start: u64) {
    for (time, cell, amount) in [(10, 0, 1.6), (310, 1, 0.8), (410, 2, 1.6)] {
        a.schedule_external_input(SimTime(start + time), NeuronId(cell), amount)
            .unwrap();
    }
}

fn first_window() -> Aesm {
    let mut graph = Network::new();
    for i in 0..3 {
        let params = NeuronConfig {
            threshold: 1.,
            reset_potential: 0.,
            resting_potential: 0.,
            membrane_tau_us: 4_000.,
            refractory_period_us: 50,
            ..Default::default()
        };
        graph
            .add_neuron(
                Neuron::new(
                    NeuronId(i),
                    Position3D::new(i as f32 * 0.1, 0., 0.),
                    Polarity::Excitatory,
                    None,
                    params,
                    SimTime::ZERO,
                )
                .unwrap(),
            )
            .unwrap();
    }
    graph
        .add_synapse(
            Synapse::new(
                SynapseId(0),
                NeuronId(0),
                NeuronId(1),
                Weight::new(0.48).unwrap(),
                250,
                true,
            )
            .unwrap(),
        )
        .unwrap();
    let mut a = GraphBuilder::new(
        graph,
        PairStdp::new(&LearningConfig::default()),
        RuntimeConfig::default(),
        5.,
    )
    .build_aesm(recipe())
    .unwrap();
    drive(&mut a, 0);
    // The second spike on edge 0 arrives in the next window, after a birth.
    a.schedule_external_input(SimTime(900), NeuronId(0), 1.6)
        .unwrap();
    let s = a.run_window(SimTime(1_000), true).unwrap().stats;
    assert_eq!((s.born, s.moved, s.formed), (1, 0, 1));
    assert!(s.transferred > 0 && s.weight_changes > 0);
    assert_eq!(a.cell(NeuronId(3)).unwrap().energy, Some(0));
    assert_eq!(a.trace(SynapseId(0)).unwrap().streak, 1);
    assert!(a.trace(SynapseId(0)).unwrap().hold > 0);
    assert!(a.network().incoming_synapse_ids(NeuronId(2)).is_empty());
    a.validate_checkpoint().unwrap();
    a
}

#[test]
fn postcard_preserves_messages_candidates_accounts_and_lineage() {
    let mut reference = first_window();
    let bytes = postcard::to_stdvec(&reference).unwrap();
    let mut restored: Aesm = postcard::from_bytes(&bytes).unwrap();
    restored.validate_checkpoint().unwrap();
    assert_eq!(bytes, postcard::to_stdvec(&restored).unwrap());
    assert!(
        restored
            .schedule_external_input(SimTime(1000), NeuronId(0), 1.)
            .is_err()
    );

    for start in [1_000, 2_000, 3_000, 4_000] {
        let end = SimTime(start + 1_000);
        drive(&mut reference, start);
        drive(&mut restored, start);
        let expected = reference.run_window(end, true).unwrap();
        let actual = restored.run_window(end, true).unwrap();
        assert_eq!(actual, expected);
        if start == 1_000 {
            assert!(actual.events.iter().any(|e| matches!(
                e,
                ObservationEvent::SynapticArrival {
                    time: SimTime(1_150),
                    synapse_id: SynapseId(0),
                    ..
                }
            )));
            // A second confirmation must act immediately after restoration.
            assert!(actual.stats.delay_changes > 0);
            assert!(
                restored
                    .network()
                    .incoming_synapses(NeuronId(2))
                    .unwrap()
                    .any(|edge| edge.pre() == NeuronId(0))
            );
        }
        restored.validate_checkpoint().unwrap();
        assert_eq!(restored.network(), reference.network());
        assert_eq!(
            restored.reservoir_balances(),
            reference.reservoir_balances()
        );
        assert_eq!(restored.cell(NeuronId(3)), reference.cell(NeuronId(3)));
        assert_eq!(restored.trace(SynapseId(0)), reference.trace(SynapseId(0)));
        assert_eq!(
            postcard::to_stdvec(&restored).unwrap(),
            postcard::to_stdvec(&reference).unwrap()
        );
    }
}

#[test]
fn truncation_and_a_valid_recipe_incompatible_with_saved_balances_are_rejected() {
    let a = first_window();
    let mut bytes = postcard::to_stdvec(&a).unwrap();
    assert!(postcard::from_bytes::<Aesm>(&bytes[..bytes.len() - 1]).is_err());
    // Replace just the embedded recipe with one valid in isolation.
    // Avoid relying on fixed byte offsets into the native simulation.
    let original = postcard::to_stdvec(a.config()).unwrap();
    let mut other = a.config().clone();
    other.budget = Some(Budget {
        capacity: 1,
        initial: 1,
        refill: 1,
    });
    other.validate().unwrap();
    let changed = postcard::to_stdvec(&other).unwrap();
    let offset = bytes
        .windows(original.len())
        .position(|w| w == original)
        .unwrap();
    let mut reduced = a.config().clone();
    reduced.growth.as_mut().unwrap().max_children = 0;
    let encoded = postcard::to_stdvec(&reduced).unwrap();
    bytes[offset..offset + original.len()].copy_from_slice(&encoded);
    let incompatible: Aesm = postcard::from_bytes(&bytes).unwrap();
    assert!(incompatible.validate_checkpoint().is_err());
    bytes[offset..offset + original.len()].copy_from_slice(&changed);
    let invalid: Aesm = postcard::from_bytes(&bytes).unwrap();
    assert_eq!(invalid.config(), &other);
    assert!(invalid.validate_checkpoint().is_err());
}

#[test]
fn legacy_fixed_state_continues_bit_for_bit() {
    let bytes = include_bytes!("../stationary/fixtures/fixed.bin");
    let mut old: Aesm = postcard::from_bytes(bytes).unwrap();
    old.validate_checkpoint().unwrap();
    assert_eq!(postcard::to_stdvec(&old).unwrap(), bytes);
    let cfg: AesmConfig =
        serde_json::from_slice(include_bytes!("../stationary/fixtures/fixed.json")).unwrap();
    assert_eq!(old.config(), &cfg);
    let new = serde_json::to_value(&cfg).unwrap();
    assert!(new.get("mobility").is_none());
    assert!(new["prices"].get("movement").is_none());
    for t in [1000, 2000, 3000, 4000] {
        drive(&mut old, t);
        let stats = old.run_window(SimTime(t + 1000), true).unwrap().stats;
        assert_eq!(stats.moved, 0);
    }
    old.validate_checkpoint().unwrap();
    assert_eq!(
        postcard::to_stdvec(&old).unwrap(),
        include_bytes!("../stationary/fixtures/continued.bin")
    );
}

#[test]
fn moving_states_are_never_silently_reinterpreted() {
    assert!(
        postcard::from_bytes::<Aesm>(include_bytes!("../stationary/fixtures/moving.bin")).is_err()
    );
    let json = include_bytes!("../stationary/fixtures/moving.json");
    assert!(serde_json::from_slice::<AesmConfig>(json).is_err());
    let mut cfg = serde_json::from_slice::<serde_json::Value>(json).unwrap();
    cfg["mobility"]["unknown"] = true.into();
    assert!(serde_json::from_value::<AesmConfig>(cfg).is_err());
}
