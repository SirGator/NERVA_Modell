//! Optional admission of executed physical commands in the native Baby-1 tissue.

#[allow(dead_code)]
#[path = "baby1_native.rs"]
mod baseline;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    baseline::action_copy::run_with_action_copy()
}
