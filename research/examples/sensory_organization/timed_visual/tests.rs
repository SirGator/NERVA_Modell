use super::*;
use nerva::core::Polarity;

fn regulated() -> Value {
    json!({"competition":{"span":0.08,"inhibition":0.75,"opposite":true},
           "threshold":1.08,"image":0.925,"drive":0.9,"support":0.58,
           "regulator":{"low":0.26,"high":0.54,"threshold":0.5,
           "veto":1.2,"primer":2.4,"collateral":4.5,"delay":50,"opposite":true,"learn":true}})
}

#[test]
fn regulatory_cells_receive_no_demonstration_and_preserve_the_old_network() -> Result<()> {
    let active = regulated();
    let mut matched = active.clone();
    matched.as_object_mut().unwrap().remove("regulator");
    let old = graph::build(31, &serde_json::from_value(matched)?)?;
    let new = graph::build(31, &serde_json::from_value(active)?)?;
    assert_eq!(new.network().neuron_count(), 675);
    assert_eq!(new.network().synapse_count(), 20160);
    for (i, s) in new.network().synapses().enumerate() {
        if i < graph::CONTACTS {
            let before = old.network().synapse(SynapseId(i as u64)).unwrap();
            assert_eq!(before.pre(), s.pre());
            assert_eq!(before.post(), s.post());
            assert_eq!(before.delay_us(), s.delay_us());
            assert_eq!(before.weight(), s.weight());
            assert_eq!(before.is_plastic(), s.is_plastic());
        } else {
            assert_eq!(s.is_plastic(), regulator::WEIGHTS.contains(&i));
            for id in [s.pre(), s.post()] {
                assert!(!(BELL..BURST).contains(&(id.0 as usize)));
            }
        }
    }
    Ok(())
}

#[test]
fn the_regional_choice_precedes_the_next_gate_even_when_the_queried_image_is_missing() -> Result<()>
{
    let questions = [(0..24).collect::<Vec<_>>(), (24..48).collect()];
    let image: Vec<_> = (48..72).collect();
    let schedule = |cfg: Value, w: usize| -> Result<Value> {
        let mut lessons = Vec::new();
        let mut probes = Vec::new();
        for i in 0..16 {
            for (j, q) in questions.iter().enumerate() {
                let bit = j ^ w;
                lessons
                    .push(json!({"cue":q,"frames":[{"at":2400+1200*bit,"cue":image}],"effect":1}));
                if i == 0 {
                    probes.push(json!({"cue":q,"frames":[{"at":3600-1200*bit,"cue":image}]}));
                }
            }
        }
        run(serde_json::from_value(
            json!({"seed":31,"timed_visual":cfg,"lessons":lessons,"probes":probes}),
        )?)
    };
    for w in 0..2 {
        let active = schedule(regulated(), w)?;
        let mut settings = regulated();
        settings["regulator"]["veto"] = json!(0.0);
        let cut = schedule(settings, w)?;
        assert_eq!(active["training"], cut["training"]);
        assert_eq!(active["weights"], cut["weights"]);
        let mut stop = regulated();
        stop["regulator"]["collateral"] = json!(0.0);
        let off = schedule(stop, w)?;
        assert!(
            off["weights"][2]
                .as_array()
                .unwrap()
                .iter()
                .all(|v| v.as_f64().unwrap() < 0.00011)
        );
        for q in 0..2 {
            let get = |r: &Value| {
                r["tests"][q]["spikes"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .filter(|s| s[1] == 7351)
                    .map(|s| s[0].as_u64().unwrap())
                    .collect::<Vec<_>>()
            };
            assert_eq!(get(&active), vec![672 + (q ^ w) as u64]);
            assert!(get(&off).is_empty());
        }
    }
    Ok(())
}

#[test]
fn lateral_inhibition_changes_targets_but_preserves_every_degree() -> Result<()> {
    let make = |opposite| {
        graph::build(
            31,
            &Settings {
                competition: Some(Competition {
                    span: 0.21,
                    inhibition: 0.85,
                    opposite,
                }),
                ..Default::default()
            },
        )
    };
    let cross = make(true)?;
    let same = make(false)?;
    let mut shifted = 0;
    let mut counts = [0_i32; CELLS];
    for cell in GATE..RELAY {
        let neuron = cross.network().neuron(NeuronId(cell as u64)).unwrap();
        let offset = (cell - GATE) % 16;
        assert_eq!(neuron.polarity() == Polarity::Inhibitory, offset >= 8);
        assert!((neuron.threshold() - (1.175 + 0.03 * (offset % 8) as f32)).abs() < 1e-6);
    }
    for j in 0..graph::CONTACTS {
        let id = SynapseId(j as u64);
        let a = cross.network().synapse(id).unwrap();
        let b = same.network().synapse(id).unwrap();
        assert_eq!(a.post(), b.post());
        assert_eq!(a.delay_us(), b.delay_us());
        assert_eq!(a.weight(), b.weight());
        assert_eq!(a.is_plastic(), b.is_plastic());
        if a.pre() != b.pre() {
            let source = a.pre().0 as usize;
            let dst = a.post().0 as usize;
            assert!((GATE..RELAY).contains(&source));
            assert!((RELAY..CODE).contains(&dst));
            assert_eq!(
                cross.network().neuron(a.pre()).unwrap().polarity(),
                Polarity::Inhibitory
            );
            assert_ne!((source - GATE) / 16, (dst - RELAY) / 128);
            assert_eq!(source ^ 16, b.pre().0 as usize);
            counts[source] += 1;
            counts[b.pre().0 as usize] -= 1;
            shifted += 1;
        }
    }
    assert_eq!(counts, [0; CELLS]);
    assert_eq!(shifted, 2048);
    Ok(())
}

#[test]
fn reject_invalid_competition_before_training() {
    for (threshold, span, inhibition) in [
        (0.8, 1.5, 0.7),
        (1., -0.1, 0.7),
        (1.2, 0.2, 1.7),
        (2.9, 0.5, 0.7),
    ] {
        let cfg = Settings {
            threshold,
            competition: Some(Competition {
                span,
                inhibition,
                opposite: true,
            }),
            ..Default::default()
        };
        assert!(graph::build(0, &cfg).is_err());
    }
}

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
fn resume_the_complete_state_across_practice_and_read_only_probes() -> Result<()> {
    let path = crate::state::scratch("visual");
    let save = Files {
        load: None,
        save: Some(path.clone()),
    };
    let load = Files {
        load: Some(path.clone()),
        save: None,
    };
    let q: Vec<_> = (0..24).collect();
    let a: Vec<_> = (24..48).collect();
    let b: Vec<_> = (48..72).collect();
    let item = json!({"cue":q,"frames":[{"at":2400,"cue":a}],"effect":1});
    let panel = json!([{"cue":q,"frames":[{"at":2400,"cue":a},{"at":3600,"cue":b}]},{"cue":[]}]);
    let job = |n: usize| json!({"seed":17,"timed_visual":{},"lessons":vec![item.clone();n],"probes":panel});
    let full = run(serde_json::from_value(job(24))?)?;
    let early = evaluate(serde_json::from_value(job(12))?, &save)?;
    assert_ne!(early["weights"], full["weights"]);
    let recalled = evaluate(serde_json::from_value(job(0))?, &load)?;
    assert_eq!(recalled["tests"], early["tests"]);
    let later = evaluate(serde_json::from_value(job(12))?, &load)?;
    assert_eq!(later["tests"], full["tests"]);
    assert_eq!(later["weights"], full["weights"]);
    assert_eq!(
        later["training"].as_array().unwrap().as_slice(),
        &full["training"].as_array().unwrap()[12..]
    );
    let mut changed = job(0);
    changed["seed"] = json!(18);
    assert!(evaluate(serde_json::from_value(changed)?, &load).is_err());
    let mut changed = job(0);
    changed["timed_visual"]["rate"] = json!(0.003);
    assert!(evaluate(serde_json::from_value(changed)?, &load).is_err());
    std::fs::remove_file(path)?;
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
