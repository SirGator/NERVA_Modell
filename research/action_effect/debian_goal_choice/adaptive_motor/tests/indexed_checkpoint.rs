include!("../src/main.rs");

#[test]
fn four_port_checkpoint_preserves_routed_continuation() {
    let path_run =
        std::env::temp_dir().join(format!("nerva-four-port-test-{}", std::process::id()));
    std::fs::create_dir(&path_run).unwrap();
    struct Scratch(PathBuf);
    impl Drop for Scratch {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }
    let scratch = Scratch(path_run);
    let groups = GroupMap::Indexed((0..4).map(|p| std::array::from_fn(|i| p + 4 * i)).collect());
    let tonic = vec![(120, 0), (180, 2), (192, 4)];
    let exercise = |session: &mut Option<Session>, number: usize| {
        let proposal = request(
            session,
            Request::Propose {
                tonic: tonic.clone(),
            },
        )
        .unwrap();
        let pulses = if number.is_multiple_of(3) {
            vec![]
        } else {
            vec![(140, 3)]
        };
        let feedback = request(
            session,
            Request::Feedback {
                motor: Action::Indexed(number % 4),
                pulses,
            },
        )
        .unwrap();
        (proposal, feedback)
    };
    let mut original = None;
    request(
        &mut original,
        Request::Init {
            seed: 95251,
            mode: Mode::Local,
            motor_groups: groups.clone(),
            effect_protection: EffectProtection::LocalReserve,
            motor_feature_input: MotorFeatureInput::Direct,
        },
    )
    .unwrap();
    for step in 1..=12 {
        exercise(&mut original, step);
    }
    let path = scratch.0.join("state.bin");
    let saved = request(
        &mut original,
        Request::Save {
            path: path.clone(),
            expected_completed: 12,
        },
    )
    .unwrap();
    assert_eq!(saved["cells"], 43_913);
    assert_eq!(saved["contacts"], 155_552);
    let resume = |motor_feature_input| Request::Resume {
        path: path.clone(),
        seed: 95251,
        mode: Mode::Local,
        motor_groups: groups.clone(),
        effect_protection: EffectProtection::LocalReserve,
        motor_feature_input,
        expected_completed: 12,
        checkpoint_hash: saved["checkpoint_hash"].as_str().unwrap().to_owned(),
    };
    let mut restored = None;
    assert!(request(&mut restored, resume(MotorFeatureInput::All)).is_err());
    assert!(restored.is_none());
    request(&mut restored, resume(MotorFeatureInput::Direct)).unwrap();
    for step in 13..=28 {
        assert_eq!(exercise(&mut original, step), exercise(&mut restored, step));
    }
    for (index, subject) in [&mut original, &mut restored].into_iter().enumerate() {
        request(
            subject,
            Request::Save {
                path: scratch.0.join(format!("final-{index}.bin")),
                expected_completed: 28,
            },
        )
        .unwrap();
    }
    assert_eq!(
        std::fs::read(scratch.0.join("final-0.bin")).unwrap(),
        std::fs::read(scratch.0.join("final-1.bin")).unwrap()
    );
}
