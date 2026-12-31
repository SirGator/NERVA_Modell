//! Optional sidecar for the H275 research reconstruction.
use serde::Serialize;
use std::fs::{File, OpenOptions};
use std::io::{BufWriter, Write};
use std::sync::{Mutex, OnceLock};

pub const ENV: &str = "NERVA_H275_EVIDENCE_FILE";
type Sink = Mutex<BufWriter<File>>;
static OUTPUT: OnceLock<Sink> = OnceLock::new();
static COPY_TARGETS: OnceLock<Vec<usize>> = OnceLock::new();

pub fn start(owners: &[u8], ports: usize) -> std::io::Result<()> {
    if let Some(path) = std::env::var_os(ENV) {
        let file = OpenOptions::new().write(true).create_new(true).open(path)?;
        let mut first = vec![None; ports];
        for (target, &owner) in owners.iter().enumerate() {
            if owner != 0 {
                first[usize::from(owner) - 1].get_or_insert(target);
            }
        }
        let mut targets: Vec<_> = first.into_iter().flatten().collect();
        targets.sort_unstable();
        COPY_TARGETS.set(targets).expect("single copy-target table");
        OUTPUT
            .set(Mutex::new(BufWriter::new(file)))
            .expect("single output");
    }
    Ok(())
}

pub fn sink() -> Option<&'static Sink> {
    OUTPUT.get()
}

pub fn sample(local: usize, target: usize, owner: usize) -> bool {
    local < 4
        || (8_000..=113_000).contains(&local) && (local - 8_000).is_multiple_of(15_000)
        || owner != 0
            && COPY_TARGETS
                .get()
                .expect("copy targets installed with sidecar")
                .binary_search(&target)
                .is_ok()
}

#[derive(Serialize)]
pub struct Electrical {
    pub before: f32,
    pub threshold: f32,
    pub refractory: bool,
}

#[derive(Serialize)]
pub struct Row {
    pub tick: u32,
    pub target: usize,
    pub copy_owner: usize,
    pub visual: u16,
    pub visual_drive: f64,
    pub copy_drive: f64,
    pub sources: [usize; 4],
    pub recurrent: [f64; 4],
    pub sum: f32,
    pub electrical: Option<Electrical>,
    pub after: f32,
    pub spike: bool,
}

pub fn write(sink: &Sink, row: &Row) {
    let mut buffer = sink.lock().expect("sidecar lock");
    serde_json::to_writer(&mut *buffer, row).expect("write sidecar row");
    buffer.write_all(b"\n").expect("write sidecar newline");
}

pub fn finish() -> std::io::Result<()> {
    if let Some(output) = sink() {
        output.lock().expect("sidecar lock").flush()?;
    }
    Ok(())
}
