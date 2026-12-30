use super::*;

fn study() -> Value {
    let cue = [
        4, 9, 10, 11, 16, 17, 18, 19, 38, 39, 40, 47, 53, 59, 62, 66, 68, 70, 89, 96, 109, 111,
        124, 127,
    ];
    let other = [
        3, 9, 10, 12, 17, 22, 24, 26, 31, 37, 38, 41, 51, 59, 66, 68, 72, 82, 88, 95, 96, 103, 111,
        117,
    ];
    let q = json!({"cue":cue,"context":other,"state":false,"feedback":3800});
    let mut reversed = q.clone();
    reversed["reverse"] = json!(true);
    let mut skip = q.clone();
    skip["feedback"] = Value::Null;
    let mut wait = q.clone();
    wait["feedback"] = json!(5100);
    let mut blank = q.clone();
    blank["cue"] = json!([]);
    json!({
        "seed":30001,"layout":{"parts":2,"bridges":3},
        "settings":{"prime":2400,"motor_refractory":4900,"eye":0.42,"horizontal":0.14,
            "motor":0.05,"rate":0.024,"depression":0.008,"eye_plastic":false},
        "lessons":vec![json!({"cue":cue,"effect":3});18],
        "probes":[{"cue":cue},{"cue":[]}],"at":[18],
        "forecast":{
            "outputs":[3,2],"senses":[(0..16).collect::<Vec<_>>(),(16..32).collect::<Vec<_>>()],
            "invert":false,"bundle":true,"prime":true,
            "actuation":0.55,"vision":0.13,"movement":0.115,"integration":1200.0,"mass":2.4,
            "rate":0.03,"depression":0.012,"copy_delay":400,"context_delay":1790,
            "exposure":[q,q],"probes":[q,reversed,skip,wait,blank],"test_delays":[400,10400]
        }
    })
}

#[test]
fn feedback_follows_native_action_and_cannot_change_earlier_predictions() -> Result<()> {
    let mut input = study();
    let x = crate::run(serde_json::from_value(input.clone())?)?;
    input.as_object_mut().unwrap().remove("forecast");
    let policy = crate::run(serde_json::from_value(input)?)?;
    assert_eq!(x["series"], policy["series"]);
    let f = &x["forecast"];
    assert_eq!(f["cells"], 948);
    assert_eq!(f["contacts"], 18480);
    let train = &f["exposure"][0];
    assert_eq!(train["changes"][0][0], 0);
    assert!(train["changes"][1][1].as_u64().unwrap() > 0);
    assert_eq!(
        train["before"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|s| s[1] == 801)
            .count(),
        32
    );
    let a = &f["batches"][0]["tests"];
    for (j, expected) in [0, 1, 0, 0].into_iter().enumerate() {
        assert_eq!(a[j]["action"], 0);
        assert_eq!(a[j]["lamp"], expected);
        assert_eq!(a[j]["before"], a[0]["before"]);
        assert_eq!(a[j]["changes"], json!([[0, 0], [0, 0]]));
        assert!(
            a[j]["before"]
                .as_array()
                .unwrap()
                .iter()
                .all(|s| s[1] != 801)
        );
    }
    assert_eq!(a[2]["after"], json!([]));
    assert_ne!(a[1]["after"], a[0]["after"]);
    assert_ne!(a[3]["after"], a[0]["after"]);
    assert!(a[4]["action"].is_null());
    assert!(a[4]["lamp"].is_null());
    let delayed = &f["batches"][1]["tests"][0];
    assert_eq!(delayed["action"], a[0]["action"]);
    let active = |e: &Value| {
        e.as_array()
            .unwrap()
            .iter()
            .filter(|s| (COPY..RELAY).contains(&(s[0].as_u64().unwrap() as usize)))
            .count()
    };
    assert_eq!(active(&a[0]["before"]), 8);
    assert_eq!(active(&delayed["before"]), 0);
    assert_eq!(active(&delayed["after"]), 8);
    Ok(())
}

#[test]
fn structural_exchange_is_blind_to_future_effects_and_preserves_a_sham() -> Result<()> {
    let mut x = study();
    x["forecast"]["bundle"] = json!(false);
    x["forecast"]["test_delays"] = json!([400]);
    let raw = crate::run(serde_json::from_value(x.clone())?)?;
    let input = x["lessons"][0]["cue"].clone();
    x["forecast"]["formation"] = json!({"rule":"fixed","rounds":5,"inputs":[input,[]]});
    let mut same = crate::run(serde_json::from_value(x.clone())?)?;
    let info = same["forecast"]
        .as_object_mut()
        .unwrap()
        .remove("formation")
        .unwrap();
    assert_eq!(same, raw);
    assert_eq!(info["before"], info["after"]);
    x["forecast"]["formation"]["rule"] = json!("align");
    let first = crate::run(serde_json::from_value(x.clone())?)?;
    x["forecast"]["invert"] = json!(true);
    x["forecast"]["probes"] = json!([{"cue":[],"context":[],"state":false,"feedback":null}]);
    let second = crate::run(serde_json::from_value(x.clone())?)?;
    let result = &first["forecast"]["formation"];
    assert_eq!(result, &second["forecast"]["formation"]);
    assert_ne!(result["before"], result["after"]);
    x["forecast"]["formation"]["inputs"] = json!([[1, 1]]);
    assert!(crate::run(serde_json::from_value(x)?).is_err());
    Ok(())
}

#[test]
fn trained_return_uses_only_the_two_other_native_pools() -> Result<()> {
    let mut x = study();
    let mut missing = x["forecast"]["probes"][0].clone();
    missing["feedback"] = Value::Null;
    let mut late = missing.clone();
    late["feedback"] = json!(5200);
    let mut flip = late.clone();
    flip["reverse"] = json!(true);
    x["forecast"]["probes"] = json!([missing, late, flip]);
    x["forecast"]["test_delays"] = json!([400]);
    x["forecast"]["reply"] = json!({"outputs":[0,1],"practice":[[0,0],[1,1],[0,0],[1,1],[0,0],[1,1],[0,0],[1,1]],"delay":1300});
    let a = crate::run(serde_json::from_value(x.clone())?)?;
    let f = &a["forecast"];
    assert_eq!(f["contacts"], 18992);
    assert_eq!(f["reply"]["weights"].as_array().unwrap().len(), 512);
    let prefix = |r: &Value| {
        r["after"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|v| v[1].as_u64().unwrap() < 5200)
            .cloned()
            .collect::<Vec<_>>()
    };
    let batch = &f["batches"][0]["tests"];
    for i in [1, 2] {
        assert_eq!(batch[0]["before"], batch[i]["before"]);
        assert_eq!(prefix(&batch[0]), prefix(&batch[i]));
        assert_eq!(batch[i]["action"], 0);
    }
    x["forecast"]["reply"]["cut"] = json!(true);
    let cut = crate::run(serde_json::from_value(x.clone())?)?;
    assert_eq!(f["exposure"], cut["forecast"]["exposure"]);
    assert_eq!(f["reply"], cut["forecast"]["reply"]);
    assert_eq!(
        batch[0]["before"],
        cut["forecast"]["batches"][0]["tests"][0]["before"]
    );
    assert_ne!(
        batch[2]["after"],
        cut["forecast"]["batches"][0]["tests"][2]["after"]
    );
    x["forecast"]["reply"]["outputs"] = json!([0, 2]);
    assert!(crate::run(serde_json::from_value(x)?).is_err());
    Ok(())
}

#[test]
fn inhibitory_region_observes_motor_lessons_without_extra_targets() -> Result<()> {
    let mut x = study();
    x["forecast"]["test_delays"] = json!([400]);
    x["forecast"]["reply"] = json!({"outputs":[0,1],"practice":[[0,0],[1,1],[0,0],[1,1],[0,0],[1,1],[0,0],[1,1]],"delay":1300,"refractory_us":1200});
    let run = |x: &Value| crate::run(serde_json::from_value(x.clone())?);
    let baseline = run(&x)?;
    x["forecast"]["reply"]["inhibition"] = json!({"delay":7400,"weight":0.0,"threshold":0.9});
    let open = run(&x)?;
    let f = &open["forecast"];
    assert_eq!(f["cells"], 964);
    assert_eq!(f["contacts"], 19536);
    assert_eq!(f["exposure"], baseline["forecast"]["exposure"]);
    assert_eq!(
        f["reply"]["weights"],
        baseline["forecast"]["reply"]["weights"]
    );
    let learned = &f["reply"]["inhibition"];
    let w = learned["weights"].as_array().unwrap();
    assert_eq!(w.len(), 512);
    assert!(w[0].as_f64().unwrap() > w[16].as_f64().unwrap());
    assert!(w[272].as_f64().unwrap() > w[256].as_f64().unwrap());
    for (i, t) in f["reply"]["trials"].as_array().unwrap().iter().enumerate() {
        let outputs = t["spikes"]
            .as_array()
            .unwrap()
            .iter()
            .filter_map(|s| s[0].as_u64().map(|idx| idx as usize))
            .filter(|&j| j >= TOTAL)
            .collect::<Vec<_>>();
        assert_eq!(
            outputs,
            (TOTAL + 8 * (i % 2)..TOTAL + 8 * (i % 2 + 1)).collect::<Vec<_>>()
        );
    }
    x["forecast"]["reply"]["inhibition"]["weight"] = json!(2.);
    let closed = run(&x)?;
    assert_eq!(closed["forecast"]["reply"], f["reply"]);
    x["forecast"]["reply"]["inhibition"]["cross"] = json!(true);
    let crossed = run(&x)?;
    let control = &crossed["forecast"]["reply"]["inhibition"];
    assert_eq!(control["weights"], learned["weights"]);
    assert_ne!(control["targets"], learned["targets"]);
    x["forecast"]["reply"]["inhibition"]["frozen"] = json!(true);
    let frozen = run(&x)?;
    assert!(
        frozen["forecast"]["reply"]["inhibition"]["weights"]
            .as_array()
            .unwrap()
            .iter()
            .all(|v| (v.as_f64().unwrap() - 0.001).abs() < 1e-8)
    );
    x["forecast"]["reply"]["inhibition"]["delay"] = json!(18000);
    assert!(run(&x).is_err());
    Ok(())
}

#[test]
fn motor_conflicts_cannot_emit_a_lamp() {
    assert_eq!(command(&[], [1, 2]), None);
    assert_eq!(command(&[(TRIGGER, 400)], [1, 2]), None);
    assert_eq!(
        command(&[(TRIGGER + 1, 901), (TRIGGER + 2, 905)], [1, 2]),
        None
    );
    assert_eq!(command(&[(TRIGGER + 1, 901), (TRIGGER, 905)], [1, 2]), None);
    assert_eq!(command(&[(TRIGGER + 2, 901)], [1, 2]), Some(1));
}

#[test]
fn reject_early_feedback_and_ambiguous_electrodes() -> Result<()> {
    for (pointer, value) in [
        ("/exposure/0/feedback", json!(3300)),
        ("/outputs/0", json!(2)),
        ("/senses/1/1", json!(0)),
        ("/probes/2/context", json!([8, 8])),
        ("/test_delays", json!([400, 400])),
        ("/test_delays", json!([])),
    ] {
        let mut input = study();
        *input["forecast"].pointer_mut(pointer).unwrap() = value;
        let job: Job = serde_json::from_value(input)?;
        assert!(job.forecast.as_ref().unwrap().validate(&job).is_err());
    }
    Ok(())
}

#[test]
fn late_feedback_stays_in_one_probe() {
    for reply in [false, true] {
        assert!(valid_feedback(None, reply));
        assert!(!valid_feedback(Some(3300), reply));
        assert!(valid_feedback(Some(3301), reply));
        assert!(valid_feedback(Some(12000), reply));
        assert_eq!(valid_feedback(Some(12001), reply), reply);
        assert_eq!(valid_feedback(Some(40000), reply), reply);
        assert!(!valid_feedback(Some(40001), reply));
    }
}

#[test]
fn period_changes_only_reply_triggers() {
    let mut cfg = serde_json::json!({"outputs":[3,1],"practice":[[1,3]],"delay":1300});
    let normal: return_path::Return = serde_json::from_value(cfg.clone()).unwrap();
    cfg["refractory_us"] = serde_json::json!(1200);
    let short: return_path::Return = serde_json::from_value(cfg).unwrap();
    for port in 0..4 {
        assert_eq!(normal.trigger_period(port), 32000);
        assert_eq!(
            short.trigger_period(port),
            if port % 2 == 1 { 1200 } else { 32000 }
        );
    }
}

#[test]
fn relay_timing_preserves_the_reference_and_rejects_unpaired_inputs() -> Result<()> {
    let baseline = crate::run(serde_json::from_value(study())?)?;
    let mut request = study();
    request["forecast"]["relay_timing"] = json!("middle");
    let mut replay = crate::run(serde_json::from_value(request.clone())?)?;
    let contacts = replay["forecast"]
        .as_object_mut()
        .unwrap()
        .remove("copy_contacts")
        .unwrap();
    let rows = contacts.as_array().unwrap();
    assert_eq!(rows.len(), 768);
    assert!(rows.iter().all(|edge| edge[3] == 400));
    assert_eq!(baseline, replay);

    for (field, value) in [
        ("bundle", json!(false)),
        ("exchange", json!(1)),
        ("learn_inputs", json!(true)),
    ] {
        let mut bad = request.clone();
        bad["forecast"][field] = value;
        assert!(crate::run(serde_json::from_value(bad)?).is_err());
    }
    Ok(())
}
