use super::*;

fn sample(negative: bool) -> Value {
    let key = if negative { -255 } else { 255 };
    let frame = json!([[0, [key, key, key]]]);
    json!({"width":5,"height":3,
           "settings":{"direct":1.1,"neighbor":0.0,"threshold":48,"rate":0.3,"feedback":"subtract"},
           "exposure":[frame],"tests":[frame,[[0,[key/2,key/2,key/2]]],[],frame]})
}

#[test]
fn single_polarity_cancels_and_recovers_opposite_contrast() -> Result<()> {
    for negative in [false, true] {
        let study: Study = serde_json::from_value(sample(negative))?;
        let out = run(study)?;
        assert_eq!(
            out["exposure"][0]["signal"],
            json!([if negative { -1 } else { 1 }])
        );
        assert_eq!(out["tests"][0]["signal"], json!([]));
        assert_eq!(
            out["tests"][1]["signal"],
            json!([if negative { 1 } else { -1 }])
        );
        assert_eq!(out["tests"][2]["spikes"], json!([]));
        assert_eq!(out["tests"][0], out["tests"][3]);
    }
    Ok(())
}

#[test]
fn removing_plasticity_or_return_preserves_the_original_field() -> Result<()> {
    for mode in ["rate", "feedback"] {
        let mut job = sample(false);
        job["settings"][mode] = if mode == "rate" {
            json!(0.0)
        } else {
            json!("cut")
        };
        let out = run(serde_json::from_value(job)?)?;
        assert_eq!(out["tests"][0]["signal"], json!([1]));
        assert_eq!(out["tests"][0]["cue"], out["exposure"][0]["cue"]);
    }
    Ok(())
}

#[test]
fn changing_unused_probes_cannot_change_training_or_other_responses() -> Result<()> {
    let mut job = sample(false);
    let first = run(serde_json::from_value(job.clone())?)?;
    job["tests"][3] = json!([[14, [-200, -200, -200]]]);
    let second = run(serde_json::from_value(job)?)?;
    assert!(first["cells"].as_u64() < second["cells"].as_u64());
    for i in 0..3 {
        for key in ["signal", "cue"] {
            assert_eq!(first["tests"][i][key], second["tests"][i][key]);
        }
    }
    assert_eq!(
        first["exposure"][0]["signal"],
        second["exposure"][0]["signal"]
    );
    Ok(())
}

#[test]
fn six_nearby_predictions_fill_a_hole_without_recruiting_its_input() -> Result<()> {
    let mut job = sample(false);
    job["settings"]["neighbor"] = json!(0.17);
    let point = |i: usize| json!([i, [255, 255, 255]]);
    for (count, expected) in [(5, json!([7])), (6, json!([]))] {
        let surround: Vec<_> = [0, 1, 2, 5, 7, 10]
            .into_iter()
            .take(count)
            .map(point)
            .collect();
        let mut full = surround.clone();
        full.push(point(6));
        job["exposure"] = json!([surround]);
        job["tests"] = json!([full]);
        let out = run(serde_json::from_value(job.clone())?)?;
        assert_eq!(out["tests"][0]["signal"], expected);
        let center = out["pixels"]
            .as_array()
            .unwrap()
            .iter()
            .position(|v| v == 6)
            .unwrap();
        assert!(out["weights"][center * 2].as_f64().unwrap() < 0.00011);
    }
    Ok(())
}

#[test]
fn direct_receptors_keep_the_48_level_boundary_and_signed_zero_address() -> Result<()> {
    let mut job = sample(false);
    job["exposure"] = json!([]);
    job["tests"] = json!([[
        [0, [-48, -48, -48]],
        [1, [47, 47, 47]],
        [2, [48, 48, 48]],
        [3, [-47, -47, -47]]
    ]]);
    let out = run(serde_json::from_value(job)?)?;
    assert_eq!(out["tests"][0]["signal"], json!([-1, 3]));
    Ok(())
}

#[test]
fn onset_detectors_require_each_polarity_and_keep_the_same_arrival_time() -> Result<()> {
    let mut job = sample(false);
    let one = json!([
        [0, [255, 255, 255]],
        [1, [255, 255, 255]],
        [3, [-255, -255, -255]]
    ]);
    let two = json!([
        [0, [255, 255, 255]],
        [1, [255, 255, 255]],
        [3, [-255, -255, -255]],
        [4, [-255, -255, -255]]
    ]);
    job["exposure"] = json!([two]);
    job["tests"] = json!([one, two, []]);
    let before = run(serde_json::from_value(job.clone())?)?;
    job["settings"]["onset"] = json!({"minimum":2,"both":true});
    let after = run(serde_json::from_value(job.clone())?)?;
    assert_eq!(before["weights"], after["weights"]);
    assert_eq!(after["tests"][0]["signal"], json!([1, 2, -4]));
    assert_eq!(after["tests"][1]["signal"], json!([]));
    assert_eq!(after["tests"][2]["spikes"], json!([]));
    let spikes = after["tests"][1]["spikes"].as_array().unwrap();
    assert!(spikes.contains(&json!([0, 21])) && spikes.contains(&json!([2, 101])));
    job["settings"]["onset"]["both"] = json!(false);
    let either = run(serde_json::from_value(job.clone())?)?;
    assert_eq!(either["tests"][0]["signal"], before["tests"][0]["signal"]);
    job["settings"]["onset"]["minimum"] = json!(0);
    assert!(run(serde_json::from_value(job)?).is_err());
    Ok(())
}

#[test]
fn four_neighbors_can_be_used_during_practice_or_only_in_a_frozen_probe() -> Result<()> {
    let study = |a: f32, b: f32, delay: u64| -> Result<Value> {
        let exposure = json!([
            [1, [255, 255, 255]],
            [5, [255, 255, 255]],
            [7, [255, 255, 255]],
            [11, [255, 255, 255]],
            [4, [-255, -255, -255]]
        ]);
        let mut complete = exposure.clone();
        complete
            .as_array_mut()
            .unwrap()
            .push(json!([6, [255, 255, 255]]));
        let item = json!({"width":5,"height":3,
            "settings":{"rate":0.3,"threshold":48,"onset":{"minimum":1,"both":true},
                        "spread":{"strength":a,"probe":b,"delay":delay},
                        "direct":0.7,"neighbor":0.0,"feedback":"subtract"},
            "exposure":[exposure],"tests":[complete]});
        run(serde_json::from_value(item)?)
    };
    let off = study(0., 0., 30)?;
    let recall = study(0., 0.049, 30)?;
    let learned = study(0.049, 0., 30)?;
    let late = study(0.049, 0.049, 1200)?;
    assert_eq!(off["weights"], recall["weights"]);
    assert_eq!(off["exposure"], recall["exposure"]);
    assert_eq!(off["weights"], late["weights"]);
    assert_ne!(off["weights"], learned["weights"]);
    assert_eq!(off["tests"][0]["signal"], json!([7]));
    assert_eq!(recall["tests"][0]["signal"], json!([]));
    assert_eq!(learned["tests"][0]["signal"], json!([]));
    assert_eq!(late["tests"][0]["signal"], json!([7]));
    Ok(())
}

#[test]
fn alignment_follows_a_new_displacement_at_every_presentation() -> Result<()> {
    let panel = |veto: f32, reverse: bool, center_only: bool| -> Result<Value> {
        let frame = |p: usize| json!([[p, [255, 255, 255]], [p + 1, [-255, -255, -255]]]);
        let mut tests = Vec::new();
        for delta in [-10, -9, -8, -1, 0, 1, 8, 9, 10, 2, -2] {
            tests.push(frame((30_i32 + delta) as usize));
        }
        tests.push(json!([]));
        tests.push(json!([[30, [255, 255, 255]]]));
        tests.push(frame(29));
        let item = json!({"width":9,"height":7,
            "settings":{"rate":0.3,"threshold":48,"onset":{"minimum":1,"both":true},
                        "spread":{"strength":0.049,"probe":0.049,"delay":30},
                        "alignment":{"veto":veto,"reverse":reverse,"center_only":center_only},
                        "direct":0.7,"neighbor":0.0,"feedback":"subtract"},
            "exposure":[frame(30)],"tests":tests});
        run(serde_json::from_value(item)?)
    };
    let active = panel(0.5, false, false)?;
    let crossed = panel(0.5, true, false)?;
    let tied = panel(0., false, false)?;
    let fixed = panel(0., false, true)?;
    for r in [&crossed, &tied, &fixed] {
        for k in ["weights", "contacts", "cells", "pixels"] {
            assert_eq!(r[k], active[k]);
        }
    }
    let empty = json!([]);
    for i in 0..9 {
        assert_eq!(active["tests"][i]["signal"], empty);
        assert_eq!(crossed["tests"][i]["signal"] == empty, i == 4);
        assert_eq!(fixed["tests"][i]["signal"] == empty, i == 4);
        assert_ne!(tied["tests"][i]["signal"], empty);
    }
    assert_eq!(active["tests"][9]["signal"], json!([33, -34]));
    assert_eq!(active["tests"][10]["signal"], json!([29, -30]));
    assert_eq!(active["tests"][11]["spikes"], empty);
    assert_eq!(active["tests"][12]["signal"], json!([31]));
    assert_eq!(active["tests"][13], active["tests"][3]);
    Ok(())
}

#[test]
fn regional_prediction_requires_the_common_onset_and_nearby_activity() -> Result<()> {
    let frame = |p: usize| json!([[p, [255, 255, 255]], [p + 1, [-255, -255, -255]]]);
    let mut study = json!({
        "width":32,"height":6,
        "settings":{"rate":0.3,"threshold":48,"onset":{"minimum":1,"both":true},
            "spread":{"strength":0.049,"probe":0.049,"delay":30},
            "alignment":{"veto":0.5,"reverse":false,"center_only":false},
            "direct":0.7,"neighbor":0.0,"feedback":"subtract"},
        "exposure":[frame(67),frame(89)],
        "tests":[frame(67),frame(89),frame(66),frame(90),[],[[67,[255,255,255]]]]
    });
    let original = run(serde_json::from_value(study.clone())?)?;
    let mut trial = |mode: &str| -> Result<Value> {
        study["settings"]["regions"] = json!({"width":4,"radius":1,"minimum":2,"mode":mode});
        run(serde_json::from_value(study.clone())?)
    };
    let global = trial("global")?;
    let local = trial("local")?;
    let blocked = trial("blocked")?;
    for k in ["contacts", "cells", "pixels"] {
        assert_eq!(global[k], local[k]);
        assert_eq!(blocked[k], local[k]);
    }
    assert_eq!(original["weights"], global["weights"]);
    assert_ne!(local["weights"], global["weights"]);
    assert_ne!(local["weights"], blocked["weights"]);
    for i in 0..6 {
        for key in ["signal", "cue"] {
            assert_eq!(original["tests"][i][key], global["tests"][i][key]);
        }
    }
    for i in 0..4 {
        assert_eq!(local["tests"][i]["signal"], json!([]));
        assert_eq!(global["tests"][i]["signal"].as_array().unwrap().len(), 2);
        assert_eq!(blocked["tests"][i]["signal"].as_array().unwrap().len(), 2);
    }
    assert_eq!(local["tests"][4]["spikes"], json!([]));
    assert_eq!(local["tests"][5]["signal"], json!([68]));
    for (field, bad) in [("width", 0), ("width", 65), ("radius", 3), ("minimum", 0)] {
        let mut item = study.clone();
        item["settings"]["regions"][field] = json!(bad);
        assert!(run(serde_json::from_value(item)?).is_err());
    }
    study["settings"]
        .as_object_mut()
        .unwrap()
        .remove("alignment");
    assert!(run(serde_json::from_value(study)?).is_err());
    Ok(())
}

#[test]
fn local_relays_keep_their_anatomical_inputs_across_sparse_rebuilds() -> Result<()> {
    let path = crate::state::scratch("retinal-regions");
    let first = Files {
        load: None,
        save: Some(path.clone()),
    };
    let second = Files {
        load: Some(path.clone()),
        save: None,
    };
    let image = json!([[285, [255, 255, 255]], [286, [-255, -255, -255]]]);
    let mut item = json!({"width":32,"height":12,
        "settings":{"rate":0.3,"threshold":48,"onset":{"minimum":1,"both":true},
            "spread":{"strength":0.049,"probe":0.049,"delay":30},
            "alignment":{"veto":0.5,"reverse":false,"center_only":false},
            "regions":{"width":4,"radius":1,"minimum":2,"mode":"local"},
            "support":{"center":1.0,"lateral":0.0,"restore":true,"learn":false,"focus":"opposite"},
            "direct":0.7,"neighbor":0.0,"feedback":"subtract"},
        "exposure":[image],"tests":[]});
    let saved = evaluate(serde_json::from_value(item.clone())?, &first)?;
    item["tests"] = json!([[[0, [255, 255, 255]], [1, [-255, -255, -255]]], image, []]);
    let whole = run(serde_json::from_value(item.clone())?)?;
    item["exposure"] = json!([]);
    let restored = evaluate(serde_json::from_value(item.clone())?, &second)?;
    assert_ne!(restored["pixels"], saved["pixels"]);
    assert_eq!(whole["tests"], restored["tests"]);
    assert_eq!(restored["tests"][1]["supported"], json!([]));
    assert_eq!(restored["tests"][0]["signal"], json!([1, -2]));
    item["settings"]["regions"]["radius"] = json!(0);
    assert!(evaluate(serde_json::from_value(item)?, &second).is_err());
    std::fs::remove_file(path)?;
    Ok(())
}

#[test]
fn reaching_the_boundary_restarts_from_the_same_initial_weights() -> Result<()> {
    let rows = json!([
        [16, [255, 255, 255]],
        [17, [255, 255, 255]],
        [18, [255, 255, 255]],
        [23, [255, 255, 255]],
        [30, [255, 255, 255]],
        [0, [-255, -255, -255]]
    ]);
    let item = json!({"width":7,"height":7,"exposure":[rows],"tests":[rows],
        "settings":{"rate":0.3,"threshold":48,"onset":{"minimum":1,"both":true},
                    "spread":{"strength":0.049,"probe":0.049,"delay":30},
                    "direct":0.7,"neighbor":0.0,"feedback":"subtract"}});
    let job: Study = serde_json::from_value(item.clone())?;
    let trial = |r| attempt(&job, &Files::default(), &[], &[], Field::new(&job, &[], r)?);
    assert!(trial(1).unwrap_err().is::<EdgeReached>());
    assert_eq!(trial(2)?, run(serde_json::from_value(item)?)?);
    Ok(())
}

#[test]
fn restored_predictions_follow_physical_addresses_across_new_test_fields() -> Result<()> {
    let path = crate::state::scratch("field");
    let save = Files {
        load: None,
        save: Some(path.clone()),
    };
    let load = Files {
        load: Some(path.clone()),
        save: None,
    };
    let mut study = sample(false);
    study["exposure"] = json!([[[14, [255, 255, 255]]]]);
    study["tests"] = json!([]);
    let saved = evaluate(serde_json::from_value(study.clone())?, &save)?;
    let state: Snapshot = load.read(TAG)?.unwrap();
    assert_eq!(state.memory.len(), 1);
    assert_eq!(state.memory[0].0, 14);
    study["tests"] = json!([[[14, [255, 255, 255]], [0, [255, 255, 255]]], []]);
    let full = run(serde_json::from_value(study.clone())?)?;
    assert_ne!(saved["pixels"], full["pixels"]);
    study["exposure"] = json!([]);
    let reloaded = evaluate(serde_json::from_value(study.clone())?, &load)?;
    assert_eq!(full["tests"], reloaded["tests"]);
    assert_eq!(full["weights"], reloaded["weights"]);
    assert_eq!(reloaded["tests"][0]["signal"], json!([1]));
    let mut redirected = study.clone();
    redirected["settings"]["spatial"] = json!("paired");
    assert!(evaluate(serde_json::from_value(redirected)?, &load).is_err());
    let mut second = study.clone();
    second["settings"]["secondary_local"] = json!(true);
    assert!(evaluate(serde_json::from_value(second)?, &load).is_err());
    study["settings"]["secondary_local"] = json!(false);
    assert_eq!(
        evaluate(serde_json::from_value(study.clone())?, &load)?,
        reloaded
    );
    study["width"] = json!(6);
    assert!(evaluate(serde_json::from_value(study.clone())?, &load).is_err());
    study["width"] = json!(5);
    study["settings"]["direct"] = json!(0.9);
    assert!(evaluate(serde_json::from_value(study)?, &load).is_err());
    std::fs::remove_file(path)?;
    Ok(())
}

#[test]
fn joined_electrodes_measure_the_same_spikes_and_keep_the_original_addresses() -> Result<()> {
    let mut job = sample(false);
    job["tests"][0] = json!([
        [1, [250, 250, 250]],
        [4, [-128, -128, -128]],
        [6, [190, 190, 190]]
    ]);
    let local = run(serde_json::from_value(job.clone())?)?;
    job["settings"]["spatial"] = json!("paired");
    let mut expected = run(serde_json::from_value(job.clone())?)?;
    assert!(expected["settings"].get("secondary_local").is_none());
    for key in ["exposure", "tests"] {
        for (frame, other) in expected[key]
            .as_array_mut()
            .unwrap()
            .iter_mut()
            .zip(local[key].as_array().unwrap())
        {
            frame["cue"].as_array_mut().unwrap().extend(
                other["cue"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|i| json!(i.as_u64().unwrap() + 128)),
            );
        }
    }
    job["settings"]["secondary_local"] = json!(true);
    expected["settings"]["secondary_local"] = json!(true);
    let measured = run(serde_json::from_value(job)?)?;
    assert_eq!(measured, expected);
    // Sparse images can activate fewer than 24 receptors per field.
    let active = measured["tests"][0]["cue"].as_array().unwrap();
    assert!(active.iter().any(|i| i.as_u64().unwrap() < 128));
    assert!(active.iter().any(|i| i.as_u64().unwrap() >= 128));
    assert_eq!(measured["tests"][2]["cue"], json!([]));
    Ok(())
}

#[test]
fn retinal_measurement_keeps_the_same_signed_residual_learning_and_spikes() -> Result<()> {
    let mut job = sample(false);
    job["tests"][0] = json!([
        [1, [250, 250, 250]],
        [4, [-128, -128, -128]],
        [6, [190, 190, 190]]
    ]);
    let original = run(serde_json::from_value(job.clone())?)?;
    for mode in ["single", "paired", "broad", "focal"] {
        job["settings"]["spatial"] = json!(mode);
        let out = run(serde_json::from_value(job.clone())?)?;
        for key in ["weights", "cells", "pixels", "contacts"] {
            assert_eq!(out[key], original[key]);
        }
        for key in ["exposure", "tests"] {
            for (record, base) in out[key]
                .as_array()
                .unwrap()
                .iter()
                .zip(original[key].as_array().unwrap())
            {
                for property in ["spikes", "changes", "signal"] {
                    assert_eq!(record[property], base[property]);
                }
            }
        }
        assert_eq!(out["tests"][2]["cue"], json!([]));
    }
    job["settings"]["spatial"] = json!("unknown");
    assert!(serde_json::from_value::<Study>(job).is_err());
    Ok(())
}

#[test]
fn local_support_uses_two_neural_layers_and_preserves_contrast_sign() -> Result<()> {
    let dot = |p: usize| json!([p, [255, 255, 255]]);
    let off = |p: usize| json!([p, [-255, -255, -255]]);
    let mut study = sample(false);
    study["width"] = json!(12);
    study["height"] = json!(8);
    study["exposure"] = json!([]);
    study["settings"]["support"] =
        json!({"center":0.88,"lateral":0.08,"restore":true,"learn":false});
    study["tests"] = json!([
        [dot(26), dot(27), dot(28), dot(60), off(81), off(82)],
        [dot(26), dot(27)],
        [dot(26), dot(27), off(28)],
        [off(26), off(27), off(28)],
        [dot(23), dot(24), dot(25)],
        []
    ]);
    let full = run(serde_json::from_value(study.clone())?)?;
    assert_eq!(
        full["tests"][0]["signal"],
        json!([27, 28, 29, 61, -82, -83])
    );
    assert_eq!(full["tests"][0]["supported"], json!([27, 28, 29]));
    assert_eq!(full["tests"][3]["supported"], json!([-27, -28, -29]));
    for i in [1, 2, 4, 5] {
        assert_eq!(full["tests"][i]["supported"], json!([]));
        assert_eq!(full["tests"][i]["cue"], json!([]));
    }
    study["settings"]["support"]["restore"] = json!(false);
    let core = run(serde_json::from_value(study.clone())?)?;
    assert_eq!(core["tests"][0]["supported"], json!([28]));
    assert_eq!(core["cells"], full["cells"]);
    assert_eq!(core["contacts"], full["contacts"]);
    study["settings"]["support"]["lateral"] = json!(0.2);
    assert!(run(serde_json::from_value(study)?).is_err());
    Ok(())
}

#[test]
fn aligned_prediction_releases_only_the_expected_retinal_polarity() -> Result<()> {
    let active = json!([[30, [255, 255, 255]], [31, [-255, -255, -255]]]);
    let settings = json!({
        "rate":0.3,"threshold":48,"onset":{"minimum":1,"both":true},
        "spread":{"strength":0.049,"probe":0.049,"delay":30},
        "alignment":{"veto":0.03,"reverse":false,"center_only":true},
        "support":{"center":1.0,"lateral":0.0,"restore":false,"learn":false},
        "direct":0.7,"neighbor":0.0,"feedback":"subtract"
    });
    let mut study = json!({"width":9,"height":7,"exposure":[active],"settings":settings,
    "tests":[
        [[30,[120,120,120]],[31,[-135,-135,-135]],[29,[255,255,255]]],
        [[29,[255,255,255]]],
        active,[]
    ]});
    let plain = run(serde_json::from_value(study.clone())?)?;
    assert_eq!(plain["tests"][0]["supported"], json!([30, -31, 32]));
    let mut shape = None;
    for (name, expected) in [
        ("opposite", json!([-31, 32])),
        ("same", json!([])),
        ("global", json!([])),
        ("disconnected", json!([30, -31, 32])),
    ] {
        study["settings"]["support"]["focus"] = json!(name);
        let out = run(serde_json::from_value(study.clone())?)?;
        assert_eq!(out["tests"][0]["supported"], expected, "{name}");
        assert_eq!(out["tests"][1]["supported"], json!([30]));
        for i in [2, 3] {
            assert_eq!(out["tests"][i]["supported"], json!([]));
        }
        for k in ["weights", "pixels", "centers"] {
            assert_eq!(out[k], plain[k]);
        }
        for i in 0..4 {
            assert_eq!(out["tests"][i]["signal"], plain["tests"][i]["signal"]);
        }
        let size = out["pixels"].as_array().unwrap().len() as u64;
        let graph = (
            out["cells"].as_u64().unwrap(),
            out["contacts"].as_u64().unwrap(),
        );
        assert_eq!(graph.0, plain["cells"].as_u64().unwrap() + 2 * size);
        assert_eq!(graph.1, plain["contacts"].as_u64().unwrap() + 38 * size);
        assert_eq!(*shape.get_or_insert(graph), graph);
    }
    study["settings"]
        .as_object_mut()
        .unwrap()
        .remove("alignment");
    assert!(run(serde_json::from_value(study)?).is_err());
    Ok(())
}

#[test]
fn contrast_pools_require_a_strong_center_and_respect_the_signed_outer_ring() -> Result<()> {
    let study = |surround: f32, veto: f32, motion: bool| {
        let patch = |intensity: i16| -> Vec<_> {
            [48, 49, 50, 59, 60, 61, 70, 71]
                .into_iter()
                .map(|p| json!([p, [intensity, intensity, intensity]]))
                .collect()
        };
        let mut extended = patch(180);
        extended.extend([json!([58, [180, 180, 180]]), json!([62, [180, 180, 180]])]);
        let mut moving = patch(180);
        moving.push(json!([12, [-180, -180, -180]]));
        let mut hole = patch(255);
        hole.remove(4);
        hole.push(json!([72, [255, 255, 255]]));
        json!({"width":11,"height":11,"exposure":[],"settings":{
            "rate":0.3,"threshold":48,"onset":{"minimum":1,"both":true},
            "spread":{"strength":0.049,"probe":0.049,"delay":30},
            "alignment":{"veto":0.0,"reverse":false,"center_only":true},
            "support":{"center":1.0,"lateral":0.0,"restore":false,"learn":false,"focus":"disconnected",
              "contrast":{"level":180,"minimum":7,"surround":surround,"motion":motion,"veto":veto}},
            "direct":0.7,"neighbor":0.0,"feedback":"subtract"},
            "tests":[patch(180),patch(-180),patch(179),extended,hole,moving,[],patch(180)]})
    };
    let response = |s, v, m| run(serde_json::from_value(study(s, v, m))?);
    let observed = response(1., 1.2, true)?;
    let control = response(1., 0., true)?;
    let center = response(0., 1.2, true)?;
    let always = response(1., 1.2, false)?;
    for k in ["weights", "centers", "contacts", "cells", "pixels"] {
        for item in [&control, &center, &always] {
            assert_eq!(observed[k], item[k]);
        }
    }
    for k in [0, 1] {
        assert_eq!(observed["tests"][k]["supported"], json!([]));
        assert_eq!(
            control["tests"][k]["supported"].as_array().unwrap().len(),
            8
        );
    }
    for k in [2, 3, 4, 5] {
        let test = &observed["tests"][k];
        assert!(!test["signal"].as_array().unwrap().is_empty());
        assert_eq!(test["supported"], test["signal"]);
    }
    // The full left column has seven active sites in its window when
    // extended. The missing lower-right corner leaves only six on the right.
    assert_eq!(center["tests"][3]["supported"], json!([63]));
    assert_eq!(always["tests"][5]["supported"], json!([-13]));
    assert_eq!(observed["tests"][6]["spikes"], json!([]));
    assert_eq!(observed["tests"][0], observed["tests"][7]);
    for (name, value) in [
        ("level", json!(256)),
        ("minimum", json!(10)),
        ("surround", json!(-0.1)),
        ("veto", json!(1.7)),
    ] {
        let mut job = study(1., 1.2, true);
        job["settings"]["support"]["contrast"][name] = value;
        assert!(run(serde_json::from_value(job)?).is_err());
    }
    Ok(())
}

#[test]
fn directional_pools_keep_weak_and_solid_strokes_and_allow_one_continuation() -> Result<()> {
    let scene = |open: bool, weak: bool, solid: bool| {
        let patch = |value: i16, ids: &[usize], other: &[(usize, i16)]| -> Vec<_> {
            ids.iter()
                .map(|&p| (p, value))
                .chain(other.iter().copied())
                .map(|(p, v)| json!([p, [v, v, v]]))
                .collect()
        };
        let ids = [48, 49, 50, 59, 60, 61, 70, 71];
        json!({"width":11,"height":11,"exposure":[],"settings":{
            "rate":0.3,"threshold":48,"onset":{"minimum":1,"both":true},
            "spread":{"strength":0.049,"probe":0.049,"delay":30},
            "alignment":{"veto":0.0,"reverse":false,"center_only":true},
            "support":{"center":1.0,"lateral":0.0,"restore":false,"learn":false,"focus":"disconnected",
              "contrast":{"level":160,"minimum":7,"surround":1.,"motion":true,"veto":1.2,
                "edges":{"faint":24,"open":open,"weak":weak,"solid":solid}}},
            "direct":0.7,"neighbor":0.0,"feedback":"subtract"},
            "tests":[patch(160,&ids,&[]),patch(-160,&ids[1..],&[]),
                patch(160,&ids,&[(36,50)]),patch(160,&ids,&[(36,50),(84,50)]),
                patch(160,&ids,&[(72,80)]),patch(160,&ids,&[(72,160)]),
                patch(159,&ids,&[]),[],patch(160,&ids,&[])]})
    };
    let evaluate = |a, b, c| run(serde_json::from_value(scene(a, b, c))?);
    let z = evaluate(true, true, true)?;
    let closed = evaluate(false, true, true)?;
    let mixed = evaluate(true, false, true)?;
    let filled = evaluate(true, true, false)?;
    for k in ["weights", "centers", "contacts", "cells", "pixels"] {
        for r in [&closed, &mixed, &filled] {
            assert_eq!(r[k], z[k]);
        }
    }
    let tests = &z["tests"];
    assert_eq!(tests[0]["supported"], json!([]));
    assert_eq!(tests[1]["supported"], json!([]));
    assert_eq!(tests[2]["supported"], json!([37]));
    assert_eq!(closed["tests"][2]["supported"], tests[2]["signal"]);
    for i in [3, 4, 5, 6] {
        assert_eq!(tests[i]["supported"], tests[i]["signal"]);
        assert!(!tests[i]["signal"].as_array().unwrap().is_empty());
    }
    assert_eq!(mixed["tests"][4]["supported"], json!([73]));
    assert_eq!(filled["tests"][5]["supported"], json!([]));
    assert_eq!(tests[7]["spikes"], json!([]));
    assert_eq!(tests[0], tests[8]);
    for level in [0, 160, 161] {
        let mut job = scene(true, true, true);
        job["settings"]["support"]["contrast"]["edges"]["faint"] = json!(level);
        assert!(run(serde_json::from_value(job)?).is_err());
    }
    Ok(())
}

#[test]
fn distant_support_changes_only_the_first_arbor_and_never_excites_an_empty_pixel() -> Result<()> {
    let dot = |p: usize| json!([p, [255, 255, 255]]);
    let mut study = sample(false);
    study["width"] = json!(12);
    study["height"] = json!(8);
    study["exposure"] = json!([]);
    study["settings"]["support"] = json!({
        "center":0.985,"lateral":0.01,"restore":true,"learn":false,
        "span":{"radius":4,"inner":1,"outer":4}
    });
    study["tests"] = json!([
        [dot(24), dot(27), dot(28)],
        [dot(24), dot(25), dot(26)],
        [dot(23), dot(24), dot(25)],
        [dot(22), dot(23), dot(24), dot(25)],
        []
    ]);
    let full = run(serde_json::from_value(study.clone())?)?;
    assert_eq!(full["tests"][0]["supported"], json!([25, 28, 29]));
    assert_eq!(full["tests"][1]["supported"], json!([25, 26, 27]));
    for i in 2..5 {
        assert_eq!(full["tests"][i]["supported"], json!([]));
    }
    study["settings"]["support"]["span"]["outer"] = json!(1);
    let near = run(serde_json::from_value(study.clone())?)?;
    assert_eq!(near["cells"], full["cells"]);
    assert_eq!(near["contacts"], full["contacts"]);
    assert_eq!(near["tests"][0]["supported"], json!([]));
    assert_eq!(near["tests"][1]["supported"], json!([25, 26, 27]));
    for (inner, outer, r) in [(0, 1, 1), (3, 2, 4), (1, 3, 2), (1, 4, 5)] {
        study["settings"]["support"]["span"] = json!({"radius":r,"inner":inner,"outer":outer});
        assert!(run(serde_json::from_value(study.clone())?).is_err());
    }
    study["settings"]["support"]["span"] = json!({"radius":4,"inner":1,"outer":4});
    study["settings"]["support"]["lateral"] = json!(0.08);
    assert!(run(serde_json::from_value(study)?).is_err());
    Ok(())
}

#[test]
fn learned_local_support_survives_reload_across_different_sparse_fields() -> Result<()> {
    let path = crate::state::scratch("support");
    let save = Files {
        load: None,
        save: Some(path.clone()),
    };
    let load = Files {
        load: Some(path.clone()),
        save: None,
    };
    let mut job = sample(false);
    job["width"] = json!(12);
    job["height"] = json!(8);
    job["settings"]["feedback"] = json!("cut");
    job["settings"]["support"] = json!({"center":0.88,"lateral":0.08,"restore":true,"learn":true});
    job["exposure"] = json!([[
        [26, [255, 255, 255]],
        [27, [255, 255, 255]],
        [28, [255, 255, 255]]
    ]]);
    job["tests"] = json!([]);
    evaluate(serde_json::from_value(job.clone())?, &save)?;
    let data: Extended = load.read(SUPPORT_TAG)?.unwrap();
    assert_eq!(data.centers.len(), 1);
    assert_eq!(data.centers[0].0, 27);
    assert!(data.centers[0].1[0] > 0.92);
    assert_eq!(data.centers[0].1[1], 0.88);
    job["tests"] = json!([
        [[27, [255, 255, 255]], [28, [255, 255, 255]]],
        [[0, [255, 255, 255]], [1, [255, 255, 255]]],
        []
    ]);
    let full = run(serde_json::from_value(job.clone())?)?;
    job["exposure"] = json!([]);
    let restored = evaluate(serde_json::from_value(job.clone())?, &load)?;
    for k in ["centers", "weights", "tests"] {
        assert_eq!(restored[k], full[k]);
    }
    assert_eq!(restored["tests"][0]["supported"], json!([28, 29]));
    assert_eq!(restored["tests"][1]["supported"], json!([]));
    job["settings"]["support"]["learn"] = json!(false);
    assert!(evaluate(serde_json::from_value(job)?, &load).is_err());
    std::fs::remove_file(path)?;
    Ok(())
}

#[test]
fn reject_invalid_signed_pixel_data() -> Result<()> {
    for image in [
        json!([[15, [9, 8, 7]]]),
        json!([[0, [0, 0, 0]]]),
        json!([[1, [1, 1, 1]], [1, [2, 2, 2]]]),
        json!([[2, [256, 255, 255]]]),
    ] {
        let mut job = sample(false);
        job["exposure"][0] = image;
        assert!(run(serde_json::from_value(job)?).is_err());
    }
    Ok(())
}
