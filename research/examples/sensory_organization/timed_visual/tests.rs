use super::*;
use nerva::core::Polarity;

fn regulated() -> Value {
    json!({"competition":{"span":0.08,"inhibition":0.75,"opposite":true},
           "threshold":1.08,"image":0.925,"drive":0.9,"support":0.58,
           "regulator":{"low":0.26,"high":0.54,"threshold":0.5,
           "veto":1.2,"primer":2.4,"collateral":4.5,"delay":50,"opposite":true,"learn":true}})
}

#[test]
fn threshold_copies_have_no_effect_on_training_or_each_other() -> Result<()> {
    let q: Vec<_> = (0..24).collect();
    let image: Vec<_> = (24..48).collect();
    let trial = json!({"cue":q,"frames":[{"at":2400,"cue":image}]});
    let mut study = json!({"seed":13,"timed_visual":regulated(),
        "lessons":[{"cue":q,"frames":[{"at":2400,"cue":image}],"effect":1}],
        "probes":[trial,{"cue":[]}],"observe":[0]});
    let reference = run(serde_json::from_value(study.clone())?)?;
    let baseline = json!({"gate":0.0,"prediction":0.0});
    let shift = json!({"gate":0.46,"prediction":0.61});
    study["threshold_probes"] = json!([baseline, shift, baseline]);
    let mut actual = run(serde_json::from_value(study.clone())?)?;
    let diagnostics = actual
        .as_object_mut()
        .unwrap()
        .remove("threshold_probes")
        .unwrap();
    assert_eq!(actual, reference);
    assert_eq!(diagnostics[0], diagnostics[2]);
    assert_eq!(diagnostics[0]["tests"], reference["tests"]);
    for (i, d) in diagnostics.as_array().unwrap().iter().enumerate() {
        assert_eq!(d["step"], 1);
        assert_eq!(d["unchanged_contacts"], reference["contacts"]);
        assert_eq!(d["tests"][1]["spikes"], json!([]));
        for j in 0..64 {
            let value = d["levels"][j].as_f64().unwrap();
            let old = diagnostics[0]["levels"][j].as_f64().unwrap();
            let adjustment = if i != 1 {
                0.
            } else if j < 32 {
                0.46
            } else {
                0.61
            };
            assert!((value - old - adjustment).abs() < 2e-7);
        }
    }
    for values in [
        json!([]),
        json!([{"gate":-2.0,"prediction":0.0}]),
        json!([{"gate":0.0,"prediction":-0.8}]),
    ] {
        study["threshold_probes"] = values;
        assert!(run(serde_json::from_value(study.clone())?).is_err());
    }
    study["threshold_probes"] = json!([baseline]);
    study["retrieval"] = json!({"question":1.3});
    assert!(run(serde_json::from_value(study.clone())?).is_err());
    Ok(())
}

fn clocked() -> Value {
    let mut cfg = regulated();
    cfg["clock"] =
        json!({"threshold":12.,"drive":0.4,"pulse":0.87,"cancel":0.87,"integration":800.});
    cfg
}

fn original_spikes(t: &Value) -> Vec<(u64, u64)> {
    t["spikes"]
        .as_array()
        .unwrap()
        .iter()
        .filter_map(|s| {
            let i = s[0].as_u64().unwrap();
            (i < regulator::SIZE as u64).then(|| (i, s[1].as_u64().unwrap()))
        })
        .collect()
}

#[test]
fn two_fields_split_every_motor_target_pair_without_creating_plastic_contacts() -> Result<()> {
    let mut cfg = regulated();
    for routing in ["segregated", "blocks", "interleaved", "mixed"] {
        let mut previous = Vec::new();
        for reverse in [false, true] {
            cfg["dual"] = json!({"routing":routing,"reverse":reverse});
            let sim = graph::build(41, &serde_json::from_value(cfg.clone())?)?;
            let graph = sim.network();
            assert_eq!(graph.neuron_count(), 1187);
            assert_eq!(graph.synapse_count(), 24768);
            let mut active = Vec::new();
            for id in graph::RESPONSE {
                let edge = graph.synapse(SynapseId(id as u64)).unwrap();
                let j = id - graph::RESPONSE.start;
                let i = j % EYE;
                let primary = CODE + i;
                let other = regulator::SIZE + 3 * EYE + i;
                assert!(edge.is_plastic());
                assert_eq!(edge.post().0 as usize, MOTOR + j / EYE);
                assert!(matches!(edge.pre().0 as usize, s if s==primary || s==other));
                active.push(edge.pre().0 as usize == other);
            }
            for pair in active.chunks_exact(2 * EYE) {
                for i in 0..EYE {
                    assert_ne!(pair[i], pair[EYE + i]);
                }
                let amount = pair[..EYE].iter().filter(|&&b| b).count();
                assert_eq!(
                    amount,
                    if routing == "segregated" {
                        usize::from(reverse) * EYE
                    } else {
                        EYE / 2
                    }
                );
            }
            if reverse {
                assert!(previous.iter().zip(&active).all(|(a, b)| a != b));
            }
            previous = active;
        }
    }
    Ok(())
}

#[test]
fn both_fields_can_share_selection_and_prediction_at_fixed_degree() -> Result<()> {
    for routing in ["segregated", "mixed", "blocks", "interleaved"] {
        for opposite in [false, true] {
            let mut cfg = regulated();
            cfg["dual"] = json!({"routing":"mixed","reverse":false,
                "questions":{"routing":routing,"reverse":true,"opposite":opposite}});
            let sim = graph::build(41, &serde_json::from_value(cfg)?)?;
            let net = sim.network();
            assert_eq!(net.neuron_count(), 1187);
            assert_eq!(net.synapse_count(), 24768);
            let mut counts = [0; 2 * EYE];
            for (g, p) in graph::QUESTION.zip(regulator::WEIGHTS) {
                let i = g - graph::QUESTION.start;
                let mut from = [0; 2];
                for (j, id) in [g, p].into_iter().enumerate() {
                    let edge = net.synapse(SynapseId(id as u64)).unwrap();
                    assert!(edge.is_plastic());
                    assert_eq!(edge.post().0 as usize, [GATE, CELLS][j] + i / EYE);
                    let source = edge.pre().0 as usize;
                    let other = usize::from(source >= regulator::SIZE);
                    assert_eq!(source, i % EYE + other * regulator::SIZE);
                    counts[other * EYE + i % EYE] += 1;
                    from[j] = other;
                }
                assert_eq!(from[0] != from[1], opposite);
            }
            assert_eq!(counts, [32; 2 * EYE]);
        }
    }
    Ok(())
}

#[test]
fn balanced_field_budgets_are_applied_at_each_actual_physical_question_source() -> Result<()> {
    let mut cfg = regulated();
    cfg["dual"] = json!({"routing":"segregated","reverse":true,
        "questions":{"routing":"mixed","reverse":true,"opposite":true}});
    cfg["maintenance"] = json!({"every":1,"caps":{"question":0.012,"motor":0.5}});
    let field: Vec<_> = (0..24).chain(EYE + 48..EYE + 72).collect();
    let picture: Vec<_> = (48..72).chain(EYE..EYE + 24).collect();
    let trial = json!({"cue":field,"frames":[{"at":2400,"cue":picture}],"effect":1});
    let mut req = json!({"seed":31,"timed_visual":cfg,"lessons":vec![trial;16],
        "retrieval":{"question":0.007},"probes":[{"cue":field},{"cue":[]}]});
    let out = run(serde_json::from_value(req.clone())?)?;
    let sim = graph::build(31, &serde_json::from_value(cfg)?)?;
    assert_eq!(out["boundaries"][15]["cells"], json!(288));
    assert_eq!(out["retrieval"]["boundary"]["cells"], json!(256));
    assert!(out["retrieval"]["boundary"]["limited"].as_u64().unwrap() > 0);
    for (record, cap) in [(&out, 0.012), (&out["retrieval"], 0.007)] {
        let mut totals = [0.; 2 * EYE];
        for (ids, pool) in [(graph::QUESTION, 0), (regulator::WEIGHTS, 2)] {
            for (i, id) in ids.enumerate() {
                let neuron = sim.network().synapse(SynapseId(id as u64)).unwrap().pre().0 as usize;
                let index = if neuron >= regulator::SIZE {
                    EYE + neuron - regulator::SIZE
                } else {
                    neuron
                };
                totals[index] += record["weights"][pool][i].as_f64().unwrap();
            }
        }
        for (i, v) in totals.iter().enumerate() {
            assert!(*v <= cap + 1e-8);
            if field.contains(&i) {
                assert!(*v > 0.00321);
            }
        }
    }
    req["retrieval"]["question"] = json!(33.);
    assert!(run(serde_json::from_value(req)?).is_err());
    Ok(())
}

#[test]
fn duplicate_inputs_preserve_the_entire_learned_response_with_or_without_a_clock() -> Result<()> {
    let mut onset = clocked();
    onset["clock"]["threshold"] = json!(90.);
    onset["clock"]["onset"] = json!({"parts":6,"bridges":2,"shape":"layers","drive":0.9,
        "threshold":0.95,"recurrent":0.04,"integration":400.,"learn_input":true,"learn_inner":true});
    for mut cfg in [regulated(), clocked(), onset] {
        cfg["maintenance"] = json!({"every":1,"caps":{"gate":1.075,"motor":0.5,"prediction":1.0}});
        let request = |twin: bool| {
            let field = |first: usize| {
                let mut active: Vec<_> = (first..first + 24).collect();
                if twin {
                    active.extend(first + EYE..first + 24 + EYE);
                }
                active
            };
            let mut settings = cfg.clone();
            if twin {
                settings["dual"] = json!({"routing":"mixed","reverse":false});
            }
            let task = json!({"cue":field(0),"frames":[{"at":2400,"cue":field(24)}],"effect":1});
            json!({"seed":31,"timed_visual":settings,"lessons":vec![task;16],
                "probes":[{"cue":field(0),"frames":[{"at":2400,"cue":field(24)},{"at":3600,"cue":field(60)}]},{"cue":[]}]})
        };
        let single = run(serde_json::from_value(request(false))?)?;
        let double = run(serde_json::from_value(request(true))?)?;
        let mut mixed = request(true);
        mixed["timed_visual"]["dual"]["questions"] =
            json!({"routing":"mixed","reverse":false,"opposite":true});
        let shared = run(serde_json::from_value(mixed)?)?;
        for k in ["weights", "boundaries", "training", "tests"] {
            assert_eq!(shared[k], double[k]);
        }
        assert_eq!(single["weights"], double["weights"]);
        assert_eq!(single["boundaries"], double["boundaries"]);
        assert_eq!(
            single["cells"].as_u64().unwrap() as usize,
            dual::base(double["cells"].as_u64().unwrap() as usize)
        );
        for name in ["training", "tests"] {
            for (a, b) in single[name]
                .as_array()
                .unwrap()
                .iter()
                .zip(double[name].as_array().unwrap())
            {
                let limit = single["cells"].as_u64().unwrap();
                let reduced = b["spikes"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .filter(|p| p[0].as_u64().unwrap() < limit)
                    .collect::<Vec<_>>();
                assert_eq!(json!(reduced), a["spikes"]);
                assert_eq!(a["changes"], b["changes"]);
            }
        }
    }
    Ok(())
}

#[test]
fn slower_learning_follows_threshold_rank_with_identical_early_spikes() -> Result<()> {
    let mut cfg = regulated();
    cfg["support"] = json!(0.92);
    cfg["regulator"]["practice"] = json!({"strength":0.44,"delay":7400});
    let q: Vec<_> = (0..24).collect();
    let picture: Vec<_> = (24..48).collect();
    let mut trial = json!({"seed":31,"timed_visual":cfg,
        "lessons":[{"cue":q,"frames":[{"at":2400,"cue":picture}],"effect":1}],
        "probes":[{"cue":[]}]});
    let plain = run(serde_json::from_value(trial.clone())?)?;
    for (gate, prediction) in [(255, 0), (0, 255), (85, 170), (15, 240)] {
        trial["timed_visual"]["slow"] = json!({"gate":gate,"prediction":prediction,"scale":0.5});
        let half = run(serde_json::from_value(trial.clone())?)?;
        for key in ["cells", "contacts", "training", "tests"] {
            assert_eq!(half[key], plain[key]);
        }
        assert_eq!(half["weights"][1], plain["weights"][1]);
        for (group, mask) in [(0, gate), (2, prediction)] {
            let mut changed = 0;
            for i in 0..4096 {
                let a = plain["weights"][group][i].as_f64().unwrap();
                let b = half["weights"][group][i].as_f64().unwrap();
                let reduced = mask & (1 << ((i / EYE) % POOL)) != 0;
                assert_eq!(a != b, reduced && a > 0.00011);
                if a != b {
                    assert!(b > 0.0001 && b < a);
                    changed += 1;
                }
            }
            assert_eq!(changed > 0, mask != 0);
        }
        trial["timed_visual"]["slow"]["scale"] = json!(1.);
        let original = run(serde_json::from_value(trial.clone())?)?;
        assert_eq!(original["weights"], plain["weights"]);
    }
    for (gate, scale) in [(0, 0.5), (1, 0.), (1, 1.1)] {
        trial["timed_visual"]["slow"] = json!({"gate":gate,"prediction":0,"scale":scale});
        assert!(run(serde_json::from_value(trial.clone())?).is_err());
    }
    Ok(())
}

#[test]
fn a_second_visual_measurement_changes_motor_learning_without_teaching_the_gate() -> Result<()> {
    let mut cfg = regulated();
    cfg["dual"] = json!({"routing":"segregated","reverse":false});
    let run_case = |different: bool| {
        let cue: Vec<_> = (0..24).chain(EYE..EYE + 24).collect();
        let from = if different { 72 } else { 24 };
        let picture = (24..48)
            .chain(EYE + from..EYE + from + 24)
            .collect::<Vec<_>>();
        let lesson = json!({"cue":cue,"frames":[{"at":2400,"cue":picture}],"effect":1});
        json!({"seed":31,"timed_visual":cfg,"lessons":vec![lesson;16],"retrieval":{"code":0.01},
            "probes":[{"cue":cue,"frames":[{"at":2400,"cue":picture}]}]})
    };
    let repeat = run(serde_json::from_value(run_case(false))?)?;
    let changed = run(serde_json::from_value(run_case(true))?)?;
    assert_eq!(changed["retrieval"]["boundary"]["cells"], 256);
    for i in [0, 2] {
        assert_eq!(repeat["weights"][i], changed["weights"][i]);
    }
    for i in 0..OUTPUT {
        let a = &repeat["weights"][1].as_array().unwrap()[i * EYE..(i + 1) * EYE];
        let b = &changed["weights"][1].as_array().unwrap()[i * EYE..(i + 1) * EYE];
        assert_eq!(a != b, (8..16).contains(&i) && i % 2 == 1);
    }
    let mut trial = run_case(true);
    for q in [json!([256]), json!([129, 129]), json!([128, 1])] {
        trial["probes"][0]["cue"] = q;
        assert!(run(serde_json::from_value(trial.clone())?).is_err());
    }
    trial["timed_visual"] = regulated();
    assert!(run(serde_json::from_value(trial)?).is_err());
    Ok(())
}

#[test]
fn exchanging_a_projection_only_moves_the_selected_learned_weights() -> Result<()> {
    let mut cfg = regulated();
    cfg["regulator"]["practice"] = json!({"strength":0.44,"delay":7400});
    cfg["support"] = json!(0.92);
    cfg["maintenance"] = json!({"every":1,"caps":{"gate":1.075,"motor":0.5,"prediction":1.0}});
    let q: Vec<_> = (0..24).collect();
    let a: Vec<_> = (24..48).collect();
    let task = |effect: Option<usize>| {
        let lesson = json!({"cue":q,"frames":[{"at":2400,"cue":a}],"effect":effect});
        json!({"seed":31,"timed_visual":cfg,"lessons":vec![lesson;17],
            "probes":[{"cue":q,"frames":[{"at":2400,"cue":a}]}],"observe":[5,16]})
    };
    let original = run(serde_json::from_value(task(None))?)?;
    let other = run(serde_json::from_value(task(Some(1)))?)?;
    let before = &original["trajectory"][1]["weights"];
    let source = &other["trajectory"][1]["weights"];
    for mode in 1..8 {
        let mut job = task(None);
        job["exchange"] = json!({"effects":vec![Some(1);16],"gate":mode&1!=0,
            "motor":mode&2!=0,"prediction":mode&4!=0});
        let out = run(serde_json::from_value(job)?)?;
        assert_eq!(out["trajectory"][0], original["trajectory"][0]);
        assert_eq!(out["exchange"]["before"], *before);
        assert_eq!(out["exchange"]["source"], *source);
        for i in 0..3 {
            assert_ne!(before[i], source[i]);
            let take = mode & (1 << i) != 0;
            let donor = if take { source } else { before };
            assert_eq!(out["trajectory"][1]["weights"][i], donor[i]);
            assert_eq!(out["exchange"]["changed"][i].as_u64().unwrap() > 0, take);
        }
        for i in 0..16 {
            assert_eq!(out["training"][i], original["training"][i]);
            assert_eq!(out["boundaries"][i], original["boundaries"][i]);
        }
    }
    let mut sham = task(None);
    sham["exchange"] =
        json!({"effects":vec![None::<usize>;16],"gate":true,"motor":true,"prediction":true});
    let mut control = run(serde_json::from_value(sham.clone())?)?;
    assert_eq!(control["exchange"]["changed"], json!([0, 0, 0]));
    control.as_object_mut().unwrap().remove("exchange");
    assert_eq!(control, original);
    for bad in [vec![], vec![1; 18], vec![4]] {
        sham["exchange"]["effects"] = json!(bad);
        assert!(run(serde_json::from_value(sham.clone())?).is_err());
    }
    Ok(())
}

#[test]
fn timing_tissue_learns_without_a_path_from_the_demonstration() -> Result<()> {
    let mut cfg = clocked();
    cfg["clock"]["threshold"] = json!(90.);
    cfg["clock"]["onset"] = json!({"parts":6,"bridges":2,"shape":"layers","drive":0.9,
        "threshold":0.95,"recurrent":0.04,"integration":400.,"learn_input":true,"learn_inner":true});
    let sim = graph::build(31, &serde_json::from_value(cfg.clone())?)?;
    assert_eq!(sim.network().neuron_count(), 1321);
    assert_eq!(sim.network().synapse_count(), 29632);
    for edge in sim.network().synapses() {
        let src = edge.pre().0 as usize;
        if edge.post().0 >= clock::SIZE as u64 {
            assert!((clock::RAW..clock::RAW + EYE).contains(&src) || src >= clock::SIZE);
            assert!(edge.is_plastic());
        }
    }
    let cue: Vec<_> = (0..24).collect();
    let image: Vec<_> = (24..48).collect();
    let study = |effect, settings: Value| {
        let item = json!({"cue":cue,"frames":[{"at":2400,"cue":image}],"effect":effect});
        json!({"seed":31,"timed_visual":settings,"lessons":vec![item;12],"probes":[{"cue":cue},{"cue":[]}]})
    };
    let first = run(serde_json::from_value(study(0, cfg.clone()))?)?;
    let other = run(serde_json::from_value(study(2, cfg.clone()))?)?;
    assert_ne!(first["weights"][1], other["weights"][1]);
    for index in [3, 4] {
        let learned = &first["weights"][index];
        assert_eq!(learned.as_array().unwrap().len(), 3072);
        assert_eq!(learned, &other["weights"][index]);
        let initial = if index == 3 { 0.9 } else { 0.04 };
        assert!(
            learned
                .as_array()
                .unwrap()
                .iter()
                .any(|v| v.as_f64().unwrap() > initial + 0.001)
        );
    }
    for (field, val) in [("parts", 5), ("bridges", 5)] {
        let mut bad = cfg.clone();
        bad["clock"]["onset"][field] = json!(val);
        assert!(run(serde_json::from_value(study(0, bad))?).is_err());
    }
    Ok(())
}

#[test]
fn delayed_inhibition_prevents_premature_triggering_with_sixteen_leading_inputs() -> Result<()> {
    let mut cfg = clocked();
    cfg["clock"]["threshold"] = json!(16.25);
    cfg["clock"]["trigger_tau"] = json!(4000.);
    cfg["clock"]["integration"] = json!(1000.);
    cfg["clock"]["hold_refractory"] = json!(100);
    cfg["clock"]["onset"] = json!({"parts":4,"bridges":2,"shape":"mixed","drive":0.72,
        "threshold":1.08,"recurrent":0.04,"integration":400.,"learn_input":true,"learn_inner":true,
        "suppression":{"strength":0.095,"delay":900}});
    let q: Vec<_> = (0..24).collect();
    let prefix: Vec<_> = (48..65).collect();
    let target = json!({"cue":prefix[..16],"frames":[{"at":1600,"cue":q[..10]},
        {"at":1800,"cue":q[10..18]},{"at":2000,"cue":q[18..]}]});
    for (strength, delay, expected) in [(0.095, 900, 1851), (0., 900, 1651), (0.095, 2200, 1651)] {
        let mut settings = cfg.clone();
        settings["clock"]["onset"]["suppression"] = json!({"strength":strength,"delay":delay});
        let out = run(serde_json::from_value(
            json!({"seed":31,"timed_visual":settings,
            "lessons":[],"probes":[target,{"cue":q},{"cue":prefix},{"cue":prefix[..16]}]}),
        )?)?;
        assert_eq!(out["cells"], 1321);
        assert_eq!(out["contacts"], 30400);
        for (trial, at) in
            out["tests"]
                .as_array()
                .unwrap()
                .iter()
                .zip([Some(expected), Some(51), Some(51), None])
        {
            let times: Vec<_> = trial["spikes"]
                .as_array()
                .unwrap()
                .iter()
                .filter(|s| {
                    (clock::START..clock::SIZE).contains(&(s[0].as_u64().unwrap() as usize))
                })
                .map(|s| s[1].as_u64().unwrap())
                .collect();
            assert_eq!(times, at.map_or_else(Vec::new, |t| vec![t; 6]));
        }
    }
    for (key, bad) in [
        ("strength", json!(-0.1)),
        ("strength", json!(1.7)),
        ("delay", json!(0)),
        ("delay", json!(16001)),
    ] {
        let mut invalid = cfg.clone();
        invalid["clock"]["onset"]["suppression"][key] = bad;
        assert!(graph::build(31, &serde_json::from_value(invalid)?).is_err());
    }
    Ok(())
}

#[test]
fn timing_probe_preserves_the_original_and_matches_each_local_intervention() -> Result<()> {
    let mut cfg = clocked();
    cfg["clock"]["threshold"] = json!(22.25);
    cfg["clock"]["onset"] = json!({"parts":4,"bridges":2,"shape":"mixed","drive":0.82,
        "threshold":1.08,"recurrent":0.04,"integration":400.,"learn_input":true,"learn_inner":true,
        "paired_relay":true, "suppression":{"strength":0.1,"delay":900}});
    let exercise = json!({"cue":(0..10).collect::<Vec<_>>(),
        "frames":[{"at":180,"cue":(10..20).collect::<Vec<_>>()}],"effect":null});
    let mut study = json!({"seed":31560,"timed_visual":cfg,"lessons":[exercise],
        "probes":[{"cue":(0..22).collect::<Vec<_>>()},{"cue":[]}]});
    let reference = run(serde_json::from_value(study.clone())?)?;
    for (mode, affected) in [
        ("unchanged", [false, false]),
        ("rotate_input", [true, false]),
        ("rotate_inner", [false, true]),
        ("rotate_both", [true, true]),
        ("mean_input", [true, false]),
        ("mean_inner", [false, true]),
        ("mean_both", [true, true]),
        ("global", [true, true]),
        ("reset_input", [true, false]),
        ("reset_inner", [false, true]),
    ] {
        study["timing_probe"] = json!(mode);
        let out = run(serde_json::from_value(study.clone())?)?;
        assert_eq!(out["weights"], reference["weights"]);
        assert_eq!(out["training"], reference["training"]);
        assert_eq!(out["tests"][1]["spikes"], json!([]));
        if mode == "unchanged" {
            assert_eq!(out["tests"], reference["tests"]);
        }
        let copy = &out["timing_probe"];
        assert_eq!(copy["step"], 1);
        assert_eq!(copy["plan"], mode);
        for (i, &active) in affected.iter().enumerate() {
            let old: Vec<f32> = serde_json::from_value(reference["weights"][i + 3].clone())?;
            let new: Vec<f32> = serde_json::from_value(copy["weights"][i].clone())?;
            assert_eq!(old != new, active);
            assert_eq!(
                copy["changed"][i],
                old.iter().zip(&new).filter(|(a, b)| a != b).count()
            );
            if !active {
                continue;
            }
            if mode == "global" {
                assert!(new.iter().all(|&x| x == new[0]));
                continue;
            }
            for (a, b) in old.chunks_exact(8).zip(new.chunks_exact(8)) {
                if mode.starts_with("rotate") {
                    let (mut aa, mut bb) = (a.to_vec(), b.to_vec());
                    aa.sort_by(f32::total_cmp);
                    bb.sort_by(f32::total_cmp);
                    assert_eq!(aa, bb);
                } else if mode.starts_with("mean") {
                    assert!(b.iter().all(|&x| x == b[0]));
                    assert!((a.iter().sum::<f32>() - b.iter().sum::<f32>()).abs() < 2e-6);
                } else {
                    assert!(b.iter().all(|&x| x == [0.82, 0.04][i]));
                }
            }
        }
    }
    study["retrieval"] = json!({"motor":0.5});
    assert!(run(serde_json::from_value(study.clone())?).is_err());
    study["retrieval"] = json!(null);
    study["timed_visual"] = clocked();
    assert!(run(serde_json::from_value(study)?).is_err());
    Ok(())
}

#[test]
fn timing_pools_can_learn_recurrent_paths_through_excitation_then_inhibit_the_trigger() -> Result<()>
{
    let mut cfg = clocked();
    cfg["clock"]["threshold"] = json!(22.25);
    cfg["clock"]["trigger_tau"] = json!(5000.);
    cfg["clock"]["onset"] = json!({"parts":4,"bridges":2,"shape":"mixed","drive":0.72,
        "threshold":1.08,"recurrent":0.04,"integration":400.,"learn_input":true,"learn_inner":true,
        "paired_relay":true, "suppression":{"strength":0.12,"delay":900}});
    let exercise = json!({"cue":(0..10).collect::<Vec<_>>(),
        "frames":[{"at":180,"cue":(10..20).collect::<Vec<_>>()}],"effect":null});
    for paired in [false, true] {
        let mut settings = cfg.clone();
        if paired {
            settings["dual"] = json!({"routing":"mixed","reverse":false});
        }
        let sim = graph::build(31440, &serde_json::from_value(settings.clone())?)?;
        let net = sim.network();
        assert_eq!(net.neuron_count(), if paired { 2281 } else { 1513 });
        assert_eq!(net.synapse_count(), if paired { 35264 } else { 29632 });
        let mut count = [0; 192];
        for edge in net.synapses() {
            let src = edge.pre().0 as usize;
            let dst = edge.post().0 as usize;
            if (onset::SIZE..onset::RELAY_SIZE).contains(&dst) {
                assert!((clock::SIZE..onset::SIZE).contains(&src));
                assert_eq!((src - clock::SIZE) / 2, dst - onset::SIZE);
                assert_eq!(
                    net.neuron(edge.pre()).unwrap().polarity(),
                    Polarity::Excitatory
                );
                assert_eq!(
                    net.neuron(edge.post()).unwrap().polarity(),
                    Polarity::Inhibitory
                );
                count[dst - onset::SIZE] += 1;
            }
        }
        assert_eq!(count, [2; 192]);
        let out = run(serde_json::from_value(
            json!({"seed":31440,"timed_visual":settings,
            "lessons":[exercise],"probes":[{"cue":[]}]}),
        )?)?;
        let changes = &out["training"][0]["changes"];
        assert!((0..3).all(|i| changes[i] == 0));
        assert!(changes[3].as_u64().unwrap() > 0 && changes[4].as_u64().unwrap() > 0);
    }
    cfg["clock"]["onset"]["suppression"]["delay"] = json!(20);
    assert!(graph::build(1, &serde_json::from_value(cfg.clone())?).is_err());
    cfg["clock"]["onset"]
        .as_object_mut()
        .unwrap()
        .remove("suppression");
    assert!(graph::build(1, &serde_json::from_value(cfg)?).is_err());
    Ok(())
}

#[test]
fn each_inhibitory_copy_follows_its_electrode_even_after_recovery() -> Result<()> {
    let mut cfg = clocked();
    cfg["clock"]["threshold"] = json!(16.25);
    cfg["clock"]["trigger_tau"] = json!(4000.);
    cfg["clock"]["inhibitory_copy"] = json!({"delay":900,"strength":0.805});
    let q: Vec<_> = (0..16).collect();
    let partial = json!({"cue":q,"frames":[{"at":1200,"cue":q[..11]}]});
    let complete = json!({"cue":q,"frames":[{"at":1200,"cue":q[..11]},
        {"at":1400,"cue":(16..24).collect::<Vec<_>>()}]});
    let repeat = json!({"cue":[8],"frames":[{"at":300,"cue":[8]}]});
    for paired in [false, true] {
        let mut settings = cfg.clone();
        if paired {
            settings["dual"] = json!({"routing":"mixed","reverse":false});
        }
        let out = run(serde_json::from_value(
            json!({"seed":31,"timed_visual":settings,
            "lessons":[],"probes":[partial,complete,repeat]}),
        )?)?;
        assert_eq!(out["cells"], if paired { 1833 } else { 1065 });
        assert_eq!(out["contacts"], if paired { 28480 } else { 22848 });
        for (trial, expected) in
            out["tests"]
                .as_array()
                .unwrap()
                .iter()
                .zip([None, Some(1451), None])
        {
            let mut fired = vec![];
            let mut inputs = vec![];
            let mut copied = vec![];
            for s in trial["spikes"].as_array().unwrap() {
                let i = s[0].as_u64().unwrap() as usize;
                let t = s[1].as_u64().unwrap();
                if (clock::RAW..clock::RAW + EYE).contains(&i) {
                    inputs.push((i - clock::RAW, t + 20));
                } else if (clock::SIZE..clock::COPY_SIZE).contains(&i) {
                    copied.push((i - clock::SIZE, t));
                } else if (clock::START..clock::SIZE).contains(&i) {
                    fired.push(t);
                }
            }
            assert!(!inputs.is_empty());
            assert_eq!(inputs, copied);
            assert_eq!(fired, expected.map_or_else(Vec::new, |t| vec![t; 6]));
        }
    }
    cfg["clock"]["onset"] = json!({"parts":4,"bridges":2,"shape":"mixed","drive":0.72,
        "threshold":1.08,"recurrent":0.04,"integration":400.,"learn_input":true,"learn_inner":true});
    assert!(graph::build(31, &serde_json::from_value(cfg)?).is_err());
    Ok(())
}

#[test]
fn timing_window_preserves_the_original_lesson_and_corrects_independent_image_offsets() -> Result<()>
{
    let cue: Vec<_> = (0..24).collect();
    let a: Vec<_> = (12..36).collect();
    let b: Vec<_> = (18..42).collect();
    let lesson = json!({"cue":cue,"frames":[{"at":2400,"cue":a}],"effect":1});
    let probe =
        |first, second| json!({"cue":cue,"frames":[{"at":first,"cue":a},{"at":second,"cue":b}]});
    let study = |settings: Value, probes: Vec<Value>| {
        json!({
            "seed":31,"timed_visual":settings,"lessons":vec![lesson.clone();16],"probes":probes
        })
    };
    let direct = run(serde_json::from_value(study(
        regulated(),
        vec![probe(2400, 3600)],
    ))?)?;
    let mut tests = vec![];
    for first in [2000, 2400, 2800] {
        for second in [3200, 3600, 4000] {
            tests.push(probe(first, second));
        }
    }
    tests.push(json!({"cue":[]}));
    let buffered = run(serde_json::from_value(study(clocked(), tests))?)?;
    assert_eq!(buffered["cells"], 937);
    assert_eq!(buffered["contacts"], 21952);
    assert_eq!(buffered["weights"], direct["weights"]);
    for (field, count) in [("training", 16), ("tests", 9)] {
        for i in 0..count {
            let actual = &buffered[field][i];
            let expected = &direct[field][if field == "tests" { 0 } else { i }];
            let shifted: Vec<_> = original_spikes(expected)
                .into_iter()
                .map(|(i, t)| (i, t + clock::OFFSET))
                .collect();
            assert_eq!(original_spikes(actual), shifted);
            assert_eq!(actual["changes"], expected["changes"]);
        }
    }
    assert_eq!(buffered["tests"][9]["spikes"], json!([]));
    Ok(())
}

#[test]
fn longer_integration_and_earlier_recovery_preserve_overlapping_electrodes() -> Result<()> {
    let mut cfg = clocked();
    cfg["clock"]["threshold"] = json!(13.);
    cfg["clock"]["trigger_tau"] = json!(400.);
    cfg["clock"]["integration"] = json!(1000.);
    cfg["clock"]["hold_refractory"] = json!(100);
    let q: Vec<_> = (0..24).collect();
    let same: Vec<_> = (20..44).collect();
    let prefix: Vec<_> = (34..46).collect();
    let nominal = json!({"cue":q,"frames":[{"at":2400,"cue":same},{"at":3600,"cue":same}]});
    let target = json!({"cue":prefix,"frames":[{"at":1600,"cue":q[..10]},
        {"at":1800,"cue":q[10..18]},{"at":2000,"cue":q[18..]},
        {"at":3600,"cue":same},{"at":4800,"cue":same}]});
    for (key, value, success) in [
        ("threshold", json!(13.), true),
        ("threshold", json!(12.), false),
        ("trigger_tau", json!(200.), false),
        ("integration", json!(800.), false),
        ("hold_refractory", json!(300), false),
    ] {
        let mut settings = cfg.clone();
        settings["clock"][key] = value;
        let out = run(serde_json::from_value(
            json!({"seed":31,"timed_visual":settings,
            "lessons":[],"probes":[nominal,target,{"cue":prefix}]}),
        )?)?;
        let traces = &out["tests"];
        let expected: Vec<_> = original_spikes(&traces[0])
            .into_iter()
            .map(|(i, t)| (i, t + 1800))
            .collect();
        assert_eq!(original_spikes(&traces[1]) == expected, success, "{key}");
        if success {
            assert!(original_spikes(&traces[2]).is_empty());
            assert_eq!(expected.iter().filter(|(i, _)| *i < 128).count(), 72);
        }
    }
    Ok(())
}

#[test]
fn clock_requires_an_input_volley_and_valid_times() -> Result<()> {
    let mut job =
        json!({"seed":31,"timed_visual":clocked(),"lessons":[],"probes":[{"cue":[1,2,3]}]});
    let test = run(serde_json::from_value(job.clone())?)?;
    assert!(original_spikes(&test["tests"][0]).is_empty());
    assert_eq!(test["tests"][0]["spikes"].as_array().unwrap().len(), 3);
    for (key, value) in [
        ("threshold", 0.),
        ("drive", 1.),
        ("pulse", 1.),
        ("integration", 0.),
        ("trigger_tau", 0.),
        ("cancel", -0.1),
    ] {
        let mut bad = job.clone();
        bad["timed_visual"]["clock"][key] = json!(value);
        assert!(run(serde_json::from_value(bad)?).is_err());
    }
    let mut bad = job.clone();
    bad["timed_visual"]["clock"]["hold_refractory"] = json!(1);
    assert!(run(serde_json::from_value(bad)?).is_err());
    for delay in [0, 551] {
        let mut bad = job.clone();
        bad["timed_visual"]["clock"]["hold_delay"] = json!(delay);
        assert!(run(serde_json::from_value(bad)?).is_err());
    }
    job["timed_visual"]["paths"] = json!([2400, 2600]);
    assert!(run(serde_json::from_value(job)?).is_err());
    Ok(())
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
fn guarded_practice_can_suppress_a_learned_response_only_during_the_lesson() -> Result<()> {
    let q: Vec<_> = (0..24).collect();
    let a: Vec<_> = (24..48).collect();
    let trial = json!({"cue":q,"frames":[{"at":2400,"cue":a}]});
    let mut positive = trial.clone();
    positive["effect"] = json!(1);
    let job = |delay: u64, extra: bool| {
        let mut cfg = regulated();
        cfg["support"] = json!(0.92);
        cfg["regulator"]["practice"] = json!({"strength":0.44,"delay":delay});
        let mut lessons = vec![positive.clone(); 16];
        if extra {
            let mut unpaired = trial.clone();
            unpaired["effect"] = Value::Null;
            lessons.push(unpaired);
        }
        json!({"seed":31,"timed_visual":cfg,"lessons":lessons,"probes":[trial,{"cue":[]}]})
    };
    let early = run(serde_json::from_value(job(7400, false))?)?;
    let late = run(serde_json::from_value(job(7401, false))?)?;
    assert_eq!(early["contacts"], 20192);
    assert_eq!(early["tests"], late["tests"]);
    assert_eq!(early["weights"], late["weights"]);
    let count = |v: &Value| {
        v["spikes"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|s| (GATE..RELAY).contains(&(s[0].as_u64().unwrap() as usize)))
            .count()
    };
    assert!(count(&early["tests"][0]) > 0);
    let continued = run(serde_json::from_value(job(7400, true))?)?;
    let uncontrolled = run(serde_json::from_value(job(7401, true))?)?;
    assert_eq!(count(&continued["training"][16]), 0);
    assert!(count(&uncontrolled["training"][16]) > 0);
    assert_eq!(continued["weights"], early["weights"]);
    assert_eq!(continued["tests"], early["tests"]);
    assert_ne!(uncontrolled["weights"], early["weights"]);
    let mut off = job(0, false);
    assert!(run(serde_json::from_value(off.clone())?).is_err());
    off["timed_visual"]["regulator"]["practice"] = json!({"strength":-0.1,"delay":7400});
    assert!(run(serde_json::from_value(off)?).is_err());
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
fn applying_the_limit_during_retrieval_cannot_change_training_or_the_saved_state() -> Result<()> {
    let path = crate::state::scratch("visual-budget");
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
    let item = json!({"cue":q,"frames":[{"at":2400,"cue":a}],"effect":1});
    let job = json!({"seed":31,"timed_visual":regulated(),"lessons":vec![item.clone();16],
        "probes":[{"cue":q,"frames":[{"at":2400,"cue":a}]},{"cue":[]}]});
    let full = run(serde_json::from_value(job.clone())?)?;
    let mut cut = job.clone();
    cut["retrieval"] = json!({"motor":0.04});
    let probe = evaluate(serde_json::from_value(cut)?, &save)?;
    for k in ["training", "weights"] {
        assert_eq!(probe[k], full[k]);
    }
    let altered = &probe["retrieval"]["weights"];
    for k in [0, 2] {
        assert_eq!(altered[k], full["weights"][k]);
    }
    assert_ne!(altered[1], full["weights"][1]);
    assert_eq!(probe["retrieval"]["boundary"]["limited"], 8);
    for group in altered[1].as_array().unwrap().chunks_exact(EYE) {
        let sum: f64 = group.iter().map(|w| w.as_f64().unwrap()).sum();
        assert!(sum <= 0.0400001);
    }
    assert_ne!(probe["tests"], full["tests"]);
    let mut reboot = job;
    reboot["lessons"] = json!([]);
    let intact = evaluate(serde_json::from_value(reboot)?, &load)?;
    assert_eq!(intact["tests"], full["tests"]);
    assert_eq!(intact["weights"], full["weights"]);
    std::fs::remove_file(path)?;
    Ok(())
}

#[test]
fn repeated_measurements_are_frozen_and_match_separate_training_prefixes() -> Result<()> {
    let mut cfg = regulated();
    cfg["regulator"]["practice"] = json!({"strength":0.44,"delay":7400});
    cfg["support"] = json!(0.92);
    cfg["maintenance"] = json!({"every":1,"caps":{"gate":0.38,"motor":0.45,"prediction":0.38}});
    let q: Vec<_> = (0..24).collect();
    let a: Vec<_> = (24..48).collect();
    let lesson = json!({"cue":q,"frames":[{"at":2400,"cue":a}],"effect":1});
    let input = |count: usize, steps: Vec<usize>| {
        json!({"seed":31,"timed_visual":cfg,"lessons":vec![lesson.clone();count],
        "probes":[{"cue":q,"frames":[{"at":2400,"cue":a}]},{"cue":[]}],"observe":steps})
    };
    let mut values = run(serde_json::from_value(input(16, vec![0, 7, 10]))?)?;
    let timeline = values
        .as_object_mut()
        .unwrap()
        .remove("trajectory")
        .unwrap();
    assert_eq!(values, run(serde_json::from_value(input(16, vec![]))?)?);
    for (i, k) in [0, 7, 10].into_iter().enumerate() {
        let separate = run(serde_json::from_value(input(k, vec![]))?)?;
        assert_eq!(timeline[i]["step"], k);
        assert_eq!(timeline[i]["weights"], separate["weights"]);
        assert_eq!(timeline[i]["tests"], separate["tests"]);
    }
    for steps in [vec![2, 2], vec![8, 1], vec![16], vec![17]] {
        assert!(run(serde_json::from_value(input(16, steps))?).is_err());
    }
    Ok(())
}

#[test]
fn periodic_limits_follow_the_saved_clock_and_skip_frozen_lessons() -> Result<()> {
    let path = crate::state::scratch("visual-clock");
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
    let mut cfg = regulated();
    cfg["maintenance"] = json!({"every":4,"caps":{"gate":0.2,"motor":0.25,"prediction":0.26}});
    let item = json!({"cue":q,"frames":[{"at":2400,"cue":a}],"effect":1});
    let mut items = vec![item; 16];
    items[7]["frozen"] = json!(true);
    let job = |lessons: &[Value]| json!({"seed":31,"timed_visual":cfg,"lessons":lessons,"probes":[{"cue":[]}]});
    let reference = run(serde_json::from_value(job(&items))?)?;
    let a = evaluate(serde_json::from_value(job(&items[..6]))?, &save)?;
    let b = evaluate(serde_json::from_value(job(&items[6..]))?, &load)?;
    assert_eq!(a["boundaries"].as_array().unwrap().len(), 1);
    assert_eq!(a["boundaries"][0]["step"], 4);
    assert_eq!(b["boundaries"].as_array().unwrap().len(), 2);
    assert_eq!(b["boundaries"][0]["step"], 12);
    assert_eq!(b["boundaries"][1]["step"], 16);
    assert_eq!(b["boundaries"][1]["cells"], 96);
    assert_eq!(b["weights"], reference["weights"]);
    assert_eq!(
        b["boundaries"].as_array().unwrap().as_slice(),
        &reference["boundaries"].as_array().unwrap()[1..]
    );
    let mut wrong = job(&[]);
    wrong["timed_visual"]["maintenance"]["every"] = json!(3);
    assert!(evaluate(serde_json::from_value(wrong)?, &load).is_err());
    std::fs::remove_file(path)?;
    Ok(())
}

#[test]
fn code_limits_act_per_source_and_preserve_every_other_route() -> Result<()> {
    let question: Vec<_> = (0..24).collect();
    let image: Vec<_> = (24..48).collect();
    let item = json!({"cue":question,"frames":[{"at":2400,"cue":image}],"effect":1});
    let mut job = json!({"seed":31,"timed_visual":regulated(),"lessons":vec![item;16],
        "probes":[{"cue":question,"frames":[{"at":2400,"cue":image}]}]});
    for paired in [false, true] {
        job["retrieval"] = if paired {
            json!({"motor":0.08,"code":0.02})
        } else {
            json!({"code":0.02})
        };
        let result = run(serde_json::from_value(job.clone())?)?;
        let projected = &result["retrieval"];
        assert_eq!(
            projected["boundary"]["cells"],
            if paired { EYE + OUTPUT } else { EYE }
        );
        assert_eq!(
            projected["boundary"]["limited"],
            if paired { 32 } else { 24 }
        );
        for k in [0, 2] {
            assert_eq!(result["weights"][k], projected["weights"][k]);
        }
        let w = projected["weights"][1].as_array().unwrap();
        for i in 0..EYE {
            let sum: f64 = w
                .iter()
                .skip(i)
                .step_by(EYE)
                .map(|v| v.as_f64().unwrap())
                .sum();
            if (24..48).contains(&i) {
                assert!((sum - 0.02).abs() < 1e-7);
            } else {
                assert!((sum - 0.0032).abs() < 1e-7);
            }
        }
        if paired {
            for row in w.chunks_exact(EYE) {
                assert!(row.iter().map(|v| v.as_f64().unwrap()).sum::<f64>() <= 0.0800001);
            }
        }
    }
    Ok(())
}

#[test]
fn each_question_cell_shares_one_budget_between_selection_and_prediction() -> Result<()> {
    let q: Vec<_> = (0..24).collect();
    let a: Vec<_> = (24..48).collect();
    let item = json!({"cue":q,"frames":[{"at":2400,"cue":a}],"effect":1});
    let mut job = json!({"seed":31,"timed_visual":regulated(),"lessons":vec![item;16],
        "retrieval":{"question":0.16},"probes":[{"cue":[]}]});
    let result = run(serde_json::from_value(job.clone())?)?;
    let projected = &result["retrieval"];
    assert_eq!(projected["boundary"]["cells"], 128);
    assert_eq!(projected["boundary"]["limited"], 24);
    assert_eq!(result["weights"][1], projected["weights"][1]);
    for k in [0, 2] {
        assert_ne!(result["weights"][k], projected["weights"][k]);
    }
    for i in 0..EYE {
        let total: f64 = [0, 2]
            .into_iter()
            .map(|k| {
                projected["weights"][k]
                    .as_array()
                    .unwrap()
                    .iter()
                    .skip(i)
                    .step_by(EYE)
                    .map(|w| w.as_f64().unwrap())
                    .sum::<f64>()
            })
            .sum();
        assert!((total - if i < 24 { 0.16 } else { 0.0064 }).abs() < 1e-7);
    }
    for val in [0.0063, 64.1] {
        job["retrieval"]["question"] = json!(val);
        assert!(run(serde_json::from_value(job.clone())?).is_err());
    }
    job["retrieval"]["question"] = json!(0.16);
    job["timed_visual"]["regulator"]["learn"] = json!(false);
    assert!(run(serde_json::from_value(job)?).is_err());
    Ok(())
}

#[test]
fn refuse_invalid_local_budget_settings() -> Result<()> {
    let request = json!({"seed":1,"timed_visual":{},"lessons":[],"probes":[{"cue":[]}]});
    for caps in [
        json!({}),
        json!({"prediction":1.0}),
        json!({"question":0.16}),
        json!({"gate":0.01}),
        json!({"motor":130.}),
        json!({"code":0.003}),
        json!({"code":33.}),
    ] {
        let mut job = request.clone();
        job["retrieval"] = caps;
        assert!(run(serde_json::from_value(job)?).is_err());
    }
    let mut job = request;
    job["timed_visual"]["maintenance"] = json!({"caps":{"gate":1.0},"every":0});
    assert!(run(serde_json::from_value(job.clone())?).is_err());
    job["timed_visual"]["maintenance"]["every"] = json!(1);
    job["timed_visual"]["learn_gate"] = json!(false);
    assert!(run(serde_json::from_value(job)?).is_err());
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
