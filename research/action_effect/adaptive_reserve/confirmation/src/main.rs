#[allow(dead_code)]
mod benchmark {
    include!(concat!(env!("OUT_DIR"), "/benchmark.rs"));
    include!("../../src/local.rs");
    include!("confirm.rs");
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    benchmark::run_confirmation()
}
