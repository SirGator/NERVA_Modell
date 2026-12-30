use super::*;
use engine::drive;
use std::collections::BTreeSet;

fn plan(parts: usize, bridges: usize) -> Layout {
    Layout {
        parts,
        bridges,
        ..Layout::default()
    }
}

#[test]
fn motor_guard_uses_only_completed_lessons_and_releases_diagnostic_weights() -> Result<()> {
    let a = (0..24).collect::<Vec<_>>();
    let b = (16..40).collect::<Vec<_>>();
    let mut study = json!({
        "seed":813,"layout":{"parts":2,"bridges":3},
        "settings":{"prime":2400,"motor_refractory":4900,"eye":0.42,"horizontal":0.14,
                    "motor":0.06,"rate":0.024,"eye_plastic":false},
        "lessons":[{"cue":a,"effect":1},{"cue":b,"effect":0},{"cue":a,"effect":2}],
        "probes":[{"cue":a},{"cue":b},{"cue":[]}],"at":[0,2,3],
        "partition":{"after":2,"learning":"both","compare":[3],"by_change":true,
                     "guard":{"since":1,"kind":"decreased"}}
    });
    let x = run(serde_json::from_value(study.clone())?)?;
    let positions = x["guard"]["selected"].as_array().unwrap();
    assert!(!positions.is_empty());
    for i in positions {
        let j = i.as_u64().unwrap() as usize;
        assert!(
            x["guard"]["past"][j].as_f64().unwrap() > x["guard"]["at_split"][j].as_f64().unwrap()
        );
        assert_eq!(
            x["guard"]["at_split"][j],
            x["series"][2]["guarded_motor"][j]
        );
    }
    let crosses = &x["series"][2]["cross"];
    assert_eq!(crosses["release"], x["series"][2]["responses"]);
    assert_eq!(crosses["old_both"], x["series"][1]["responses"]);
    assert!(crosses["old_increased"].is_array() && crosses["old_decreased"].is_array());
    study["lessons"][2]["effect"] = json!(0);
    study["probes"] = json!([{"cue":[]}]);
    let altered = run(serde_json::from_value(study.clone())?)?;
    assert_eq!(x["guard"], altered["guard"]);
    study["partition"]["guard"]["since"] = json!(2);
    assert!(run(serde_json::from_value(study)?).is_err());
    Ok(())
}

#[test]
fn restored_contact_classes_leave_training_intact() -> Result<()> {
    let a = (0..24).collect::<Vec<_>>();
    let b = (16..40).collect::<Vec<_>>();
    let mut study = json!({
        "seed":813,"layout":{"parts":2,"bridges":3},
        "settings":{"prime":2400,"motor_refractory":4900,"eye":0.42,"horizontal":0.14,
                    "motor":0.06,"rate":0.024,"eye_plastic":false},
        "lessons":[{"cue":a,"effect":1},{"cue":b,"effect":0},{"cue":a,"effect":2}],
        "probes":[{"cue":a},{"cue":b},{"cue":[]}],"at":[0,1,2,3]
    });
    let original = run(serde_json::from_value(study.clone())?)?;
    for mode in ["both", "motor", "inner", "neither"] {
        study["partition"] = json!({"after":1,"compare":[2,3],"learning":mode});
        let run = run(serde_json::from_value(study.clone())?)?;
        assert_eq!(run["series"][1], original["series"][1]);
        for i in [2, 3] {
            let t = &run["series"][i];
            assert_eq!(t["responses"], t["cross"]["release"]);
            if mode == "both" {
                assert_eq!(t["responses"], original["series"][i]["responses"]);
                assert_eq!(t["change"], original["series"][i]["change"]);
                assert!(t["since_split"][2]["absolute"].as_f64().unwrap() > 0.);
            }
            if mode == "motor" || mode == "neither" {
                assert_eq!(t["responses"], t["cross"]["old_inner"]);
                assert_eq!(t["since_split"][0]["absolute"], json!(0.0));
            }
            if mode == "inner" || mode == "neither" {
                assert_eq!(t["responses"], t["cross"]["old_motor"]);
                assert_eq!(t["since_split"][2]["absolute"], json!(0.0));
            }
        }
    }
    for (after, compare) in [(0, vec![2]), (1, vec![1]), (1, vec![2, 2]), (3, vec![])] {
        study["partition"] = json!({"after":after,"compare":compare,"learning":"both"});
        assert!(run(serde_json::from_value(study.clone())?).is_err());
    }
    Ok(())
}

#[test]
fn learning_permissions_are_inferred_before_goal_and_probe_selection() -> Result<()> {
    let panel = (0..128).collect::<Vec<_>>();
    for rule in ["pair", "onset"] {
        let job = json!({"seed":211,"settings":{"eye":0.30,"outward":0.51},
            "layout":{"parts":4,"bridges":6,"route":"via","ports":"relay","timing":"interleaved"},
            "lessons":[{"cue":panel,"effect":2}],"probes":[{"cue":panel}], "at":[0,1],
            "calibration":{"rule":rule,"parts":[2,3],"inputs":[panel]}});
        let mut original = run(serde_json::from_value(job.clone())?)?;
        let mut changed = job.clone();
        changed["lessons"][0]["effect"] = json!(0);
        changed["probes"][0]["cue"] = json!([1, 2, 3]);
        let other = run(serde_json::from_value(changed)?)?;
        assert_eq!(other["calibrated"], original["calibrated"]);
        let ids = original
            .as_object_mut()
            .unwrap()
            .remove("calibrated")
            .unwrap();
        let contacts: Vec<usize> = serde_json::from_value(ids.clone())?;
        assert!(!contacts.is_empty());
        assert!(contacts.iter().all(|i| i / 12 >= 240 && i % 12 < 6));
        let mut replay = job.clone();
        replay["intervention"] = json!({"contacts":ids,"baseline":true,"practice":true,"at":[]});
        assert!(run(serde_json::from_value(replay.clone())?).is_err());
        replay.as_object_mut().unwrap().remove("calibration");
        assert_eq!(run(serde_json::from_value(replay)?)?, original);
        for invalid in [
            json!({"rule":rule,"inputs":[],"parts":[2,3]}),
            json!({"rule":rule,"inputs":[[0,0]],"parts":[2,3]}),
            json!({"rule":rule,"inputs":[[0,1]],"parts":[3,2]}),
        ] {
            let mut bad = job.clone();
            bad["calibration"] = invalid;
            assert!(run(serde_json::from_value(bad)?).is_err());
        }
    }
    Ok(())
}

#[test]
fn variable_part_sizes_preserve_the_complete_exchange_and_sign_budgets() -> Result<()> {
    for seed in [11, 229] {
        for split_at in [60, 80, 120, 160, 195, 240, 285, 320, 360, 400, 420] {
            for b in 0..=3 {
                let job = Layout {
                    split_at,
                    learning: vec![vec![true, false], vec![true, false]],
                    ..plan(2, b)
                };
                let (rows, stats) = wire(seed, &job)?;
                assert_eq!(stats.proposed, 8 * INNER * K);
                assert!(job.plastic(INNER - 1, split_at - 1));
                assert!(!job.plastic(0, split_at));
                let left = rows[..split_at]
                    .iter()
                    .flatten()
                    .filter(|&&s| s >= split_at)
                    .count();
                let right = rows[split_at..]
                    .iter()
                    .flatten()
                    .filter(|&&s| s < split_at)
                    .count();
                assert_eq!((left, right), (b * 240, b * 240));
            }
        }
    }
    let bad = Layout {
        split_at: 123,
        ..plan(2, 1)
    };
    assert!(wire(7, &bad).is_err());
    assert!(
        wire(
            7,
            &Layout {
                split_at: 120,
                ..plan(3, 1)
            }
        )
        .is_err()
    );
    let job = Layout {
        split_at: 120,
        ..plan(2, 3)
    };
    let mut sim = build(12, &recurrent(12, &job)?, &Settings::default(), &job)?;
    let sensors = (0..128).collect::<Vec<_>>();
    let reply = present(
        &mut sim,
        0,
        Stimulus {
            cue: &sensors,
            second: &[],
            frames: &[],
            after: 0,
            stagger: 0,
        },
        None,
        &job,
    )?;
    assert_eq!(reply.spikes, [120, 360]);
    assert_eq!(reply.inhibitory, [24, 72]);
    Ok(())
}

#[test]
fn same_slots_for_all_hemisphere_counts() -> Result<()> {
    for h in [1, 2, 3, 4, 6, 8, 16] {
        for b in [0, 1, 3, 6] {
            if h == 1 && b != 0 {
                continue;
            }
            for route in [Route::Ring, Route::Spread, Route::Reciprocal] {
                let spec = Layout {
                    route,
                    ..plan(h, b)
                };
                let rows = recurrent(91, &spec)?;
                let width = INNER / h;
                for (i, row) in rows.iter().enumerate() {
                    assert_eq!(row.iter().filter(|&&s| s / width != i / width).count(), b);
                    assert_eq!(row.iter().copied().collect::<BTreeSet<_>>().len(), K);
                    assert!(!row.contains(&i));
                    for (j, &s) in row.iter().enumerate() {
                        assert_eq!(inhibitory(s), inhibitory(i + j));
                    }
                }
            }
        }
    }
    assert!(recurrent(91, &plan(1, 1)).is_err());
    assert!(recurrent(91, &plan(5, 1)).is_err());
    assert!(
        recurrent(
            91,
            &Layout {
                route: Route::Pairs,
                ..plan(3, 1)
            }
        )
        .is_err()
    );
    Ok(())
}

#[test]
fn local_structure_never_changes_the_boundary() -> Result<()> {
    let base = recurrent(78, &plan(4, 3))?;
    for shape in [
        Tissue::Fields,
        Tissue::Layers,
        Tissue::Clusters,
        Tissue::Loop,
        Tissue::Center,
        Tissue::Fan,
    ] {
        for b in [0, 1, 3, 6] {
            let config = Layout {
                tissue: vec![Tissue::Mixed, Tissue::Mixed, shape, Tissue::Mixed],
                ..plan(4, b)
            };
            let rows = recurrent(78, &config)?;
            let regular = recurrent(
                78,
                &Layout {
                    regular: true,
                    ..config
                },
            )?;
            assert_ne!(rows, regular);
            for (i, row) in rows.iter().enumerate() {
                if (240..360).contains(&i) {
                    let field = i / 20;
                    let histogram = |r: &Row| {
                        let mut counts = [0; 24];
                        for &v in r {
                            counts[v / 20] += 1;
                        }
                        counts
                    };
                    let h = histogram(row);
                    assert_eq!(h, histogram(&regular[i]));
                    let mut expected = [0; 6];
                    for j in 0..K - b {
                        expected[shape.source(field - 12, j)] += 1;
                    }
                    assert_eq!(h[12..18], expected);
                    if b == 3 {
                        assert_eq!(row[9..], base[i][9..]);
                    }
                } else if b == 3 {
                    assert_eq!(*row, base[i]);
                }
            }
        }
    }
    Ok(())
}

#[test]
fn nominal_partitions_preserve_every_wire_and_report_randomization() -> Result<()> {
    let (flat, stats) = wire(72, &plan(1, 0))?;
    assert_eq!(stats.proposed, 8 * K * INNER);
    assert!((1..stats.proposed).contains(&stats.accepted));
    for parts in [2, 3, 4, 6, 8, 16] {
        let labels = Layout {
            labels_only: true,
            ..plan(parts, 0)
        };
        let (rows, trades) = wire(72, &labels)?;
        assert_eq!(rows, flat);
        assert_eq!(stats.accepted, trades.accepted);
        validate(&rows, &labels)?;
        assert!(
            wire(
                72,
                &Layout {
                    bridges: 1,
                    ..labels
                }
            )
            .is_err()
        );
        let (_, stats) = wire(72, &plan(parts, 3))?;
        assert_eq!(stats.proposed, 8 * (K - 3) * INNER);
    }
    let regular = Layout {
        regular: true,
        ..plan(2, 1)
    };
    assert_eq!(wire(72, &regular)?.1.proposed, 0);
    Ok(())
}

#[test]
fn transduction_and_motor_contacts_are_balanced() {
    let eye = eyes(1, Ports::Distributed);
    let mut counts = [0; EYE];
    for row in eye {
        assert_eq!(
            row.iter().copied().collect::<BTreeSet<_>>().len(),
            AFFERENTS
        );
        for id in row {
            counts[id] += 1;
        }
    }
    assert_eq!(counts, [30; EYE]);
    for pool in motors(1, Ports::Distributed).chunks_exact(POOL) {
        let sources = pool.iter().flatten().copied().collect::<BTreeSet<_>>();
        assert_eq!(sources, (0..INNER).collect());
        for row in pool {
            assert_eq!(row.iter().filter(|&&i| inhibitory(i)).count(), 12);
        }
    }
    assert_eq!((CELLS, CONTACTS), (640, 11520));
}

#[test]
fn compulsory_relays_keep_the_same_degree_at_every_observed_port() -> Result<()> {
    let rows = eyes(1, Ports::Relay);
    assert_eq!(rows, eyes(1, Ports::Core));
    let mut counts = [0; EYE];
    for (i, row) in rows.iter().enumerate() {
        assert_eq!(row.len(), if i < INNER / 2 { 16 } else { 0 });
        assert_eq!(row.len(), row.iter().collect::<BTreeSet<_>>().len());
        for &id in row {
            counts[id] += 1;
        }
    }
    assert_eq!(counts, [30; EYE]);
    let core = motors(1, Ports::Core);
    for (p, pool) in motors(1, Ports::Relay).chunks_exact(POOL).enumerate() {
        let mut totals = [0; INNER];
        for (j, row) in pool.iter().enumerate() {
            assert_eq!(row.iter().collect::<BTreeSet<_>>().len(), 60);
            assert_eq!(row.iter().filter(|&&id| inhibitory(id)).count(), 12);
            for (slot, &s) in row.iter().enumerate() {
                assert_eq!(s, core[p * POOL + j][slot] + INNER / 2);
                totals[s] += 1;
            }
        }
        assert_eq!(totals[..INNER / 2], [0; INNER / 2]);
        assert_eq!(totals[INNER / 2..], [2; INNER / 2]);
    }
    let cfg = Settings {
        eye: 0.36,
        horizontal: 0.1,
        motor: 0.14,
        outward: Some(0.55),
        inward: Some(0.1),
        ..Default::default()
    };
    let mut first = None;
    for route in [Route::Pairs, Route::Separate, Route::Via, Route::Cycle] {
        let layout = Layout {
            route,
            ports: Ports::Relay,
            ..plan(4, 6)
        };
        let rows = recurrent(1, &layout)?;
        let offsets = rows.iter().map(|r| r.map(|s| s % 120)).collect::<Vec<_>>();
        assert_eq!(first.get_or_insert_with(|| offsets.clone()), &offsets);
        let mut brain = build(1, &rows, &cfg, &layout)?;
        brain.freeze_learning();
        let r = drive(&mut brain, 0, &(0..24).collect::<Vec<_>>(), None, 4, 0)?;
        assert!(r.spikes[0] > 0 && r.spikes[1] > 0);
        if route == Route::Pairs {
            assert_eq!(r.motor, [0; OUTPUT]);
            assert_eq!(&r.spikes[2..], &[0, 0]);
        } else {
            assert!(r.spikes[2] > 0 && r.spikes[3] > 0);
            assert!(r.motor.iter().any(|&t| t != 0));
        }
    }
    Ok(())
}

#[test]
fn learning_restrictions_change_neither_the_graph_nor_the_input() -> Result<()> {
    let base = Layout {
        ports: Ports::Relay,
        route: Route::Via,
        ..plan(4, 6)
    };
    let mut restricted = base.clone();
    restricted.learning = vec![vec![true; 4]; 4];
    restricted.learning[0][2] = false;
    restricted.learning[1][2] = false;
    let rows = recurrent(91, &base)?;
    assert_eq!(rows, recurrent(91, &restricted)?);
    let cfg = Settings {
        eye: 0.31,
        outward: Some(0.52),
        horizontal: 0.1,
        ..Default::default()
    };
    let mut a = build(91, &rows, &cfg, &base)?;
    let mut b = build(91, &rows, &cfg, &restricted)?;
    let initial = weights(&a);
    assert_eq!(initial, weights(&b));
    let image = (0..24).collect::<Vec<_>>();
    for (i, row) in rows.iter().enumerate() {
        for (j, &s) in row.iter().enumerate() {
            assert_eq!(
                restricted.plastic(s, i),
                !((240..360).contains(&i) && j >= 6)
            );
        }
    }
    drive(&mut a, 0, &image, Some((1, &cfg)), 4, 0)?;
    drive(&mut b, 0, &image, Some((1, &cfg)), 4, 0)?;
    let (a, b) = (weights(&a), weights(&b));
    let ids = (240..360)
        .flat_map(|t| (6..K).map(move |j| t * K + j))
        .collect::<Vec<_>>();
    assert!(ids.iter().any(|&i| a[i] != initial[i]));
    assert!(ids.iter().all(|&i| b[i] == initial[i]));
    restricted.learning.pop();
    assert!(recurrent(91, &restricted).is_err());
    Ok(())
}

#[test]
fn receiver_timing_preserves_wiring_and_delay_totals() -> Result<()> {
    let layout = Layout {
        route: Route::Via,
        ports: Ports::Relay,
        ..plan(4, 6)
    };
    let base = recurrent(4, &layout)?;
    for timing in [Timing::Split, Timing::Reverse, Timing::Interleaved] {
        let design = Layout {
            timing,
            ..layout.clone()
        };
        assert_eq!(recurrent(4, &design)?, base);
        let mut counts = [0usize; 3];
        for i in 0..INNER {
            for j in 0..K {
                counts[match design.delay(i, j) {
                    240 => 0,
                    600 => 1,
                    960 => 2,
                    _ => unreachable!(),
                }] += 1;
            }
        }
        assert_eq!(counts, [720, 4320, 720]);
    }
    assert!(
        recurrent(
            4,
            &Layout {
                bridges: 3,
                ..layout.clone()
            }
        )
        .is_err()
    );
    assert!(recurrent(4, &Layout { parts: 2, ..layout }).is_err());
    Ok(())
}

#[test]
fn each_probe_is_a_frozen_fork_and_each_trial_has_a_real_pause() -> Result<()> {
    let config = plan(2, 3);
    let rows = recurrent(812, &config)?;
    let mut sim = build(812, &rows, &Settings::default(), &config)?;
    let cue = (0..24).collect::<Vec<_>>();
    let before = weights(&sim);
    let mut frozen = sim.diagnostic_fork()?;
    frozen.freeze_learning();
    let first = drive(&mut frozen, 0, &cue, None, 2, 0)?;
    let mut again = sim.diagnostic_fork()?;
    again.freeze_learning();
    assert_eq!(first, drive(&mut again, 0, &cue, None, 2, 0)?);
    assert_eq!(before, weights(&frozen));
    assert_eq!(sim.current_time().0, 0);
    drive(&mut sim, 0, &cue, Some((0, &Settings::default())), 2, 0)?;
    assert!(sim.current_time().0 < engine::WINDOW);
    assert!(drive(&mut sim, 0, &cue, Some((0, &Settings::default())), 2, 0).is_err());
    drive(&mut sim, 1, &cue, Some((0, &Settings::default())), 2, 0)?;
    assert_ne!(before, weights(&sim));
    let blank = drive(&mut sim, 2, &[], None, 2, 0)?;
    assert_eq!(blank.motor, [0; OUTPUT]);
    assert_eq!(blank.spikes, [0, 0]);
    assert!(drive(&mut sim, 3, &[1, 1], None, 2, 0).is_err());
    assert!(drive(&mut sim, 3, &[EYE], None, 2, 0).is_err());
    Ok(())
}

#[test]
fn afferent_delay_controls_match_every_input_and_total_time() -> Result<()> {
    for ports in [Ports::Distributed, Ports::Relay, Ports::Core] {
        for seed in 0..5 {
            let rows = eyes(seed, ports);
            for timing in [
                AfferentTiming::Midpoint,
                AfferentTiming::PerCell,
                AfferentTiming::PerContact,
            ] {
                let layout = Layout {
                    ports,
                    afferent_timing: timing,
                    spread_us: 1200,
                    matched_outputs: true,
                    ..plan(4, 6)
                };
                layout.width()?;
                let mut lengths = [0; EYE];
                let delay = layout.sensory_delays(&rows);
                for (r, ds) in rows.iter().zip(delay) {
                    assert_eq!(r.len(), ds.len());
                    let slow = ds.iter().filter(|&&d| d == 1550).count();
                    match timing {
                        AfferentTiming::PerCell => assert!(slow == 0 || slow == r.len()),
                        AfferentTiming::PerContact => assert_eq!(2 * slow, r.len()),
                        _ => assert!(ds.iter().all(|&d| d == 950)),
                    }
                    for (&e, d) in r.iter().zip(ds) {
                        lengths[e] += d;
                    }
                }
                assert_eq!(lengths, [950 * 30; EYE]);
                let output = layout.motor_inputs(seed);
                for pool in output.chunks_exact(POOL) {
                    assert_eq!(pool, &output[..POOL]);
                }
            }
        }
    }
    Ok(())
}

#[test]
fn timing_rule_leaves_initial_connectivity_and_spikes_unchanged() -> Result<()> {
    let l = plan(2, 3);
    let rows = recurrent(29001, &l)?;
    let a = Settings {
        eye: 0.42,
        prime: 2400,
        motor_refractory: 4900,
        ..Default::default()
    };
    let b = Settings {
        pair_tau: 16000.,
        ..a
    };
    let mut x = build(29001, &rows, &a, &l)?;
    let mut y = build(29001, &rows, &b, &l)?;
    assert_eq!(weights(&x), weights(&y));
    let cue = (0..24).collect::<Vec<_>>();
    assert_eq!(
        drive(&mut x, 0, &cue, Some((0, &a)), 2, 0)?,
        drive(&mut y, 0, &cue, Some((0, &b)), 2, 0)?
    );
    assert_ne!(weights(&x), weights(&y));
    Ok(())
}

#[test]
fn temporary_and_practice_interventions_use_independent_copies() -> Result<()> {
    let mut request = json!({
        "seed":29001, "layout":{"parts":4,"bridges":6,"ports":"relay","route":"via"},
        "settings":{"eye":0.31,"horizontal":0.1,"outward":0.55,"motor":0.14},
        "probes":[{"cue":(0..24).collect::<Vec<_>>()},{"cue":[]}],
        "lessons":[{"cue":(0..24).collect::<Vec<_>>(),"effect":2}],
        "at":[0,1]
    });
    let inspect = |v: &Value| run(serde_json::from_value(v.clone())?);
    let intact = inspect(&request)?;
    let ids = (240..480)
        .flat_map(|t| (6..K).map(move |k| t * K + k))
        .collect::<Vec<_>>();
    for training in [false, true] {
        request["intervention"] = json!({"contacts":ids,"practice":training,"at":[0,1]});
        let data = inspect(&request)?;
        for i in [0, 1] {
            let result = &data["series"][i];
            let cut = &result["intervention"];
            assert_eq!(cut["release"], result["responses"]);
            assert_eq!(cut["muted"][0]["motor"], json!(vec![0; OUTPUT]));
            assert_eq!(cut["muted"][0]["spikes"][2], 0);
            assert_eq!(cut["muted"][0]["spikes"][3], 0);
            assert_ne!(cut["release"][0]["motor"], cut["muted"][0]["motor"]);
            if !training || i == 0 {
                assert_eq!(intact["series"][i]["responses"], result["responses"]);
                assert_eq!(intact["series"][i]["change"], result["change"]);
            }
        }
        if training {
            assert_ne!(data["series"][1]["change"], intact["series"][1]["change"]);
        }
    }
    for ids in [vec![], vec![5, 5], vec![8, 2], vec![K * INNER]] {
        request["intervention"]["contacts"] = json!(ids);
        assert!(inspect(&request).is_err());
    }
    Ok(())
}

#[test]
fn locking_contact_weights_keeps_signal_transmission_unchanged() -> Result<()> {
    let panel: Vec<_> = (0..4)
        .map(|k| json!({"cue":(8*k..8*k+24).collect::<Vec<_>>()}))
        .collect();
    let lessons: Vec<_> = (0..8)
        .map(|k| json!({"cue":panel[k%4]["cue"],"effect":k%4}))
        .collect();
    let mut request = json!({"seed":29001, "layout":{"parts":2,"bridges":3},
        "settings":{"eye":0.45,"horizontal":0.17,"motor":0.14,"rate":0.08,"eye_plastic":false},
        "at":[0,8],"lessons":lessons,"probes":panel});
    let intact = run(serde_json::from_value(request.clone())?)?;
    assert!(
        intact["series"][1]["change"][0]["absolute"]
            .as_f64()
            .unwrap()
            > 0.
    );
    request["intervention"] = json!({"contacts":(0..K*INNER).collect::<Vec<_>>(),
            "practice":false,"baseline":true,"at":[0,8]});
    let acute = run(serde_json::from_value(request.clone())?)?;
    assert_eq!(
        acute["series"][1]["intervention"]["release"],
        intact["series"][1]["responses"]
    );
    assert_ne!(
        acute["series"][1]["intervention"]["initial"],
        intact["series"][1]["responses"]
    );
    request["intervention"]["practice"] = json!(true);
    let fixed = run(serde_json::from_value(request.clone())?)?;
    assert_eq!(fixed["series"][1]["change"][0]["absolute"], 0.);
    assert_eq!(
        fixed["series"][1]["intervention"]["initial"],
        fixed["series"][1]["responses"]
    );
    assert_eq!(
        fixed["series"][0]["responses"],
        intact["series"][0]["responses"]
    );
    request["settings"]["inner_plastic"] = json!(false);
    request.as_object_mut().unwrap().remove("intervention");
    let reference = run(serde_json::from_value(request)?)?;
    assert_eq!(
        fixed["series"][1]["responses"],
        reference["series"][1]["responses"]
    );
    Ok(())
}

#[test]
fn local_exchange_conserves_contact_slots_and_never_uses_effects() -> Result<()> {
    let panel: Vec<_> = (0..4)
        .map(|k| json!({"cue":(8*k..8*k+24).collect::<Vec<_>>()}))
        .collect();
    let lessons: Vec<_> = (0..12)
        .map(|k| json!({"cue":panel[k%4]["cue"],"effect":k%4}))
        .collect();
    let mut request = json!({"seed":29001, "layout":{"parts":4,"bridges":6,"ports":"relay","route":"via","timing":"interleaved"},
        "settings":{"eye":0.30,"horizontal":0.10,"outward":0.51,"motor":0.09,"rate":0.035,"eye_plastic":false},
        "at":[0,4,8,12],"lessons":lessons,"probes":panel,"inspect":true,"trace":true});
    let simulate = |r: &Value| run(serde_json::from_value(r.clone())?);
    let original = simulate(&request)?;
    request["development"] = json!({"rule":"sham","parts":[2,3],"at":[4,8],"quartets":40});
    let sham = simulate(&request)?;
    assert_eq!(sham["internal"], sham["developed"]);
    assert_eq!(sham["series"], original["series"]);
    assert_eq!(sham["practice_trace"], original["practice_trace"]);
    let mut distinct = BTreeSet::new();
    for rule in ["random", "synchronous", "shuffled", "leading", "coactive"] {
        request["development"]["rule"] = json!(rule);
        let output = simulate(&request)?;
        assert_eq!(output["internal"], original["internal"]);
        assert_eq!(output["series"][0], original["series"][0]);
        let mut selected = BTreeSet::new();
        let after: Vec<Row> = serde_json::from_value(output["developed"].clone())?;
        let prior: Vec<Row> = serde_json::from_value(output["internal"].clone())?;
        let layout: Layout = serde_json::from_value(request["layout"].clone())?;
        layout::validate(&after, &layout)?;
        for step in 0..2 {
            for q in 0..80 {
                let focus = &output["development"][step]["decisions"][q]["slots"];
                assert_eq!(focus, &sham["development"][step]["decisions"][q]["slots"]);
                for id in focus.as_array().unwrap() {
                    let id = id.as_u64().unwrap() as usize;
                    assert!(id / K >= 240 && id % K < 6 && selected.insert(id));
                }
            }
        }
        assert_eq!(selected.len(), 640);
        for id in 0..K * INNER {
            assert_eq!(
                after[id / K][id % K] != prior[id / K][id % K],
                selected.contains(&id)
            );
        }
        distinct.insert(after);
        if rule == "synchronous" {
            let mut other = request.clone();
            other["probes"] = json!([{"cue":[]}]);
            for lesson in other["lessons"].as_array_mut().unwrap() {
                lesson["effect"] = json!(0);
            }
            let changed = simulate(&other)?;
            assert_eq!(output["practice_trace"], changed["practice_trace"]);
            assert_eq!(output["development"], changed["development"]);
            assert_eq!(output["developed"], changed["developed"]);
        }
    }
    assert!(distinct.len() >= 3);
    for (field, val) in [
        ("quartets", json!(0)),
        ("quartets", json!(46)),
        ("parts", json!([0, 4])),
        ("at", json!([0, 4])),
        ("at", json!([2, 2])),
    ] {
        let mut other = request.clone();
        other["development"][field] = val;
        assert!(simulate(&other).is_err());
    }
    Ok(())
}

#[test]
fn timing_changes_only_the_requested_electrode_times() -> Result<()> {
    let mut image = Stimulus {
        cue: &[0, 4],
        second: &[1, 2],
        frames: &[],
        after: 700,
        stagger: 0,
    };
    assert_eq!(image.events()?, vec![(0, 0), (0, 4), (700, 1), (700, 2)]);
    image.after = 0;
    let flat = image.events()?;
    std::mem::swap(&mut image.cue, &mut image.second);
    assert_eq!(image.events()?, flat);
    image.second = &[1, 3];
    assert!(image.events().is_err());
    image.second = &[3, 5];
    image.stagger = 1;
    assert!(image.events().is_err());
    image.stagger = 0;
    image.after = 2700;
    let layout = plan(1, 0);
    let mut sim = build(9, &recurrent(9, &layout)?, &Settings::default(), &layout)?;
    assert!(
        present(
            &mut sim,
            0,
            image,
            Some(Teaching {
                effect: Some(1),
                settings: &Settings::default()
            }),
            &layout
        )
        .is_err()
    );
    assert_eq!(sim.pending_event_count(), 0);
    Ok(())
}

#[test]
fn repeated_sensory_contacts_must_fire_at_both_scheduled_times() -> Result<()> {
    let layout = plan(2, 1);
    let rows = recurrent(54, &layout)?;
    let mut ordinary = build(54, &rows, &Settings::default(), &layout)?;
    let config = Settings {
        eye_refractory: 300,
        ..Settings::default()
    };
    let mut fast = build(54, &rows, &config, &layout)?;
    let frame = |after| Stimulus {
        cue: &[3, 5, 6],
        second: &[1, 3, 5],
        frames: &[],
        after,
        stagger: 0,
    };
    assert!(present(&mut ordinary, 0, frame(1200), None, &layout).is_err());
    assert!(
        present(
            &mut fast,
            0,
            frame(200),
            Some(Teaching {
                effect: Some(0),
                settings: &config
            }),
            &layout
        )
        .is_err()
    );
    assert!(present(&mut fast, 0, frame(0), None, &layout).is_err());
    assert_eq!(fast.pending_event_count(), 0);
    let result = present(&mut fast, 0, frame(1200), None, &layout)?;
    assert_eq!(result.extra, 0);
    for (i, n) in [(1, 1), (3, 2), (5, 2), (6, 1), (7, 0)] {
        assert_eq!(
            fast.network()
                .neuron(nerva::core::NeuronId(i))
                .unwrap()
                .spike_count(),
            n
        );
    }
    assert!(
        build(
            54,
            &rows,
            &Settings {
                eye_refractory: 0,
                ..config
            },
            &layout
        )
        .is_err()
    );
    Ok(())
}

#[test]
fn recording_activations_does_not_change_the_circuit() -> Result<()> {
    let cue = (0..24).collect::<Vec<_>>();
    let mut job = json!({"seed":4,"layout":{"parts":2,"bridges":3},
                         "at":[0,1],"probes":[{"cue":cue},{"cue":[]}],
                         "settings":{"eye":0.44},"lessons":[{"cue":cue,"effect":2}]});
    let regular = run(serde_json::from_value(job.clone())?)?;
    job["trace"] = json!(true);
    let mut observed = run(serde_json::from_value(job)?)?;
    let trace = observed
        .as_object_mut()
        .unwrap()
        .remove("practice_trace")
        .unwrap();
    assert_eq!(trace[0], observed["series"][0]["responses"][0]["trace"]);
    assert!(!trace[0].as_array().unwrap().is_empty());
    for step in observed["series"].as_array_mut().unwrap() {
        for r in step["responses"].as_array_mut().unwrap() {
            r.as_object_mut().unwrap().remove("trace");
        }
    }
    assert_eq!(regular, observed);
    Ok(())
}

#[test]
fn two_delay_scales_are_balanced_at_every_receptor() -> Result<()> {
    for ports in [Ports::Distributed, Ports::Relay] {
        let wires = eyes(9021, ports);
        for mode in [AfferentTiming::PerCell, AfferentTiming::PerContact] {
            let layout = Layout {
                ports,
                afferent_timing: mode,
                spread_us: 1200,
                second_spread_us: 2400,
                ..plan(4, 6)
            };
            layout.width()?;
            let mut histogram = [[0; 3]; EYE];
            let times = layout.sensory_delays(&wires);
            assert_eq!(times.len(), INNER);
            for (row, delays) in wires.iter().zip(times) {
                assert_eq!(row.len(), delays.len());
                if mode == AfferentTiming::PerContact {
                    assert_eq!(delays.iter().filter(|&&d| d == 350).count(), row.len() / 2);
                } else {
                    assert!(delays.windows(2).all(|p| p[0] == p[1]));
                }
                for (&i, t) in row.iter().zip(delays) {
                    histogram[i][match t {
                        350 => 0,
                        1550 => 1,
                        2750 => 2,
                        _ => panic!("invalid delay"),
                    }] += 1;
                }
            }
            assert_eq!(histogram, [[15, 7, 8]; EYE]);
        }
    }
    Ok(())
}

#[test]
fn arbitrary_frame_roles_are_absent_from_the_sensory_schedule() -> Result<()> {
    assert!(serde_json::from_str::<Frame>(r#"{"cue":[1],"at":100,"label":2}"#).is_err());
    let response = |times: &[u64]| -> Result<Value> {
        let frames = times
            .iter()
            .map(|&at| json!({"at":at,"cue":[0,3,7]}))
            .collect::<Vec<_>>();
        let panel = json!({"cue":[0,3,4],"frames":frames});
        run(serde_json::from_value(
            json!({"seed":17,"layout":{"parts":1,"bridges":0},
            "settings":{"eye_refractory":300},"probes":[panel],"lessons":[{"cue":[0,3,4],"frames":frames,"effect":2}],"at":[0,1]}),
        )?)
    };
    response(&[600, 1200, 1800, 2400])?;
    for times in [
        [400, 470],
        [400, 400],
        [1000, 700],
        [0, 900],
        [800, 2600],
        [400, 11000],
    ] {
        assert!(response(&times).is_err());
    }
    Ok(())
}

#[test]
fn probes_do_not_accept_a_motor_label() {
    assert!(serde_json::from_str::<Probe>(r#"{"cue":[1,2],"effect":1}"#).is_err());
    assert!(serde_json::from_str::<Probe>(r#"{"cue":[1,2],"effect":null}"#).is_err());
    assert!(serde_json::from_str::<Lesson>(r#"{"cue":[1,2]}"#).is_err());
}

#[test]
fn omitted_teacher_keeps_the_primer_and_does_not_force_a_motor_response() -> Result<()> {
    let cue = (0..24).collect::<Vec<_>>();
    let mut study = json!({
        "seed":813,"layout":{"parts":2,"bridges":3},
        "settings":{"prime":2400,"motor_refractory":4900,"eye":0.42,"horizontal":0.1,
                    "motor":0.06,"rate":0.024,"eye_plastic":false},
        "lessons":[{"cue":cue,"effect":null}],"probes":[{"cue":cue}],"at":[0,1],"trace":true
    });
    let withheld = run(serde_json::from_value(study.clone())?)?;
    let update = &withheld["series"][1]["change"][2];
    assert_eq!(update["increased"], json!(0));
    assert!(update["decreased"].as_u64().unwrap() > 0);
    assert_eq!(withheld["practice"], json!([[0, 0, 0]]));
    study["lessons"][0]["effect"] = json!(2);
    let stimulated = run(serde_json::from_value(study.clone())?)?;
    assert_eq!(stimulated["practice"], json!([[0, 0, 8]]));
    assert_eq!(withheld["practice_trace"], stimulated["practice_trace"]);
    assert_eq!(withheld["series"][0], stimulated["series"][0]);
    study["lessons"][0]["effect"] = json!(4);
    assert!(run(serde_json::from_value(study)?).is_err());
    Ok(())
}

#[test]
fn common_prime_is_confined_to_lessons_and_uses_native_pair_timing() -> Result<()> {
    let rows = recurrent(813, &plan(2, 3))?;
    let cfg = Settings {
        prime: 2400,
        motor_refractory: 4900,
        eye: 0.42,
        horizontal: 0.10,
        motor: 0.06,
        rate: 0.024,
        eye_plastic: false,
        ..Settings::default()
    };
    let cue = (0..24).collect::<Vec<_>>();
    let mut primed = build(813, &rows, &cfg, &plan(2, 3))?;
    let mut plain = build(813, &rows, &Settings { prime: 0, ..cfg }, &plan(2, 3))?;
    let initial = weights(&primed);
    for sim in [&mut primed, &mut plain] {
        sim.freeze_learning();
    }
    let probe = drive(&mut primed, 0, &cue, None, 2, 0)?;
    assert_eq!(probe, drive(&mut plain, 0, &cue, None, 2, 0)?);
    assert_eq!(initial, weights(&primed));
    primed.set_learning_enabled(true);
    let practice = drive(&mut primed, 1, &cue, Some((1, &cfg)), 2, 0)?;
    assert_eq!(practice.spikes, probe.spikes);
    assert_eq!(practice.late, probe.late);
    assert_eq!(practice.motor[POOL..2 * POOL], [2601; POOL]);
    assert!(practice.motor[2 * POOL..].iter().all(|&t| t == 0));
    // At active contacts, the non-target pulse precedes the arrival. For
    // the target there is also a subsequent postsynaptic spike.
    let learned = weights(&primed);
    let motors = (K + AFFERENTS) * INNER;
    let block = INNER;
    assert!(
        learned[motors..motors + block]
            .iter()
            .any(|&v| v < cfg.motor)
    );
    assert!(
        learned[motors + block..motors + 2 * block]
            .iter()
            .any(|&v| v > cfg.motor)
    );
    assert!(
        build(
            813,
            &rows,
            &Settings {
                motor_refractory: 5001,
                ..cfg
            },
            &plan(2, 3)
        )
        .is_err()
    );
    Ok(())
}
