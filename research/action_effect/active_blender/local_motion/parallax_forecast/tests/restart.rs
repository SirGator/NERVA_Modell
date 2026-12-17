use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};

use serde_json::{Value, json};

const BINARY: &str = env!("CARGO_BIN_EXE_nerva-active-blender-parallax-forecast");

struct Work(PathBuf);

impl Work {
    fn new() -> Self {
        // Keep the large images on the same filesystem as the isolated build target.
        let parent = Path::new(BINARY).parent().unwrap();
        let path = parent.join(format!("forecast-restart-test-{}", std::process::id()));
        fs::create_dir(&path).unwrap();
        Self(path)
    }
}

impl Drop for Work {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn process(job: &Value, flags: &[&str]) -> Output {
    let mut child = Command::new(BINARY)
        .args(flags)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(&serde_json::to_vec(job).unwrap())
        .unwrap();
    child.wait_with_output().unwrap()
}

fn reply(job: &Value, flags: &[&str]) -> Value {
    let result = process(job, flags);
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    serde_json::from_slice(&result.stdout).unwrap()
}

fn rejected(job: &Value, flags: &[&str], reason: &str) {
    let result = process(job, flags);
    assert!(!result.status.success());
    assert!(result.stdout.is_empty());
    assert!(
        String::from_utf8_lossy(&result.stderr).contains(reason),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
}

fn frame(slow: u64, fast: u64) -> Vec<[u64; 2]> {
    (0..5)
        .flat_map(|y| [slow, fast].map(move |x| [500, (y * 32 + x) * 6]))
        .collect()
}

#[test]
fn cold_process_resume_retains_pending_learning_and_rejects_wrong_state() {
    let work = Work::new();
    let middle = work.0.join("middle.nerva");
    let full = work.0.join("full.nerva");
    let resumed = work.0.join("resumed.nerva");
    let short = json!({"a":frame(4,20),"b":frame(5,22),"c":frame(6,23),"motor":0});
    let long = json!({"a":frame(4,20),"b":frame(5,22),"c":frame(7,24),"motor":3});
    let mut withheld = long.clone();
    withheld["c"] = Value::Null;
    let probes = vec![short.clone(), long.clone(), withheld];
    let training = (0..3)
        .flat_map(|_| [short.clone(), long.clone()])
        .collect::<Vec<_>>();
    let job = |train: &[Value], probe: &[Value]| json!({"architecture":"cohort","training":train,"probes":probe});
    let entire = reply(
        &job(&training, &probes),
        &["--checkpoint-out", full.to_str().unwrap()],
    );
    let before = reply(
        &job(&training[..2], &[]),
        &["--checkpoint-out", middle.to_str().unwrap()],
    );
    let expected_hash = before["checkpoint"]["hash"].as_str().unwrap();
    let continuation = job(&training[2..], &probes);
    let flags = [
        "--resume",
        middle.to_str().unwrap(),
        "--expect-completed",
        "2",
        "--expect-hash",
        expected_hash,
    ];
    let after = reply(
        &continuation,
        &[&flags[..], &["--checkpoint-out", resumed.to_str().unwrap()]].concat(),
    );
    assert_eq!(before["checkpoint"]["completed"], 2);
    assert_eq!(after["checkpoint"]["completed"], 6);
    assert_eq!(after["checkpoint"], entire["checkpoint"]);
    let traces = entire["training"].as_array().unwrap();
    assert_eq!(before["training"].as_array().unwrap(), &traces[..2]);
    assert_eq!(after["training"].as_array().unwrap(), &traces[2..]);
    assert!(after["training"][0]["weight_changes"].as_u64().unwrap() > 0);
    assert_eq!(after["probes"], entire["probes"]);
    assert!(
        after["probes"][1]["early"]["fast"]
            .as_array()
            .unwrap()
            .len()
            > 0
    );
    assert_eq!(after["probes"][1]["early"], after["probes"][2]["early"]);
    assert_eq!(fs::read(full).unwrap(), fs::read(resumed).unwrap());

    let mut stale = flags;
    stale[3] = "1";
    rejected(&continuation, &stale, "completed sequence mismatch");
    let mut wrong_hash = flags;
    wrong_hash[5] = "0000000000000000";
    rejected(&continuation, &wrong_hash, "expected hash");
    let mut wrong_architecture = continuation.clone();
    wrong_architecture["architecture"] = json!("cohort_permuted");
    rejected(&wrong_architecture, &flags, "architecture, control");
    let mut wrong_control = continuation.clone();
    wrong_control["control"] = json!("frozen");
    rejected(&wrong_control, &flags, "architecture, control");

    let malformed = work.0.join("broken.nerva");
    fs::write(&malformed, b"NERVAFORECAST\0\x01broken").unwrap();
    rejected(
        &continuation,
        &[
            "--resume",
            malformed.to_str().unwrap(),
            "--expect-completed",
            "2",
        ],
        "truncated",
    );
    rejected(
        &job(&[], &[]),
        &["--checkpoint-out", middle.to_str().unwrap()],
        "exists",
    );
    assert_eq!(
        reply(&job(&[], &probes), &flags)["probes"]
            .as_array()
            .unwrap()
            .len(),
        3
    );
}
