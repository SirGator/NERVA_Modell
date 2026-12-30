//! The offline single-frame command must use the live interface and never create a guest.

use nerva_qemu::{capture::Frame, vision_encoder::Encoding};
use nerva_vm::model::{LearningRule, Model, ModelConfig, SensorConfig, hemispheres::Hemispheres};
use serde_json::{Value, json};
use std::{
    fs,
    path::Path,
    process::{Command, Output},
};

fn probe(image: &Path, options: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_nerva-vm"))
        .args(["probe"])
        .arg(image)
        .args([
            "--sensor-resolution",
            "8",
            "--fixed-topology",
            "--hemispheres",
            "4",
        ])
        .args(options)
        .env("QEMU_SYSTEM_X86_64", "/no-qemu-required")
        .output()
        .unwrap()
}

#[test]
fn single_frame_spikes_match_the_live_model() -> nerva_vm::Result<()> {
    let path = std::env::temp_dir().join(format!("nerva-probe-{}.ppm", std::process::id()));
    let mut bytes = b"P6\n8 8\n255\n".to_vec();
    bytes.extend([240; 192]);
    fs::write(&path, &bytes)?;
    let result = probe(&path, &[]);
    let audited = probe(&path, &["--learning-audit"]);
    let compact = probe(&path, &["--learning-summary"]);
    let graph = probe(&path, &["--core-graph"]);
    let combined = probe(&path, &["--learning-summary", "--learning-audit"]);
    for options in [
        vec!["--steps", "2"],
        vec!["--pulse-keys"],
        vec!["--record-frames"],
        vec!["--dashboard"],
        vec!["--output", "invalid-probe-session"],
    ] {
        assert!(!probe(&path, &options).status.success());
    }
    fs::write(&path, b"P6\n8 8\n255\nshort")?;
    let invalid = probe(&path, &[]);
    fs::remove_file(&path)?;
    assert!(!invalid.status.success());
    assert!(invalid.stdout.is_empty());
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    assert!(
        audited.status.success(),
        "{}",
        String::from_utf8_lossy(&audited.stderr)
    );
    let out: Value = serde_json::from_slice(&result.stdout)?;
    assert!(graph.status.success());
    let mut exported: Value = serde_json::from_slice(&graph.stdout)?;
    let snapshot = exported
        .as_object_mut()
        .unwrap()
        .remove("core_graph")
        .unwrap();
    assert_eq!(exported, out);
    assert_eq!(snapshot["contacts"].as_array().unwrap().len(), 1024);
    assert_eq!(snapshot["cells"].as_array().unwrap().len(), 256);
    let mut other: Value = serde_json::from_slice(&audited.stdout)?;
    let audit = other.as_object_mut().unwrap().remove("learning").unwrap();
    assert_eq!(out, other);
    assert!(compact.status.success() && combined.status.success());
    let mut both: Value = serde_json::from_slice(&combined.stdout)?;
    let mut summary: Value = serde_json::from_slice(&compact.stdout)?;
    assert_eq!(
        both.as_object_mut().unwrap().remove("learning").unwrap(),
        audit
    );
    assert_eq!(both, summary);
    let totals = summary
        .as_object_mut()
        .unwrap()
        .remove("learning_summary")
        .unwrap();
    assert_eq!(summary, out);
    assert_eq!(totals["weight_changes"], audit["weight_changes"]);
    assert_eq!(totals["integrations"], 0);
    assert_eq!(totals["requests"], 0);
    assert!(totals.get("direct_spacing").is_none());
    assert_eq!(totals["windows"]["weight_changed"], 1);
    let mut live = Model::with_hemispheres(
        ModelConfig {
            development: false,
            ..Default::default()
        },
        SensorConfig::pixels(8, Encoding::Brightness),
        LearningRule::Automatic,
        &Hemispheres::balanced(256, 4, 1)?,
    )?;
    let step = live.step(&Frame::from_ppm(&bytes)?)?;
    assert!(!step.core_events.is_empty());
    assert!(!step.motor_events.is_empty());
    assert_eq!(audit["weight_changes"], step.weight_changes);
    assert_eq!(
        out["frame"],
        json!({
            "width":8,"height":8,"start_us":1,"end_us":50000,"input":step.sensory_spikes,
            "core":step.core_events,
            "motor":step.motor_events.iter().map(|e|(e.channel,e.at_us)).collect::<Vec<_>>(),
            "keys":step.keys.iter().map(|k|k.qcode()).collect::<Vec<_>>(),
            "changes":step.weight_changes,"formed":0,"pruned":0,
        })
    );
    Ok(())
}
