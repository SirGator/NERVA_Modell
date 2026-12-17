//! Paired acute changes in excitatory association-to-motor projections.

#[allow(dead_code)]
#[path = "baby1_native.rs"]
mod baseline;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    baseline::afferent::run()
}
