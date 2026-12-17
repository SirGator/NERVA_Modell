use std::{env, fs, path::PathBuf};

fn main() {
    // Reuse the published, unchanged frozen Baby-1-Copy checkpoint reader.
    let original = "../../../examples/baby1_transport.rs";
    println!("cargo:rerun-if-changed={original}");
    let benchmark = fs::read_to_string(original).expect("native Baby-1 transport source");
    let offset = benchmark
        .split_inclusive('\n')
        .take_while(|line| line.starts_with("//!") || line.trim().is_empty())
        .map(str::len)
        .sum::<usize>();
    let path = PathBuf::from(env::var_os("OUT_DIR").expect("Cargo OUT_DIR"));
    fs::write(path.join("benchmark.rs"), &benchmark[offset..])
        .expect("include original checkpoint reader");
}
