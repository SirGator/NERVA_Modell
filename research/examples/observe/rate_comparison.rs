//! Paired long continuations of a recorded CPU checkpoint. No guest connection.
use super::{
    Input, Model, ObservationEvent, Result, Settings, WINDOW_US, check_settings, output, protocol,
};
use nerva::core::Polarity;
use nerva_qemu::capture::Frame;
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::io::{self, BufRead};
use std::path::PathBuf;

#[derive(Clone, Copy, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum Arm {
    Intact,
    Sham,
    Corrected,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    source: PathBuf,
    expected: PathBuf,
    save: PathBuf,
    settings: Settings,
    arm: Arm,
    windows: usize,
    initialize: bool,
}

fn statistics(m: &Model) -> Result<Value> {
    let net = m.network();
    let mut contacts = [0usize; 4];
    let mut weights = [0.0f64; 4];
    let mut below = 0;
    for e in net.synapses().filter(|e| e.is_enabled()) {
        let a = e.pre().0;
        let b = e.post().0;
        let w = f64::from(e.weight().get());
        let index = match (a, b) {
            (0..256, 256..512) => {
                below += usize::from(w < 0.01);
                0
            }
            (256..512, 256..512) => {
                let sign = net.neuron(e.pre()).ok_or("missing source")?.polarity();
                if sign == Polarity::Inhibitory { 2 } else { 1 }
            }
            (256..512, 512..617) => 3,
            _ => continue,
        };
        contacts[index] += 1;
        weights[index] += w;
    }
    if contacts[0] != 1024
        || contacts[3] != 105
        || contacts[1] + contacts[2] + 1759 != net.synapse_count()
    {
        return Err("unexpected projection inventory".into());
    }
    Ok(json!({"contacts":contacts,"weights":weights,"visual_below_0_01":below}))
}

pub(super) fn run() -> Result<()> {
    if std::env::args_os().len() != 2 {
        return Err("offline comparison takes no other arguments".into());
    }
    let mut lines = io::stdin().lock().lines();
    let plan: Plan = serde_json::from_str(&lines.next().ok_or("missing comparison plan")??)?;
    if plan.windows == 0 || !plan.windows.is_multiple_of(1000) || plan.save.exists() {
        return Err("expected 1000-window blocks and a new checkpoint path".into());
    }
    let mut m = Model::load_checkpoint(&plan.source)?;
    check_settings(&m, &plan.settings)?;
    let policy = m.plasticity();
    if !policy.learning
        || !policy.development
        || !policy.homeostasis
        || m.processing_ids().len() != 256
        || m.sensor_config().channels() != 256
        || !plan.settings.split_desktop_motor
        || m.diagnostic_learning_rule().three_factor_config().is_some()
        || plan.settings.rate_correction != (plan.arm == Arm::Corrected && !plan.initialize)
    {
        return Err("expected the free01 setup and matching learning mode".into());
    }
    if plan.initialize && plan.arm != Arm::Intact {
        m.freeze()?;
        if plan.arm == Arm::Corrected {
            m.diagnostic_pair_rate_correction(Some(protocol::RATE_TAU_US))?;
        }
        m.set_plasticity(policy)?;
    }
    let mut inhibitory = BTreeSet::new();
    for e in m.network().synapses() {
        if (256..512).contains(&e.pre().0)
            && (256..512).contains(&e.post().0)
            && m.network()
                .neuron(e.pre())
                .ok_or("missing source")?
                .polarity()
                == Polarity::Inhibitory
        {
            inhibitory.insert(e.id().0);
        }
    }
    let keys = m.config().keyboard.keys();
    let mut previous = None;
    let mut frame = None;
    output(
        &json!({"next":m.next_observation_us(),"framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),
        "correction_us":m.diagnostic_learning_rule().rate_correction_tau_us(),"structure":statistics(&m)?}),
    )?;
    for j in 0..plan.windows {
        let input: Input = serde_json::from_str(&lines.next().ok_or("incomplete observations")??)?;
        if previous.as_ref() != Some(&input.frame) {
            frame = Some(Frame::read_ppm(&input.frame)?);
            previous = Some(input.frame.clone());
        }
        input.apply_feedback(&mut m, plan.settings.blocked_motion_inhibition)?;
        let mut visual = DefaultHasher::new();
        let mut events = 0;
        let step = m.step_observed(frame.as_ref().ok_or("missing frame")?, WINDOW_US, |e| {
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
        let mut inhibitory_births = 0;
        for &(id, src, _) in &step.formed {
            if m.network()
                .neuron(nerva::core::NeuronId(src))
                .ok_or("missing source")?
                .polarity()
                == Polarity::Inhibitory
            {
                inhibitory.insert(id);
                inhibitory_births += 1;
            }
        }
        if step.pruned.iter().any(|id| inhibitory.contains(id)) {
            return Err("an inhibitory contact was pruned".into());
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
            "copies":step.action_copy_arrivals,"feedback":step.feedback_arrivals});
        if (j + 1).is_multiple_of(1000) {
            row["structure"] = statistics(&m)?;
        }
        output(&row)?;
    }
    if lines.next().is_some() {
        return Err("unexpected trailing observations".into());
    }
    if plan.arm == Arm::Intact && !m.same_replay_state(&Model::load_checkpoint(plan.expected)?) {
        return Err("unaltered replay differs from saved checkpoint".into());
    }
    m.save_checkpoint(plan.save)?;
    output(&json!({"end":m.next_observation_us()-1,"identical":plan.arm==Arm::Intact}))?;
    Ok(())
}
