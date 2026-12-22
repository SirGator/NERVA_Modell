//! Offline receptor counterfactual on a restored motor-regulated agent.

use super::{
    Agent, Grid, Mode, Receptors, Result, SENSORY_RESIDUAL_GAIN, receptor_pulses, regular,
    transduce,
};
use serde::Deserialize;
use std::collections::BTreeMap;
use std::io::{Read, Write};
use std::num::NonZeroUsize;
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
    transient_windows: Option<usize>,
    address_shift: Option<NonZeroUsize>,
    #[serde(default)]
    audit_pulses: bool,
    #[serde(default)]
    freeze: bool,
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

type Pulse = (u64, usize);

fn permute_changed_addresses(contrast: &[Pulse], adapted: &[Pulse], shift: usize) -> Vec<Pulse> {
    let mut trains = BTreeMap::<usize, (Vec<u64>, Vec<u64>)>::new();
    for &(time, address) in contrast {
        trains.entry(address).or_default().0.push(time);
    }
    for &(time, address) in adapted {
        trains.entry(address).or_default().1.push(time);
    }
    // At each spatial site the six addresses represent RGB, each with ON and OFF.
    // Keep identical trains in place and preserve both colour and polarity of
    // every remaining train, including empty trains.
    let mut changed: [_; 6] = std::array::from_fn(|_| Vec::new());
    let mut output = Vec::with_capacity(adapted.len());
    for (address, (base, train)) in trains {
        if base == train {
            output.extend(train.into_iter().map(|time| (time, address)));
        } else {
            changed[address % 6].push((address, train));
        }
    }
    for group in changed.iter().filter(|group| !group.is_empty()) {
        let shift = shift % group.len();
        for (i, (_, train)) in group.iter().enumerate() {
            let address = group[(i + shift) % group.len()].0;
            output.extend(train.iter().map(|&time| (time, address)));
        }
    }
    output.sort_unstable();
    output
}

pub fn run(input: impl Read, mut output: impl Write) -> Result<()> {
    let plan: Plan = serde_json::from_reader(input)?;
    if plan.windows == 0 {
        return Err("a receptor probe needs at least one observation window".into());
    }
    let transient = plan.transient_windows.unwrap_or(plan.windows);
    if transient == 0
        || transient > plan.windows
        || (plan.address_shift.is_some() && plan.prior.is_none())
    {
        return Err("invalid transient or missing receptor history for a permutation".into());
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
    if plan.freeze {
        agent.mode = Mode::FrozenMotorRegulation;
        agent.tissue.set_learning_enabled(false);
    }
    let bytes = Grid::rgb_bytes(plan.width, plan.height)? as u64;
    let frame = regular(&plan.frame, bytes)?;
    let contrast = transduce(&frame, plan.width, plan.height)?;
    let mut receptors = plan
        .prior
        .as_ref()
        .map(|path| prime(path, plan.width, plan.height))
        .transpose()?;
    for i in 0..plan.windows {
        let adapted = if let Some(receptors) = receptors.as_mut().filter(|_| i < transient) {
            let pulses = receptor_pulses(
                receptors,
                &frame,
                plan.width,
                plan.height,
                SENSORY_RESIDUAL_GAIN,
            )?;
            Some(if let Some(shift) = plan.address_shift {
                permute_changed_addresses(&contrast, &pulses, shift.get())
            } else {
                pulses
            })
        } else {
            None
        };
        let pulses = adapted.as_deref().unwrap_or(&contrast);
        let mut result = agent.run_pulses(pulses, false, |_| false)?;
        if plan.audit_pulses {
            result["input_pulses"] = serde_json::json!(pulses);
        }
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
    fn pulse_address_control_preserves_the_timing_and_unaffected_trains() {
        let base = [(4, 0), (12, 6), (19, 12), (21, 1)];
        let adapted = [(4, 0), (7, 6), (8, 6), (20, 1), (20, 7)];
        assert_eq!(
            permute_changed_addresses(&base, &adapted, 1),
            [(4, 0), (7, 12), (8, 12), (20, 1), (20, 7)],
        );
        assert_eq!(permute_changed_addresses(&base, &adapted, 0), adapted);
    }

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
