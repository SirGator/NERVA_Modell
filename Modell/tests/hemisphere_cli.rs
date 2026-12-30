//! Exercise the live model constructor and argument validation without a QEMU guest.

use serde_json::{Value, json};
use std::process::{Command, Output};

fn run(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_nerva-vm"))
        .args(["inspect", "--sensor-resolution", "16"])
        .args(args)
        .output()
        .unwrap()
}

fn inspect(args: &[&str]) -> Value {
    let output = run(args);
    assert!(
        output.status.success(),
        "{args:?} {}",
        String::from_utf8_lossy(&output.stderr)
    );
    serde_json::from_slice(&output.stdout).unwrap()
}

#[test]
fn defaults_keep_the_spatial_core_and_pixel_encoder() {
    let original = inspect(&[]);
    assert_eq!(original["hemispheres"], Value::Null);
    assert!(original.get("connections").is_none());
    assert_eq!(original["learning_rule"], "PairStdp");
    assert_eq!(original["config"]["neuromodulation"], false);
    assert_eq!(original["sensor"]["coding"], "Poisson");
    assert_eq!(original["core_contacts"], 1024);
    let single = inspect(&["--hemispheres", "1"]);
    for key in [
        "config",
        "sensor",
        "neurons",
        "contacts",
        "core_contacts",
        "learning_rule",
    ] {
        assert_eq!(original[key], single[key]);
    }
    assert_eq!(
        single["hemispheres"],
        json!({"sizes":[256],"bridges":0,"tissue":"Mixed"})
    );
    assert_eq!(
        single["connections"],
        json!({"local":[1024],"incoming":[0],"outgoing":[0]})
    );
    let uneven = inspect(&["--hemispheres", "3"]);
    assert_eq!(uneven["hemispheres"]["sizes"], json!([86, 85, 85]));
    assert_eq!(uneven["connections"]["incoming"], json!([85, 86, 85]));
}

#[test]
fn layered_graph_reports_actual_contacts_and_automatic_learning_rule() {
    let a = inspect(&[
        "--architecture",
        "hippocampal",
        "--hemispheres",
        "4",
        "--layers",
        "4",
        "--bridges",
        "1",
        "--visual-exposure",
    ]);
    let b = inspect(&[
        "--visual-exposure",
        "--layers",
        "4",
        "--architecture",
        "hippocampal",
        "--hemispheres",
        "4",
    ]);
    assert_eq!(a, b);
    assert_eq!(a["config"]["neuromodulation"], true);
    assert_eq!(a["config"]["development"], true);
    assert_eq!(a["learning_rule"], "ThreeFactor");
    assert_eq!(a["visual_exposure"], true);
    assert_eq!(
        a["hemispheres"],
        json!({"sizes":[64,64,64,64],"bridges":1,"tissue":{"Layers":4}})
    );
    assert_eq!(
        a["connections"],
        json!({"local":[192,192,192,192],"incoming":[64,64,64,64],"outgoing":[64,64,64,64]})
    );
    let disabled = inspect(&[
        "--no-neuromodulation",
        "--architecture",
        "hippocampal",
        "--hemispheres",
        "4",
    ]);
    assert_eq!(disabled["config"]["neuromodulation"], false);
    assert_eq!(disabled["learning_rule"], "ThreeFactor");
    assert_eq!(
        inspect(&["--neuromodulation"])["learning_rule"],
        "ThreeFactor"
    );
}

#[test]
fn asymmetric_groups_and_change_encoding_share_the_live_pixel_path() {
    let a = inspect(&[
        "--hemisphere-sizes",
        "64,192",
        "--clusters",
        "4",
        "--encoding",
        "change",
        "--fixed-topology",
    ]);
    assert_eq!(a["sensor"], inspect(&["--encoding", "change"])["sensor"]);
    assert_eq!(a["sensor"]["coding"], "OnOff");
    assert_eq!(a["config"]["development"], false);
    assert_eq!(a["hemispheres"]["tissue"], json!({"Clusters":4}));
    assert_eq!(
        a["connections"],
        json!({"local":[192,576],"incoming":[192,64],"outgoing":[64,192]})
    );
    let smaller = inspect(&[
        "--bridges",
        "0",
        "--hemisphere-sizes",
        "32,96",
        "--processing",
        "128",
    ]);
    assert_eq!(
        smaller["connections"],
        json!({"local":[128,384],"incoming":[0,0],"outgoing":[0,0]})
    );
}

#[test]
fn explicit_learning_does_not_change_the_profile_or_graph() {
    for (profile, modulation, expected) in [
        ("cortical", "--no-neuromodulation", "PairStdp"),
        ("cortical", "--neuromodulation", "ThreeFactor"),
        ("hippocampal", "--no-neuromodulation", "ThreeFactor"),
        ("hippocampal", "--neuromodulation", "ThreeFactor"),
    ] {
        let flags = ["--architecture", profile, modulation, "--hemispheres", "4"];
        let original = inspect(&flags);
        assert_eq!(original["requested_learning_rule"], "Automatic");
        assert_eq!(original["learning_rule"], expected);
        for (arg, name) in [
            ("pair", "PairStdp"),
            ("three", "ThreeFactor"),
            ("automatic", expected),
        ] {
            let mut args = vec!["--learning-rule", arg];
            args.extend(flags);
            let mut changed = inspect(&args);
            assert_eq!(changed["learning_rule"], name);
            assert_eq!(
                changed["requested_learning_rule"],
                if arg == "automatic" {
                    "Automatic"
                } else {
                    name
                }
            );
            changed["learning_rule"] = original["learning_rule"].clone();
            changed["requested_learning_rule"] = original["requested_learning_rule"].clone();
            assert_eq!(changed, original);
        }
    }
    let plain = inspect(&["--learning-rule", "three", "--frozen"]);
    assert_eq!(plain["learning_rule"], "ThreeFactor");
    assert_eq!(plain["config"]["learning"], false);
    assert_eq!(plain["hemispheres"], Value::Null);
    let accumulated = inspect(&[
        "--architecture",
        "hippocampal",
        "--learning-rule",
        "three-accumulated",
    ]);
    assert_eq!(plain["weight_update_mode"], "DirectF32");
    assert_eq!(accumulated["learning_rule"], "ThreeFactor");
    assert_eq!(accumulated["weight_update_mode"], "Accumulated");
    assert_eq!(
        accumulated["requested_learning_rule"],
        "ThreeFactorAccumulated"
    );
}

#[test]
fn bad_recipes_fail_before_creating_a_session() {
    for s in [
        "--learning-audit",
        "--learning-summary",
        "--learning-rule",
        "--learning-rule unknown",
        "--learning-rule three --learning-rule pair",
        "--hemispheres",
        "--hemispheres 0",
        "--hemispheres 1 --bridges 1",
        "--hemispheres 2 --model direct",
        "--clusters 4",
        "--bridges 0",
        "--hemispheres 4 --layers 6",
        "--hemispheres 2 --bridges 5",
        "--hemispheres 2 --bridges 1 --bridges 2",
        "--hemispheres 2 --layers 4 --clusters 4",
        "--hemispheres 2 --hemisphere-sizes 128,128",
        "--hemisphere-sizes 1,255",
        "--hemisphere-sizes 64,63",
        "--hemisphere-sizes 0,256",
        "--hemispheres 257",
        "--hemisphere-sizes 18446744073709551615,257",
        "--record-frames",
        "--dashboard",
        "--output should-never-create-a-session",
    ] {
        let output = run(&s.split_whitespace().collect::<Vec<_>>());
        assert_eq!(output.status.code(), Some(1), "{s}");
        assert!(output.stdout.is_empty(), "{s}");
        assert!(
            String::from_utf8_lossy(&output.stderr).starts_with("nerva-vm: "),
            "{s}"
        );
    }
}
