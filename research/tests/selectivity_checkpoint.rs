//! Strict JSON recipes and a live, binary development checkpoint.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::{
        GraphBuilder,
        aesm::{
            AesmConfig, BirthContacts, Budget, ContactCompetition, DevelopingTissue,
            DevelopmentPlan, EntryWeight, Growth, Wiring, WiringGate,
        },
    },
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::ObservationEvent,
};

fn config() -> AesmConfig {
    AesmConfig {
        weight_plasticity: false,
        budget: Some(Budget::default()),
        wiring: Some(Wiring {
            max_in: 2,
            radius: 0.9,
            confirmations: 2,
            prune_after: 2,
            delay_us: 100,
            weight: 0.8,
            window_us: 500,
        }),
        growth: Some(Growth::default()),
        ..Default::default()
    }
}

fn plan() -> DevelopmentPlan {
    DevelopmentPlan {
        competition: Some(ContactCompetition::MatchedRandom { seed: 7871 }),
        entry_weight: EntryWeight::InputShare,
        birth_contacts: Some(BirthContacts {
            count: 3,
            active_only: true,
            radius: 0.9,
        }),
        ..Default::default()
    }
}

#[test]
fn json_and_postcard_round_trip_all_weight_modes() {
    for entry_weight in [
        EntryWeight::Full,
        EntryWeight::FixedDivisor(4.try_into().unwrap()),
        EntryWeight::InputShare,
    ] {
        let p = DevelopmentPlan {
            entry_weight,
            ..plan()
        };
        p.validate(&config()).unwrap();
        let json = serde_json::to_string(&p).unwrap();
        let binary = postcard::to_stdvec(&p).unwrap();
        assert_eq!(serde_json::from_str::<DevelopmentPlan>(&json).unwrap(), p);
        assert_eq!(postcard::from_bytes::<DevelopmentPlan>(&binary).unwrap(), p);
    }
}

#[test]
fn malformed_or_unsupported_plans_are_rejected() {
    let encoded = serde_json::to_value(plan()).unwrap();
    for path in ["", "/competition/MatchedRandom", "/birth_contacts"] {
        let mut bad = encoded.clone();
        bad.pointer_mut(path).unwrap()["unknown"] = serde_json::json!(true);
        assert!(serde_json::from_value::<DevelopmentPlan>(bad).is_err());
    }
    let mut bad = encoded;
    bad["entry_weight"] = serde_json::json!({"FixedDivisor":0});
    assert!(serde_json::from_value::<DevelopmentPlan>(bad).is_err());
    assert!(
        DevelopmentPlan {
            version: 2,
            ..plan()
        }
        .validate(&config())
        .is_err()
    );
    assert!(
        plan()
            .validate(&AesmConfig {
                growth: None,
                ..config()
            })
            .is_err()
    );
    assert!(
        plan()
            .validate(&AesmConfig {
                wiring: None,
                ..config()
            })
            .is_err()
    );
    let mut disabled = config();
    disabled.wiring.as_mut().unwrap().prune_after = 0;
    assert!(plan().validate(&disabled).is_err());
    let mut entry_only = DevelopmentPlan {
        entry_weight: EntryWeight::InputShare,
        ..Default::default()
    };
    assert!(entry_only.validate(&AesmConfig::default()).is_err());
    entry_only.entry_weight = EntryWeight::Full;
    entry_only.validate(&AesmConfig::default()).unwrap();
}

// 3 -> 4 is dormant. 5 -> 4 has an impulse in flight across the
// checkpoint. 1 and 2 have one observation each before the gates open.
fn checkpoint(p: DevelopmentPlan) -> DevelopingTissue {
    let mut net = Network::new();
    for i in 1..=5 {
        let params = NeuronConfig {
            threshold: 1.,
            resting_potential: 0.,
            reset_potential: 0.,
            refractory_period_us: 50,
            ..Default::default()
        };
        net.add_neuron(
            Neuron::new(
                NeuronId(i),
                Position3D::ORIGIN,
                Polarity::Excitatory,
                None,
                params,
                SimTime::ZERO,
            )
            .unwrap(),
        )
        .unwrap();
    }
    for (id, source, w) in [(10, 3, 0.5), (11, 5, 0.1)] {
        net.add_synapse(
            Synapse::new(
                SynapseId(id),
                NeuronId(source),
                NeuronId(4),
                Weight::new(w).unwrap(),
                200,
                true,
            )
            .unwrap(),
        )
        .unwrap();
    }
    let mut s = GraphBuilder::new(
        net,
        PairStdp::new(&LearningConfig::default()),
        RuntimeConfig::default(),
        5.,
    )
    .build_aesm(config())
    .unwrap()
    .with_development(p)
    .unwrap();
    stimulate(&mut s, 0);
    s.schedule_external_input(SimTime(950), NeuronId(5), 2.)
        .unwrap();
    let r = s
        .run_controlled_window(SimTime(1000), true, WiringGate::CLOSED)
        .unwrap();
    assert_eq!(
        (r.stats.arrivals, r.stats.formed, r.stats.pruned),
        (0, 0, 0)
    );
    assert_eq!(s.trace(SynapseId(10)).unwrap().idle, 1);
    s.validate_checkpoint().unwrap();
    s
}

fn stimulate(s: &mut DevelopingTissue, t: u64) {
    for (id, dt) in [(1, 100), (2, 300), (4, 400)] {
        s.schedule_external_input(SimTime(t + dt), NeuronId(id), 2.)
            .unwrap();
    }
}

#[test]
fn live_restart_keeps_competition_evidence_pending_input_and_weight_policy() {
    let fixed = DevelopmentPlan {
        competition: Some(ContactCompetition::ClosestArrival),
        entry_weight: EntryWeight::FixedDivisor(4.try_into().unwrap()),
        ..plan()
    };
    for (p, weight) in [(plan(), 0.25), (fixed, 0.125)] {
        let mut reference = checkpoint(p);
        let bytes = postcard::to_stdvec(&reference).unwrap();
        assert!(postcard::from_bytes::<DevelopingTissue>(&bytes[..bytes.len() - 1]).is_err());
        let mut restored: DevelopingTissue = postcard::from_bytes(&bytes).unwrap();
        restored.validate_checkpoint().unwrap();
        assert_eq!(*restored.plan(), p);
        assert_eq!(postcard::to_stdvec(&restored).unwrap(), bytes);
        for start in [1000, 2000, 3000, 4000] {
            stimulate(&mut reference, start);
            stimulate(&mut restored, start);
            let end = SimTime(start + 1000);
            let r = restored.run_window(end, true).unwrap();
            assert_eq!(r, reference.run_window(end, true).unwrap());
            if start == 1000 {
                assert!(r.events.iter().any(|e| matches!(
                    e,
                    ObservationEvent::SynapticArrival {
                        time: SimTime(1150),
                        synapse_id: SynapseId(11),
                        ..
                    }
                )));
                assert_eq!((r.stats.formed, r.stats.pruned), (1, 1));
                assert!(restored.trace(SynapseId(10)).is_none());
                let new = restored.network().synapse(SynapseId(12)).unwrap();
                assert_eq!(new.weight().get(), weight);
                if p == fixed {
                    assert_eq!(new.pre(), NeuronId(2));
                }
            }
            restored.validate_checkpoint().unwrap();
            assert_eq!(restored.network(), reference.network());
            assert_eq!(
                postcard::to_stdvec(&restored).unwrap(),
                postcard::to_stdvec(&reference).unwrap()
            );
        }
    }
}

#[test]
fn checkpoint_validates_embedded_plan_after_decoding() {
    let s = checkpoint(plan());
    let mut bytes = postcard::to_stdvec(&s).unwrap();
    let valid = postcard::to_stdvec(s.plan()).unwrap();
    let invalid = postcard::to_stdvec(&DevelopmentPlan {
        version: 2,
        ..plan()
    })
    .unwrap();
    assert_eq!(valid.len(), invalid.len());
    assert!(bytes.starts_with(&valid));
    bytes[..valid.len()].copy_from_slice(&invalid);
    let restored: DevelopingTissue = postcard::from_bytes(&bytes).unwrap();
    assert!(restored.validate_checkpoint().is_err());
}
