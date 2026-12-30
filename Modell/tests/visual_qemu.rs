use std::{
    fs,
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
};

fn smoke(options: &[&str]) -> serde_json::Value {
    let unique = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    let output_dir =
        std::env::temp_dir().join(format!("nerva-visual-test-{}-{unique}", std::process::id()));
    let output = Command::new(env!("CARGO_BIN_EXE_nerva-vm"))
        .args(["smoke", "--steps", "40", "--output"])
        .arg(&output_dir)
        .args(options)
        .output()
        .unwrap();
    assert!(
        output.status.success(),
        "stdout: {}\nstderr: {}\nartifacts: {}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr),
        output_dir.display()
    );
    let report: serde_json::Value =
        serde_json::from_slice(&fs::read(output_dir.join("report.json")).unwrap()).unwrap();
    for field in [
        "sensory_spikes",
        "motor_spikes",
        "key_frames",
        "weight_changes",
    ] {
        assert!(
            report[field].as_u64().unwrap() > 0,
            "missing {field}: {report}"
        );
    }
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("QMP_KEYBOARD_PASS"));
    assert!(stdout.contains("QMP_FULL_KEYBOARD_PASS"));
    assert_eq!(report["motor_channels"], 105);
    assert_eq!(report["keyboard_layout"], "de-iso105");
    assert_eq!(report["keyboard_feedback_verified"], true);
    assert_eq!(report["full_layout_verified"], true);
    assert_eq!(report["processing_neurons"], 256);
    assert_eq!(report["model_kind"], "Recurrent");
    for field in [
        "core_spikes",
        "raw_motor_feedback_arrivals",
        "executed_action_copy_arrivals",
    ] {
        assert!(
            report[field].as_u64().unwrap() > 0,
            "missing recurrent {field}: {report}"
        );
    }
    assert_eq!(
        fs::read_to_string(output_dir.join("keyboard-layout.csv"))
            .unwrap()
            .lines()
            .count(),
        106
    );
    assert!(stdout.contains("VISUAL_CONTROL_PASS"));
    let snapshot = |file: &str| -> serde_json::Value {
        serde_json::from_slice(&fs::read(output_dir.join(file)).unwrap()).unwrap()
    };
    if options.contains(&"--core-graph") {
        assert_eq!(
            report["core_graph"],
            serde_json::json!({"initial":"core-initial.json","final":"core-final.json"})
        );
        let before = snapshot("core-initial.json");
        let after = snapshot("core-final.json");
        assert_eq!(before["parts"], after["parts"]);
        assert_eq!(before["cells"], after["cells"]);
        let links = |g: &serde_json::Value| {
            g["contacts"]
                .as_array()
                .unwrap()
                .iter()
                .map(|edge| {
                    let n = |k: &str| edge[k].as_u64().unwrap();
                    (n("id"), (n("source"), n("target")))
                })
                .collect::<std::collections::BTreeMap<_, _>>()
        };
        let mut live = links(&before);
        assert_eq!(live.len(), 1024);
        for line in fs::read_to_string(output_dir.join("structure.csv"))
            .unwrap()
            .lines()
            .skip(1)
        {
            let fields = line.split(',').collect::<Vec<_>>();
            let n = |i: usize| fields[i].parse::<u64>().unwrap();
            match fields[1] {
                "formed" => assert!(live.insert(n(2), (n(3), n(4))).is_none()),
                "pruned" => assert!(live.remove(&n(2)).is_some()),
                _ => panic!("unrecognized structural change"),
            }
        }
        assert_eq!(live, links(&after));
        assert_eq!(report["final_core_synapses"], live.len());
    } else {
        assert!(report.get("core_graph").is_none());
        assert!(!output_dir.join("core-initial.json").exists());
        assert!(!output_dir.join("core-final.json").exists());
    }
    if options.contains(&"--learning-summary") {
        let summary = &report["learning_summary"];
        assert_eq!(summary["weight_changes"], report["weight_changes"]);
        let counts = summary["windows"].as_object().unwrap();
        assert_eq!(
            counts.values().map(|n| n.as_u64().unwrap()).sum::<u64>(),
            40
        );
        assert!(counts["weight_changed"].as_u64().unwrap() > 0);
        assert_eq!(summary["requests"], 0); // both guest recipes use the pair rule
    } else {
        assert!(report.get("learning_summary").is_none());
    }
    let ledger = output_dir.join("learning.jsonl");
    if options.contains(&"--learning-audit") {
        assert_eq!(report["learning_audit"], "learning.jsonl");
        let rows: Vec<serde_json::Value> = fs::read_to_string(ledger)
            .unwrap()
            .lines()
            .map(|l| serde_json::from_str(l).unwrap())
            .collect();
        assert_eq!(rows.len(), 40);
        for (index, row) in rows.iter().enumerate() {
            assert_eq!(row["start_us"], index * 50_000 + 1);
            assert_eq!(row["end_us"], (index + 1) * 50_000);
            assert_eq!(row["tagged"], 0);
            assert_eq!(row["delayed"], serde_json::json!([]));
        }
        assert_eq!(
            report["weight_changes"],
            rows.iter()
                .map(|r| r["weight_changes"].as_u64().unwrap())
                .sum::<u64>()
        );
    } else {
        assert!(!ledger.exists());
        assert!(report.get("learning_audit").is_none());
    }
    fs::remove_dir_all(output_dir).unwrap();
    report
}

#[test]
#[ignore = "requires QEMU, binutils and local Unix sockets; run explicitly"]
fn real_vga_guest_responds_to_keys_and_neural_pixel_feedback() {
    let report = smoke(&[]);
    for field in ["formed", "pruned"] {
        assert!(
            report[field].as_u64().unwrap() > 0,
            "missing recurrent {field}: {report}"
        );
    }
    assert!(report.get("hemispheres").is_none());
    assert_eq!(report["requested_learning_rule"], "Automatic");
    assert_eq!(report["learning_rule"], "PairStdp");
}

#[test]
#[ignore = "requires QEMU, binutils and local Unix sockets; run explicitly"]
fn guest_preserves_fixed_bridges_and_counts_actual_growth_when_enabled() {
    use serde_json::json;
    let initial =
        json!({"local":[192,192,192,192],"incoming":[64,64,64,64],"outgoing":[64,64,64,64]});
    let dynamic = smoke(&[
        "--hemispheres",
        "4",
        "--layers",
        "4",
        "--learning-summary",
        "--core-graph",
    ]);
    assert_eq!(dynamic["hemispheres"]["initial"], initial);
    assert_eq!(
        dynamic["hemispheres"]["recipe"]["tissue"],
        json!({"Layers":4})
    );
    let graph = &dynamic["hemispheres"]["final"];
    let sum = |name: &str| {
        graph[name]
            .as_array()
            .unwrap()
            .iter()
            .map(|n| n.as_u64().unwrap())
            .sum::<u64>()
    };
    assert_eq!(sum("incoming"), sum("outgoing"));
    let n = sum("local") + sum("outgoing");
    assert_eq!(dynamic["final_core_synapses"], n);
    assert_eq!(
        n + dynamic["pruned"].as_u64().unwrap(),
        1024 + dynamic["formed"].as_u64().unwrap()
    );
    assert_ne!(*graph, initial);

    let fixed = smoke(&[
        "--hemispheres",
        "4",
        "--clusters",
        "4",
        "--architecture",
        "hippocampal",
        "--fixed-topology",
        "--no-neuromodulation",
        "--learning-audit",
        "--core-graph",
        "--learning-summary",
        "--learning-rule",
        "pair",
    ]);
    assert_eq!(fixed["hemispheres"]["initial"], initial);
    assert_eq!(fixed["hemispheres"]["final"], initial);
    assert_eq!(
        fixed["hemispheres"]["recipe"]["tissue"],
        json!({"Clusters":4})
    );
    assert_eq!(fixed["learning_rule"], "PairStdp");
    assert_eq!(fixed["requested_learning_rule"], "PairStdp");
    assert_eq!(fixed["neuromodulation"], false);
    assert_eq!(fixed["formed"], 0);
    assert_eq!(fixed["pruned"], 0);
}
