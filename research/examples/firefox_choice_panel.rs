//! Compare frozen action readout across the same archived Firefox-context images.
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::Model;
use serde::Deserialize;
use serde_json::json;
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
struct Checkpoint {
    path: PathBuf,
    model: String,
    offset: u64,
}
#[derive(Deserialize)]
struct Sample {
    frame: PathBuf,
    toolbar_visible: bool,
    source_block: usize,
    source_index: usize,
    frame_hash: String,
}
#[derive(Deserialize)]
struct Experiment {
    checkpoints: Vec<Checkpoint>,
    frames: Vec<Sample>,
    windows: usize,
}
fn main() -> Result<()> {
    let request: Experiment = serde_json::from_reader(io::stdin().lock())?;
    let images = request
        .frames
        .iter()
        .map(|sample| Frame::read_ppm(&sample.frame))
        .collect::<Result<Vec<_>>>()?;
    let mut arms = Vec::new();
    for checkpoint in request.checkpoints {
        let mut model = Model::load_checkpoint(checkpoint.path)?;
        model.freeze()?;
        let mut frames = Vec::new();
        for (sample, image) in request.frames.iter().zip(&images) {
            let mut probe = model.diagnostic_fork()?;
            let mut windows = Vec::new();
            for index in 0..request.windows {
                probe.record_executed_keys(&[])?;
                let step = probe.step(image)?;
                assert_eq!(step.end_us, (checkpoint.offset + index as u64 + 1) * 50_000);
                assert_eq!(step.weight_changes, 0);
                let keys = probe
                    .desktop_keys()
                    .iter()
                    .map(|key| key.qcode())
                    .collect::<Vec<_>>();
                windows.push(json!({"keys":keys,"motor":step.motor_counts}));
            }
            frames.push(
                json!({"toolbar_visible":sample.toolbar_visible,"block":sample.source_block,
                "index":sample.source_index,"frame":sample.frame_hash,"windows":windows}),
            );
        }
        arms.push(json!({"model":checkpoint.model,"offset":checkpoint.offset,"frames":frames}));
    }
    println!("{}", json!({"arms":arms}));
    Ok(())
}
