include!("../src/main.rs");

#[test]
fn causal_probes_preserve_the_serialized_parent_state() {
    let mut subject = None;
    let groups = GroupMap::Indexed(vec![
        std::array::from_fn(|i| i * 2),
        std::array::from_fn(|i| i * 2 + 1),
    ]);
    request(
        &mut subject,
        Request::Init {
            seed: 94_621,
            mode: Mode::Local,
            motor_groups: groups,
            effect_protection: EffectProtection::LocalReserve,
            motor_feature_input: MotorFeatureInput::All,
        },
    )
    .unwrap();
    let tonic = vec![(100, 0), (180, 2)];
    for _ in 0..5 {
        request(
            &mut subject,
            Request::Propose {
                tonic: tonic.clone(),
            },
        )
        .unwrap();
        request(
            &mut subject,
            Request::Feedback {
                motor: Action::Indexed(1),
                pulses: Vec::new(),
            },
        )
        .unwrap();
    }

    let snapshot = |session: &Session| {
        postcard::to_stdvec(&(
            &session.brain,
            &session.groups,
            session.mode,
            session.opportunity,
            session.pending,
            session.failed,
        ))
        .unwrap()
    };
    let parent_before = snapshot(subject.as_ref().unwrap());
    let ordinary = request(
        &mut subject,
        Request::Probe {
            tonic: tonic.clone(),
            cut_brakes: false,
            cut_features: None,
        },
    )
    .unwrap();
    let cut = request(
        &mut subject,
        Request::Probe {
            tonic: tonic.clone(),
            cut_brakes: true,
            cut_features: None,
        },
    )
    .unwrap();
    assert_eq!(ordinary["brakes"], cut["brakes"]);
    assert_ne!(ordinary["spikes"], cut["spikes"]);
    for path in [brain::FeaturePath::Direct, brain::FeaturePath::Coincidence] {
        let cut = request(
            &mut subject,
            Request::Probe {
                tonic: tonic.clone(),
                cut_brakes: false,
                cut_features: Some(path),
            },
        )
        .unwrap();
        assert_eq!(ordinary["features"], cut["features"]);
    }
    assert!(
        parent_before == snapshot(subject.as_ref().unwrap()),
        "read-only probes modified the parent session"
    );
}
