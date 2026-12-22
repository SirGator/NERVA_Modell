use nerva_qemu::{
    keyboard::Key,
    motor_decoder::{AdRule, MotorDecoder, decode_ad},
    signals::MotorPulse,
    test_world::{MotionWorld, PixelEnvironment},
};
fn pulse(key: Key, time: u64) -> MotorPulse {
    MotorPulse {
        channel: key.channel(),
        at_us: time,
        amplitude: 1.0,
    }
}

#[test]
fn timing_breaks_only_nonempty_count_ties_without_channel_order_bias() {
    let events = vec![
        pulse(Key::A, 40),
        pulse(Key::D, 20),
        pulse(Key::A, 80),
        pulse(Key::D, 90),
    ];
    assert_eq!(decode_ad(&events, 1, 100, AdRule::Count, 0).unwrap(), None);
    assert_eq!(
        decode_ad(&events, 1, 100, AdRule::CountThenFirstSpike, 0).unwrap(),
        Some(Key::D)
    );
    let swapped: Vec<_> = events
        .iter()
        .map(|p| {
            pulse(
                if p.channel == Key::A.channel() {
                    Key::D
                } else {
                    Key::A
                },
                p.at_us,
            )
        })
        .collect();
    assert_eq!(
        decode_ad(&swapped, 1, 100, AdRule::CountThenFirstSpike, 0).unwrap(),
        Some(Key::A)
    );
    let simultaneous = vec![pulse(Key::A, 20), pulse(Key::D, 20)];
    assert_eq!(
        decode_ad(&simultaneous, 1, 100, AdRule::CountThenFirstSpike, 0).unwrap(),
        None
    );
    let more_a = vec![pulse(Key::D, 20), pulse(Key::A, 30), pulse(Key::A, 40)];
    assert_eq!(
        decode_ad(&more_a, 1, 100, AdRule::CountThenFirstSpike, 0).unwrap(),
        Some(Key::A)
    );
}

#[test]
fn random_tie_control_is_balanced_and_never_creates_activity_from_silence() {
    let events = vec![pulse(Key::A, 20), pulse(Key::D, 20)];
    let mut a = 0;
    let mut d = 0;
    for draw in 0..100 {
        match decode_ad(&events, 1, 100, AdRule::RandomTie, draw).unwrap() {
            Some(Key::A) => a += 1,
            Some(Key::D) => d += 1,
            _ => panic!("tie was unresolved"),
        };
        assert_eq!(
            decode_ad(&[], 1, 100, AdRule::RandomTie, draw).unwrap(),
            None
        );
    }
    assert_eq!((a, d), (50, 50));
    assert!(decode_ad(&[pulse(Key::W, 20)], 1, 100, AdRule::Count, 0).is_err());
    assert!(decode_ad(&[pulse(Key::A, 0)], 1, 100, AdRule::Count, 0).is_err());
    assert!(decode_ad(&[pulse(Key::A, 101)], 1, 100, AdRule::Count, 0).is_err());
    assert!(
        decode_ad(
            &[MotorPulse {
                amplitude: f32::NAN,
                ..pulse(Key::A, 20)
            }],
            1,
            100,
            AdRule::Count,
            0
        )
        .is_err()
    );
}

#[test]
fn desktop_readout_resolves_keyboard_and_pointer_independently() {
    let mut decoder = MotorDecoder::new(100, 2).unwrap().with_timing_ties(true);
    let events = [
        pulse(Key::Numpad6, 10),
        pulse(Key::A, 20),
        pulse(Key::Numpad4, 25),
        pulse(Key::LeftShift, 30),
        pulse(Key::A, 40),
        pulse(Key::Numpad4, 50),
        pulse(Key::Numpad6, 60),
        pulse(Key::LeftShift, 65),
        pulse(Key::A, 70),
    ];
    assert_eq!(
        decoder.decode_keys(&events, 100).unwrap(),
        [Key::LeftShift, Key::A]
    );
    assert_eq!(decoder.desktop_keys(), [Key::LeftShift, Key::A, Key::Numpad6]);

    let ties = [
        pulse(Key::Numpad6, 120),
        pulse(Key::Numpad4, 120),
        pulse(Key::Escape, 130),
        pulse(Key::Numpad4, 140),
        pulse(Key::Numpad6, 145),
    ];
    decoder.decode_keys(&ties, 200).unwrap();
    assert!(decoder.desktop_keys().is_empty());

    let click = [pulse(Key::Numpad5, 210), pulse(Key::Numpad5, 220)];
    decoder.decode_keys(&click, 300).unwrap();
    assert_eq!(decoder.desktop_keys(), [Key::Numpad5]);
    decoder.decode_keys(&[], 400).unwrap();
    assert!(decoder.desktop_keys().is_empty());
}

#[test]
fn goal_free_world_allows_indefinite_motion_and_reversal_has_only_visual_effects() {
    let mut normal = MotionWorld::new(3, false).unwrap();
    let mut reversed = MotionWorld::new(3, true).unwrap();
    assert_eq!(normal.observe().unwrap(), reversed.observe().unwrap());
    normal.act(Some(Key::A)).unwrap();
    reversed.act(Some(Key::A)).unwrap();
    assert_ne!(normal.observe().unwrap(), reversed.observe().unwrap());
    for _ in 0..30 {
        normal.act(Some(Key::D)).unwrap();
    }
    let boundary = normal.observe().unwrap();
    normal.act(Some(Key::D)).unwrap();
    assert_eq!(boundary, normal.observe().unwrap());
    assert!(normal.act(Some(Key::Space)).is_err());
    assert!(MotionWorld::new(7, false).is_err());
}
