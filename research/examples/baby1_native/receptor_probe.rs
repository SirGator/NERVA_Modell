//! Offline receptor counterfactual on a restored motor-regulated agent.

use super::{
    Agent, Grid, Mode, Receptors, Result, SENSORY_RESIDUAL_GAIN, receptor_pulses, regular,
};
use serde::Deserialize;
use std::io::{Read, Write};
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    checkpoint: PathBuf,
    frame: PathBuf,
    prior: Option<PathBuf>,
    width: usize,
    height: usize,
    windows: usize,
}

pub fn run(input: impl Read, mut output: impl Write) -> Result<()> {
    let plan: Plan = serde_json::from_reader(input)?;
    if plan.windows == 0 {
        return Err("a receptor probe needs at least one observation window".into());
    }
    let mut agent = Agent::resume(&plan.checkpoint)?;
    if !matches!(
        agent.mode,
        Mode::JointMotorRegulation | Mode::FrozenMotorRegulation
    ) {
        return Err(
            "a receptor probe needs a motor-regulated checkpoint without receptor adaptation"
                .into(),
        );
    }
    let bytes = Grid::rgb_bytes(plan.width, plan.height)? as u64;
    let frame = regular(&plan.frame, bytes)?;
    let mut receptors = if let Some(path) = plan.prior {
        let prior = regular(&path, bytes)?;
        let mut receptors = Receptors::new(Grid::new(8, 8)?);
        let sample = receptors.pool(&prior, plan.width, plan.height)?;
        receptors.tick(&sample, false);
        Some(receptors)
    } else {
        None
    };
    for _ in 0..plan.windows {
        let result = if let Some(receptors) = &mut receptors {
            let pulses = receptor_pulses(
                receptors,
                &frame,
                plan.width,
                plan.height,
                SENSORY_RESIDUAL_GAIN,
            )?;
            agent.run_pulses(&pulses, false, |_| false)?
        } else {
            agent.observe(&frame, plan.width, plan.height, false)?
        };
        serde_json::to_writer(&mut output, &result)?;
        writeln!(output)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    use std::fs;

    #[test]
    fn existing_motor_checkpoint_accepts_stationary_and_changed_receptor_histories() -> Result<()> {
        let dir = std::env::temp_dir().join(format!("baby1-receptor-probe-{}", std::process::id()));
        fs::create_dir(&dir)?;
        let probe = || -> Result<()> {
            let checkpoint = dir.join("start.ndm");
            let source = Agent::new(
                90601,
                Mode::JointMotorRegulation,
                super::super::Competition::Baseline,
            )?;
            source.save(&checkpoint)?;
            let original = fs::read(&checkpoint)?;
            let mut rgb = [32; 192];
            let prior = dir.join("prior.rgb");
            fs::write(&prior, rgb)?;
            rgb[47] = 45;
            let frame = dir.join("frame.rgb");
            fs::write(&frame, rgb)?;
            let execute = |prior: Option<&PathBuf>| -> Result<Vec<u8>> {
                let plan = json!({"checkpoint":checkpoint,"frame":frame,"prior":prior,
                                  "width":8,"height":8,"windows":4});
                let mut out = Vec::new();
                run(serde_json::to_vec(&plan)?.as_slice(), &mut out)?;
                Ok(out)
            };
            let baseline = execute(None)?;
            assert_eq!(baseline, execute(Some(&frame))?);
            assert_ne!(baseline, execute(Some(&prior))?);
            assert_eq!(original, fs::read(&checkpoint)?);
            Ok(())
        };
        let result = probe();
        fs::remove_dir_all(dir)?;
        result
    }
}
