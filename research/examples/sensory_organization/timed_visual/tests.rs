use super::*;

#[test]
fn timing_changes_only_burst_delays_and_preserves_every_degree() -> Result<()> {
    let ref_cfg = Settings::default();
    let built = graph::build(18, &ref_cfg)?;
    for mode in [Timing::Mixed, Timing::Cross] {
        let other = graph::build(
            18,
            &Settings {
                timing: mode,
                ..ref_cfg.clone()
            },
        )?;
        let mut delta = 0;
        let mut balance = [0_i64; CELLS];
        for i in 0..graph::CONTACTS {
            let id = SynapseId(i as u64);
            let a = built.network().synapse(id).unwrap();
            let b = other.network().synapse(id).unwrap();
            assert_eq!(a.pre(), b.pre());
            assert_eq!(a.post(), b.post());
            assert_eq!(a.weight(), b.weight());
            assert_eq!(a.is_plastic(), b.is_plastic());
            if a.delay_us() != b.delay_us() {
                assert!((BURST..GATE).contains(&(a.pre().0 as usize)));
                assert!((GATE..RELAY).contains(&(a.post().0 as usize)));
                balance[a.pre().0 as usize] += a.delay_us() as i64 - b.delay_us() as i64;
                delta += 1;
            }
        }
        assert_eq!(balance, [0; CELLS]);
        assert_eq!(
            delta,
            if matches!(mode, Timing::Mixed) {
                512
            } else {
                1024
            }
        );
    }
    Ok(())
}

#[test]
fn practice_alone_can_disambiguate_reversed_visual_questions() -> Result<()> {
    let a: Vec<usize> = (0..24).collect();
    let b: Vec<usize> = (24..48).collect();
    let u: Vec<usize> = (48..72).collect();
    let v: Vec<usize> = (72..96).collect();
    for flip in [false, true] {
        let mut train = Vec::new();
        for _ in 0..24 {
            for (j, question) in [&a, &b].into_iter().enumerate() {
                let bit = j ^ usize::from(flip);
                train.push(json!({"cue":question,"frames":[{"at":2400+1200*bit,
                        "cue":if bit==0{&u}else{&v}}],"effect":bit}));
            }
        }
        let q = json!({"cue":a,"frames":[{"at":2400,"cue":u},{"at":3600,"cue":v}]});
        let study: Study = serde_json::from_value(json!({"seed":2,"timed_visual":{},
                                "lessons":train,"probes":[q,q]}))?;
        let r = run(study)?;
        assert_eq!(r["tests"][0], r["tests"][1]);
        let spikes = r["tests"][0]["spikes"].as_array().unwrap();
        let mut transmitted = Vec::new();
        for event in spikes {
            let cell = event[0].as_u64().unwrap() as usize;
            assert!(!(BELL..BURST).contains(&cell));
            if (CODE..MOTOR).contains(&cell) {
                transmitted.push(cell - CODE);
            }
        }
        assert_eq!(&transmitted, if flip { &v } else { &u });
    }
    Ok(())
}

#[test]
fn visual_checks_reject_inconsistent_schedule_and_invalid_targets() -> Result<()> {
    for x in [
        json!({"cue":[1,1],"effect":0}),
        json!({"cue":[1],"frames":[{"at":100,"cue":[1]}],"effect":1}),
        json!({"cue":[1],"effect":4}),
        json!({"cue":[],"frames":[{"at":6200,"cue":[3]}],"effect":1}),
    ] {
        let study: Study = serde_json::from_value(json!({"seed":2,"timed_visual":{},
            "lessons":[x],"probes":[{"cue":[]}]}))?;
        assert!(run(study).is_err());
    }
    assert!(
        serde_json::from_value::<Study>(json!({"seed":2,"timed_visual":{},
                "lessons":[],"probes":[{"cue":[],"effect":2}]}))
        .is_err()
    );
    Ok(())
}

#[test]
fn no_teacher_neurons_in_a_probe() -> Result<()> {
    let study: Study = serde_json::from_value(json!({"seed":1,"timed_visual":{},
        "lessons":[{"cue":[1,2],"effect":1}],"probes":[{"cue":[]},{"cue":[1,2]}]}))?;
    let out = run(study)?;
    assert_eq!(out["tests"][0]["spikes"], json!([]));
    assert_eq!(out["tests"][1]["changes"], json!([0, 0]));
    assert_eq!(out["contacts"], 15904);
    Ok(())
}
