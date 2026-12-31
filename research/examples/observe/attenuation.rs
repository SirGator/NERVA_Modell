//! Offline replay of saved sensory states. Only recorded feedback enters these forks.
use super::{
    Input, Model, Result, Settings, WINDOW_US, check_settings, open_forks, output, protocol,
};
use nerva::core::Polarity;
use nerva_qemu::capture::Frame;
use nerva_vm::model::PlasticitySettings;
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::io::{self, BufRead};
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Replay {
    source: PathBuf,
    donor: PathBuf,
    settings: Settings,
}

fn visual(src: u64, dst: u64) -> bool {
    src < 256 && (256..512).contains(&dst)
}

fn motor(src: u64, dst: u64) -> bool {
    (256..512).contains(&src) && (512..617).contains(&dst)
}

fn weights(m: &Model) -> Result<Value> {
    let mut totals = [0.0f64; 2];
    let mut counts = [0; 2];
    for e in m.network().synapses().filter(|e| e.is_enabled()) {
        let (a, b) = (e.pre().0, e.post().0);
        let index = if visual(a, b) {
            0
        } else if motor(a, b) {
            1
        } else {
            continue;
        };
        totals[index] += f64::from(e.weight().get());
        counts[index] += 1;
    }
    if counts != [1024, 105] {
        return Err("unexpected number of projection weights".into());
    }
    Ok(json!(totals))
}

fn output_weights(m: &Model) -> Vec<(u64, f32)> {
    m.network()
        .synapses()
        .filter(|e| e.is_enabled() && motor(e.pre().0, e.post().0))
        .map(|e| (e.pre().0, e.weight().get()))
        .collect()
}

fn cells(m: &Model) -> Value {
    let summarize = |lo, hi| {
        let states: Vec<_> = m
            .network()
            .neurons()
            .filter(|n| (lo..hi).contains(&n.id().0))
            .map(|n| n.homeostatic_state())
            .collect();
        json!({
            "current":states.iter().map(|s|f64::from(s.intrinsic_current)).sum::<f64>()/states.len() as f64,
            "at_min":states.iter().filter(|s|s.intrinsic_current == -10.).count(),
            "at_max":states.iter().filter(|s|s.intrinsic_current == 20.).count(),
            "low_input":states.iter().filter(|s|s.input_avg<50.).count(),
            "both_low":states.iter().filter(|s|s.input_avg<50. && s.firing_avg<8.).count(),
            "below_firing_target":states.iter().filter(|s|s.firing_avg<8.).count(),
        })
    };
    json!({"core":summarize(256,512),"motor":summarize(512,617)})
}

// Use existing contacts only. Already transmitted spikes retain their original amplitudes.
fn exchange(m: &mut Model, donor: &Model, afferent: bool, fraction: f32) -> Result<usize> {
    let mut edits = Vec::new();
    for e in m.network().synapses().filter(|e| e.is_enabled()) {
        let (a, b) = (e.pre().0, e.post().0);
        if !(if afferent { visual(a, b) } else { motor(a, b) }) {
            continue;
        }
        let d = donor
            .network()
            .synapse(e.id())
            .ok_or("missing donor projection")?;
        if !d.is_enabled() || (e.pre(), e.post(), e.delay_us()) != (d.pre(), d.post(), d.delay_us())
        {
            return Err("unmatched endpoints or delay".into());
        }
        let old = e.weight().get();
        let other = d.weight().get();
        let value = if fraction == 1. {
            other
        } else {
            old + fraction * (other - old)
        };
        if value != old {
            edits.push((e.id(), value));
        }
    }
    for &(id, value) in &edits {
        m.diagnostic_synapse_weight(id, value)?;
    }
    Ok(edits.len())
}

type Branches = BTreeMap<String, Model>;
fn branches(m: &Model, donor: &Model) -> Result<(Branches, Value)> {
    let mut arms = Branches::new();
    let mut edits = json!({});
    let mut no = m.diagnostic_fork()?;
    no.set_plasticity(PlasticitySettings {
        learning: false,
        ..m.plasticity()
    })?;
    arms.insert("no_learning".into(), no);
    arms.insert("intact".into(), m.diagnostic_fork()?);
    let mut frozen = m.diagnostic_fork()?;
    frozen.freeze()?;
    for (name, correct) in [("pair", false), ("corrected", true)] {
        let mut branch = frozen.diagnostic_fork()?;
        if correct {
            branch.diagnostic_pair_rate_correction(Some(protocol::RATE_TAU_US))?;
        }
        branch.set_plasticity(PlasticitySettings {
            learning: true,
            ..frozen.plasticity()
        })?;
        arms.insert(name.into(), branch);
    }
    let ids: Vec<_> = frozen
        .network()
        .synapses()
        .filter(|e| {
            e.is_enabled() && (256..512).contains(&e.pre().0) && (256..512).contains(&e.post().0)
        })
        .map(|e| e.id())
        .collect();
    if ids.len() + 1759 != frozen.network().synapse_count() {
        return Err("unexpected recurrent inventory".into());
    }
    let net = frozen.network();
    let (inhibitory, excitatory): (Vec<_>, Vec<_>) = ids.iter().copied().partition(|&id| {
        let src = net.synapse(id).expect("live contact").pre();
        net.neuron(src).expect("source").polarity() == Polarity::Inhibitory
    });
    // For the first age the donor is later. The entire inhibitory set
    // is then the baseline and the empty cut is a sham.
    let mut baseline = Vec::new();
    let mut added = Vec::new();
    for &id in &inhibitory {
        let edge = net.synapse(id).ok_or("lost contact")?;
        if m.next_observation_us() < donor.next_observation_us() {
            baseline.push(id);
        } else if let Some(old) = donor.network().synapse(id) {
            if !old.is_enabled()
                || (old.pre(), old.post(), old.delay_us())
                    != (edge.pre(), edge.post(), edge.delay_us())
            {
                return Err("inhibitory ID was reused".into());
            }
            baseline.push(id);
        } else {
            added.push(id);
        }
    }
    for (name, selected) in [
        ("cut_added", &added),
        ("cut_baseline", &baseline),
        ("cut", &ids),
        ("cut_inhibitory", &inhibitory),
        ("cut_excitatory", &excitatory),
    ] {
        let mut cut = frozen.diagnostic_fork()?;
        let cancelled = cut.diagnostic_block_synapses(selected)?;
        edits[name] = json!({"blocked":selected.len(),"cancelled":cancelled});
        arms.insert(name.into(), cut);
    }

    let mut uniform = frozen.diagnostic_fork()?;
    let mean = (output_weights(&frozen)
        .iter()
        .map(|(_, w)| f64::from(*w))
        .sum::<f64>()
        / 105.) as f32;
    for e in net
        .synapses()
        .filter(|e| e.is_enabled() && motor(e.pre().0, e.post().0))
    {
        uniform.diagnostic_synapse_weight(e.id(), mean)?;
    }
    arms.insert("uniform_motor".into(), uniform);
    for name in ["visual", "half", "motor", "current", "visual_current"] {
        let mut branch = frozen.diagnostic_fork()?;
        let n = match name {
            "current" => 0,
            "motor" => exchange(&mut branch, donor, false, 1.)?,
            "half" => exchange(&mut branch, donor, true, 0.5)?,
            _ => exchange(&mut branch, donor, true, 1.)?,
        };
        let currents = if matches!(name, "current" | "visual_current") {
            branch.diagnostic_recover_motor_current(1.)?
        } else {
            0
        };
        edits[name] = json!([n, currents]);
        arms.insert(name.into(), branch);
    }
    arms.insert("frozen".into(), frozen);
    Ok((arms, edits))
}

fn sums(arms: &Branches) -> Result<Value> {
    let mut result = json!({});
    for (k, m) in arms {
        result[k] = weights(m)?;
    }
    Ok(result)
}

pub(super) fn run() -> Result<()> {
    if std::env::args_os().len() != 2 {
        return Err("offline replay takes no other options".into());
    }
    let mut lines = io::stdin().lock().lines();
    let plan: Replay = serde_json::from_str(&lines.next().ok_or("missing source")??)?;
    let source = Model::load_checkpoint(plan.source)?;
    let donor = Model::load_checkpoint(plan.donor)?;
    for model in [&source, &donor] {
        check_settings(model, &plan.settings)?;
        if !model.config().learning
            || !model.config().homeostasis
            || !model.config().development
            || model.sensor_config().channels() != 256
            || model.processing_ids().len() != 256
            || model
                .diagnostic_learning_rule()
                .three_factor_config()
                .is_some()
            || model
                .diagnostic_learning_rule()
                .rate_correction_tau_us()
                .is_some()
            || !plan.settings.split_desktop_motor
            || !model.config().feedback
        {
            return Err("expected active free01 model with plain pair STDP".into());
        }
    }
    let (mut arms, edits) = branches(&source, &donor)?;
    output(&json!({"framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),
        "start":source.next_observation_us(),"donor":donor.next_observation_us(),
        "weights":sums(&arms)?,"donor_weights":weights(&donor)?,
        "cells":cells(&source),"edits":edits,
        "output_weights":output_weights(&source),"donor_output_weights":output_weights(&donor)}))?;
    for (i, line) in lines.enumerate() {
        let input: Input = serde_json::from_str(&line?)?;
        let frame = Frame::read_ppm(&input.frame)?;
        let mut values = open_forks::window(&mut arms, &plan.settings, &input, &frame)?;
        if (i + 1).is_multiple_of(50) {
            values["weights"] = sums(&arms)?;
            values["cells"] = cells(&arms["intact"]);
        }
        if values["intact"]["end"] != source.next_observation_us() - 1 + (i as u64 + 1) * WINDOW_US
        {
            return Err("unexpected replay clock".into());
        }
        output(&values)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn projection_ranges_are_disjoint() {
        assert!(visual(255, 256) && visual(0, 511) && motor(511, 512) && motor(256, 616));
        for (src, dst) in [(0, 512), (512, 256), (617, 256), (256, 257), (511, 617)] {
            assert!(!visual(src, dst) && !motor(src, dst));
        }
    }
}
