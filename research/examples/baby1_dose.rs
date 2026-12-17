//! Mild changes to positive projection strength on copies of a live replay.

#[allow(dead_code)]
#[path = "baby1_native.rs"]
mod baseline;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    baseline::afferent::dose::run()
}
