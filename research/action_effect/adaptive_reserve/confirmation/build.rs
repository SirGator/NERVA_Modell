use std::{env, fs, path::PathBuf};

fn main() {
    // Reuse the versioned benchmark byte-for-byte, apart from its leading
    // inner doc comments which cannot appear inside Rust's include! macro.
    let original = "../../../examples/action_effect.rs";
    println!("cargo:rerun-if-changed={original}");
    let benchmark = fs::read_to_string(original).expect("native action-effect benchmark");
    let offset = benchmark
        .split_inclusive('\n')
        .take_while(|line| line.starts_with("//!") || line.trim().is_empty())
        .map(str::len)
        .sum::<usize>();
    let path = PathBuf::from(env::var_os("OUT_DIR").expect("Cargo OUT_DIR"));
    fs::write(path.join("benchmark.rs"), &benchmark[offset..]).expect("include native benchmark");
}
