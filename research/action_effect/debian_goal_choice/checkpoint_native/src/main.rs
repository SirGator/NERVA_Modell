#[allow(dead_code)]
mod native {
    include!("../../timing_native/src/main.rs");
    include!("../../online_native/src/stream.rs");
    include!("archive.rs");
    include!("durable.rs");
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    native::serve_durable(std::io::stdin().lock(), std::io::stdout().lock())
}
