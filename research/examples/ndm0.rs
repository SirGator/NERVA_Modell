//! LR-0085. One stationary tissue, one clock and one set of ongoing local traces.
//! Observation on disposable forks never affects development.
#[path = "ndm0/development.rs"]
mod development;
#[path = "ndm0/lab.rs"]
mod lab;
#[path = "ndm0/senses.rs"]
mod senses;
#[path = "ndm0/stream.rs"]
mod stream;

include!("ndm0/organism.rs");

fn main() -> Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    if args.is_empty() {
        lab::run()
    } else {
        stream::run(&args)
    }
}
