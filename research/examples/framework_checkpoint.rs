//! Cross-revision VM host check. Synthetic frames, no running guest or keyboard access.
//! Keep this probe buildable with the LR-0074 public API.
use nerva_qemu::{Result, capture::Frame, vision_encoder::Encoding};
use nerva_vm::model::{Architecture, KeyboardLayout, Model, ModelConfig, ModelKind};
use std::path::PathBuf;

fn present(model: &mut Model, epoch: usize) -> Result<()> {
    let rgb = (0..32 * 24)
        .flat_map(|i| {
            let value = if ((i % 32 + epoch * 3) % 11) < 3 {
                255
            } else {
                0
            };
            [value, value / 2, 255 - value]
        })
        .collect();
    let step = model.step(&Frame::new(32, 24, rgb)?)?;
    model.record_executed_keys(&step.keys)?;
    println!(
        "{epoch} {} {} {} {} {:?} {:?}",
        step.start_us,
        step.end_us,
        step.sensory_spikes,
        step.weight_changes,
        step.core_events,
        step.keys
    );
    Ok(())
}

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let output = PathBuf::from(args.next().ok_or("expected new output directory")?);
    let source = args.next().map(PathBuf::from);
    std::fs::create_dir(&output)?;
    for (name, kind, architecture, neuromodulation) in [
        ("direct", ModelKind::Direct, Architecture::Cortical, false),
        (
            "recurrent",
            ModelKind::Recurrent,
            Architecture::Cortical,
            false,
        ),
        (
            "modulated",
            ModelKind::Recurrent,
            Architecture::Hippocampal,
            true,
        ),
    ] {
        let config = ModelConfig {
            seed: 7501,
            kind,
            architecture,
            neuromodulation,
            encoding: Encoding::Change,
            keyboard: KeyboardLayout::Ad,
            ..Default::default()
        };
        let mut model = Model::with_pixel_resolution(config, 8)?;
        for epoch in 0..3 {
            present(&mut model, epoch)?;
        }
        let path = format!("{name}.bin");
        model.save_checkpoint(output.join(&path))?;
        let mut restored = Model::load_checkpoint(source.as_ref().unwrap_or(&output).join(&path))?;
        if !model.same_replay_state(&restored) {
            return Err(format!("{name} restored state differs").into());
        }
        for epoch in 3..6 {
            present(&mut model, epoch)?;
            present(&mut restored, epoch)?;
            if !model.same_replay_state(&restored) {
                return Err(format!("{name} divergence after frame {epoch}").into());
            }
        }
        restored.save_checkpoint(output.join(format!("{name}-end.bin")))?;
    }
    Ok(())
}
