//! Optional native experiment around the unchanged action-effect benchmark.

#[allow(dead_code)]
mod benchmark {
    include!(concat!(env!("OUT_DIR"), "/benchmark.rs"));
    include!("local.rs");
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    benchmark::run_local_experiment()
}
