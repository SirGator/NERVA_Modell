//! Offline receptor counterfactual on a restored motor-regulated agent.

use super::{
    Agent, Grid, Mode, Receptors, Result, SENSORY_RESIDUAL_GAIN, receptor_pulses, regular,
};
use serde::Deserialize;
use std::io::{Read, Write};
use std::path::{Path, PathBuf};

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

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Transfer {
    checkpoint: PathBuf,
    output: PathBuf,
    prior: PathBuf,
    width: usize,
    height: usize,
}

fn prime(path: &Path, width: usize, height: usize) -> Result<Receptors> {
    let bytes = Grid::rgb_bytes(width, height)? as u64;
    let prior = regular(path, bytes)?;
    let mut receptors = Receptors::new(Grid::new(8, 8)?);
    let sample = receptors.pool(&prior, width, height)?;
    receptors.tick(&sample, false);
    Ok(receptors)
}

pub fn prepare_transfer(input: impl Read) -> Result<()> {
    let plan: Transfer = serde_json::from_reader(input)?;
    let mut agent = Agent::resume(&plan.checkpoint)?;
    if agent.mode != Mode::JointMotorRegulation || agent.clock == 0 {
        return Err(
            "receptor transfer requires an observed plastic motor-regulated checkpoint".into(),
        );
    }
    agent.adapting_receptors = Some(prime(&plan.prior, plan.width, plan.height)?);
    agent.mode = Mode::JointSensoryAdaptation;
    agent.save(&plan.output)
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
    let mut receptors = plan
        .prior
        .as_ref()
        .map(|path| prime(path, plan.width, plan.height))
        .transpose()?;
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
            let mut source = Agent::new(
                90601,
                Mode::JointMotorRegulation,
                super::super::Competition::Baseline,
            )?;
            let mut rgb = [32; 192];
            source.observe(&rgb, 8, 8, false)?;
            source.save(&checkpoint)?;
            let original = fs::read(&checkpoint)?;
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
            let primed = execute(Some(&prior))?;
            assert_ne!(baseline, primed);
            let transferred = dir.join("transfer.ndm");
            let transfer = json!({"checkpoint":checkpoint,"output":transferred,"prior":prior,
                                  "width":8,"height":8});
            prepare_transfer(serde_json::to_vec(&transfer)?.as_slice())?;
            let mut agent = Agent::resume(&transferred)?;
            for line in std::str::from_utf8(&primed)?.lines() {
                let mut expected: serde_json::Value = serde_json::from_str(line)?;
                expected["mode"] = json!("joint-sensory-adaptation");
                assert_eq!(agent.observe(&rgb, 8, 8, false)?, expected);
            }
            assert_eq!(original, fs::read(&checkpoint)?);
            Ok(())
        };
        let result = probe();
        fs::remove_dir_all(dir)?;
        result
    }
}
