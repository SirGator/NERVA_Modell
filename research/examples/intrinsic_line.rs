//! Offline replay of learning branches. No access to the guest.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;
use nerva::core::{Polarity, SynapseId};
use nerva::runtime::ObservationEvent;
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{
    Model,
    intrinsic::{Arm, Branch},
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::io::{self, BufRead, Write};
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    source: PathBuf,
    expected: Option<PathBuf>,
    destination: PathBuf,
    settings: protocol::Settings,
    arm: Arm,
    windows: usize,
    resume: bool,
    seed: Option<u64>,
    #[serde(default)]
    audit_zero: bool,
}

fn output(v: Value) -> Result<()> {
    let mut out = io::stdout().lock();
    serde_json::to_writer(&mut out, &v)?;
    writeln!(out)?;
    out.flush()?;
    Ok(())
}

#[path = "observe/projection.rs"]
mod projection;

fn snapshot(m: &Model) -> Result<Value> {
    let mut res = projection::statistics(m)?;
    let mut utility = [0., 0.];
    let mut release = 0;
    for s in m.network().synapses() {
        let i = usize::from(
            m.network().neuron(s.pre()).ok_or("source")?.polarity() == Polarity::Inhibitory,
        );
        utility[i] += f64::from(s.utility());
        release += usize::from(s.short_term_config().is_some());
    }
    res["stored_utility"] = json!(utility);
    res["release"] = json!(release);
    Ok(res)
}

/// Track IDs that had zero magnitude at the fork, including impulses already
/// in flight. Observation only. We never infer transmission from a weight.
#[derive(Default)]
struct SilentInput {
    delay_us: u64,
    arrivals: usize,
    nonzero: usize,
    inherited: usize,
    peak: f32,
}

fn recovery(m: &Model, cohort: &BTreeMap<SynapseId, SilentInput>) -> Result<Value> {
    let mut weights = Vec::new();
    for (&id, s) in cohort {
        let w = m
            .network()
            .synapse(id)
            .ok_or("lost visual contact")?
            .weight()
            .get();
        weights.push((id.0, s.arrivals, s.nonzero, s.inherited, s.peak, w));
    }
    Ok(json!(weights))
}

fn main() -> Result<()> {
    let mut lines = io::stdin().lock().lines();
    let mut plan: Plan = serde_json::from_str(&lines.next().ok_or("missing plan")??)?;
    if plan.windows == 0 || !plan.windows.is_multiple_of(1000) || plan.destination.exists() {
        return Err("need new destination and complete 1000-window blocks".into());
    }
    let mut m = match plan.seed {
        Some(seed) if !plan.resume => {
            plan.settings.seed = seed;
            plan.settings.build()?
        }
        _ => Model::load_checkpoint(&plan.source)?,
    };
    if m.config().seed != plan.seed.unwrap_or(plan.settings.seed)
        || m.processing_ids().len() != 256
        || m.sensor_config().channels() != 256
        || !plan.settings.split_desktop_motor
        || !m.visual_exposure_enabled()
    {
        return Err("unexpected model configuration".into());
    }
    let mut branch = if plan.resume {
        Branch::load(&m, &plan.source.with_file_name("branch.bin"), plan.arm)?
    } else {
        Branch::start(&mut m, plan.arm)?
    };
    let keys = m.config().keyboard.keys();
    let mut cohort = BTreeMap::new();
    if plan.audit_zero {
        for s in m.network().synapses().filter(|s| {
            s.pre().0 < 256
                && s.is_enabled()
                && (256..512).contains(&s.post().0)
                && s.weight().get() == 0.
        }) {
            if !s.is_plastic() {
                return Err("nonplastic zero contact".into());
            }
            cohort.insert(
                s.id(),
                SilentInput {
                    delay_us: s.delay_us(),
                    ..Default::default()
                },
            );
        }
    }
    let boundary = m.next_observation_us();
    let mut previous = None;
    let mut frame = None;
    output(
        json!({"next":m.next_observation_us(),"structure":snapshot(&m)?,
        "framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),"development":m.config().development,
        "pair":m.diagnostic_learning_rule().is_enabled(),
        "rate":m.diagnostic_learning_rule().rate_correction_tau_us()}),
    )?;
    for j in 0..plan.windows {
        let input: protocol::Input = serde_json::from_str(&lines.next().ok_or("missing frame")??)?;
        if previous.as_ref() != Some(&input.frame) {
            frame = Some(Frame::read_ppm(&input.frame)?);
            previous = Some(input.frame.clone());
        }
        input.apply_feedback(&mut m, plan.settings.blocked_motion_inhibition)?;
        let mut visual = DefaultHasher::new();
        let mut events = 0;
        let (step, d) = branch.step(&mut m, frame.as_ref().ok_or("missing input")?, |e| {
            if plan.audit_zero
                && let ObservationEvent::SynapticArrival {
                    synapse_id,
                    amplitude,
                    time,
                    ..
                } = e
                && let Some(s) = cohort.get_mut(synapse_id)
            {
                s.arrivals += 1;
                if *amplitude != 0. {
                    s.nonzero += 1;
                    if time.0 - s.delay_us < boundary {
                        s.inherited += 1;
                    }
                }
            }
            if let ObservationEvent::ExternalInput {
                time,
                target,
                amplitude,
            } = e
                && target.0 < 256
            {
                (time.0, target.0, amplitude.to_bits()).hash(&mut visual);
                events += 1;
            }
        })?;
        for (&id, s) in &mut cohort {
            s.peak = s.peak.max(
                m.network()
                    .synapse(id)
                    .ok_or("lost visual contact")?
                    .weight()
                    .get(),
            );
        }
        let mut inhibitory_births = 0;
        for &(_, src, _) in &step.formed {
            inhibitory_births += usize::from(
                m.network()
                    .neuron(nerva::core::NeuronId(src))
                    .ok_or("missing source")?
                    .polarity()
                    == Polarity::Inhibitory,
            );
        }
        let motor: Vec<_> = keys
            .iter()
            .map(|k| step.motor_counts[k.channel() as usize])
            .collect();
        let codes: Vec<_> = m.desktop_keys().iter().map(|k| k.qcode()).collect();
        let mut row = json!({"start":step.start_us,"end":step.end_us,"events":[events,visual.finish()],
            "pulses":step.sensory_spikes,"core":step.core_counts.iter().sum::<usize>(),
            "motor":motor,"keys":codes,"formed":step.formed.len(),"inhibitory_births":inhibitory_births,
            "removed":step.pruned.len(),"changes":step.weight_changes,"homeostasis":step.homeostasis_changes,
            "copies":step.action_copy_arrivals,"feedback":step.feedback_arrivals,
            "updates_e":d.changed[0],"updates_i":d.changed[1],"movement":d.movement,
            "gate":d.gate_mean,"concentration":d.concentration_mean,"abs_e":d.evidence_abs_mean,
            "visual_signed":d.visual_signed,"visual_bounds":d.visual_bounds});
        if (j + 1).is_multiple_of(1000) {
            row["structure"] = snapshot(&m)?;
            if plan.audit_zero {
                row["structure"]["zero_cohort"] = recovery(&m, &cohort)?;
            }
        }
        output(row)?;
    }
    if lines.next().is_some() {
        return Err("unexpected trailing data".into());
    }
    if let Some(expected) = &plan.expected
        && !m.same_replay_state(&Model::load_checkpoint(expected)?)
    {
        return Err("original replay state differs".into());
    }
    std::fs::create_dir(&plan.destination)?;
    let model = plan.destination.join("model.nvm");
    let companion = plan.destination.join("branch.bin");
    m.save_checkpoint(&model)?;
    branch.save(&m, &companion)?;
    let restored = Model::load_checkpoint(&model)?;
    if !m.same_replay_state(&restored) || branch != Branch::load(&restored, &companion, plan.arm)? {
        return Err("checkpoint roundtrip mismatch".into());
    }
    output(json!({"end":m.next_observation_us()-1,"identical":plan.expected.is_some()}))
}
