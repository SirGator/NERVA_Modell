#[allow(dead_code)]
mod native {
    include!("../../timing_native/src/main.rs");
    include!("stream.rs");
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    native::serve(std::io::stdin().lock(), std::io::stdout().lock())
}
