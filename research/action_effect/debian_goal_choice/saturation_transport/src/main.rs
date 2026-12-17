#[allow(dead_code)]
mod native {
    include!(concat!(env!("OUT_DIR"), "/benchmark.rs"));
    include!("saturation.rs");
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    native::run_saturation()
}
