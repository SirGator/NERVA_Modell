//! Offline readout intervention on copies of a trusted CPU checkpoint.
//! The fresh model supplies only the original core-to-motor edge weights.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::core::{NeuronId, SimTime, Synapse, SynapseId};
use nerva_qemu::{Result, capture::Frame, keyboard::Key};
use nerva_vm::model::{KeyboardLayout, Model, weight_upper_bound};
use protocol::{Settings, feedback};
use serde::Deserialize;
use serde_json::{Value, json};
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Experiment {
    settings: Settings,
    checkpoint: PathBuf,
    stimuli: Vec<PathBuf>,
    pending: Vec<String>,
    horizon: usize,
    /// Optional interpolation toward each connection's initial weight.
    #[serde(default)]
    recovery: Vec<f32>,
    /// Optional interpolation of negative motor-cell current toward zero.
    #[serde(default)]
    current_recovery: Vec<f32>,
    /// Activate native motor-only maintenance with each tested adequate-input rate.
    #[serde(default)]
    motor_homeostasis_input_rates: Vec<f32>,
}

#[derive(Default)]
struct Recovery<'a> {
    weights: &'a [f32],
    current: &'a [f32],
    homeostasis_input_rates: &'a [f32],
}

#[derive(Clone, Copy)]
enum Intervention {
    Weight(f32),
    Current(f32),
    MotorHomeostasis(f32),
}

struct Contact {
    id: SynapseId,
    prior: f32,
    initial: f32,
}

fn pools(state: &Model, fresh: &Model) -> Result<Vec<Vec<Contact>>> {
    if state.config() != fresh.config()
        || state.sensor_config() != fresh.sensor_config()
        || state.visual_exposure_enabled() != fresh.visual_exposure_enabled()
        || state.desktop_direction_regulation_enabled()
            != fresh.desktop_direction_regulation_enabled()
        || state.desktop_button_regulation_enabled() != fresh.desktop_button_regulation_enabled()
        || state.diagnostic_learning_rule().rate_correction_tau_us()
            != fresh.diagnostic_learning_rule().rate_correction_tau_us()
        || state.diagnostic_learning_rule().three_factor_config()
            != fresh.diagnostic_learning_rule().three_factor_config()
        || state.diagnostic_learning_rule().contribution_filter()
            != fresh.diagnostic_learning_rule().contribution_filter()
        || state.diagnostic_learning_rule().metaplasticity_config()
            != fresh.diagnostic_learning_rule().metaplasticity_config()
    {
        return Err("settings differ from checkpoint".into());
    }
    // Recurrent topology assigns consecutive IDs to sensors, core, motors and copies.
    let start = state.sensor_config().channels() as u64;
    let end = start + state.processing_ids().len() as u64;
    let k = state.config().keyboard.keys().len();
    let mut groups: Vec<Vec<Contact>> = (0..k).map(|_| vec![]).collect();
    let projected = |s: &&Synapse| {
        s.is_enabled()
            && (start..end).contains(&s.pre().0)
            && (end..end + k as u64).contains(&s.post().0)
    };
    for s in state.network().synapses().filter(projected) {
        let old = fresh
            .network()
            .synapse(s.id())
            .ok_or("missing original edge")?;
        if !old.is_enabled() || old.pre() != s.pre() || old.post() != s.post() {
            return Err("motor projection endpoints changed".into());
        }
        groups[(s.post().0 - end) as usize].push(Contact {
            id: s.id(),
            prior: s.weight().get(),
            initial: old.weight().get(),
        });
    }
    if groups.iter().map(Vec::len).sum::<usize>()
        != fresh.network().synapses().filter(projected).count()
    {
        return Err("motor projection size changed".into());
    }
    if groups.iter().any(Vec::is_empty) {
        return Err("motor without incoming core contacts".into());
    }
    Ok(groups)
}

fn plan(
    arm: &str,
    group: &[Contact],
    upper: f32,
    fraction: Option<f32>,
) -> std::result::Result<(Vec<f32>, Value), &'static str> {
    let mass: f64 = group.iter().map(|e| f64::from(e.prior)).sum();
    let initial: f64 = group.iter().map(|e| f64::from(e.initial)).sum();
    let positives = group.iter().filter(|e| e.prior > 0.).count();
    if matches!(arm, "rescaled" | "uniform") && positives == 0 {
        return Err("zero remaining input mass");
    }
    let mut weights = Vec::new();
    for e in group {
        let w = match (arm, fraction) {
            (_, Some(f)) => {
                f64::from(e.prior) + f64::from(f) * (f64::from(e.initial) - f64::from(e.prior))
            }
            ("initial", None) => f64::from(e.initial),
            ("intact" | "sham", None) => f64::from(e.prior),
            ("rescaled", None) => f64::from(e.prior) * (initial / mass),
            ("uniform", None) if e.prior > 0. => initial / positives as f64,
            ("uniform", None) => 0.,
            _ => return Err("unknown intervention"),
        };
        if !(0.0..=f64::from(upper)).contains(&w) || (w > 0. && w as f32 == 0.) {
            return Err("weight outside model bounds or positive value lost to rounding");
        }
        weights.push(w as f32);
    }
    let actual: f64 = weights.iter().copied().map(f64::from).sum();
    let report = json!({
        "prior_mass": mass, "initial_mass": initial, "prior_positive": positives,
        "mass": actual, "positive": weights.iter().filter(|&&w| w>0.).count(),
        "total": weights.len(), "max": weights.iter().copied().fold(0.0_f32,f32::max)
    });
    Ok((weights, report))
}

fn panel(
    mut state: Model,
    fresh: Model,
    images: &[Frame],
    pending: &[Key],
    horizon: usize,
    split_desktop_motor: bool,
    recovery: Recovery<'_>,
) -> Result<Value> {
    if images.is_empty() || horizon == 0 {
        return Err("empty probe".into());
    }
    if split_desktop_motor && state.config().keyboard != KeyboardLayout::Full {
        return Err("split desktop motor output requires the full keyboard".into());
    }
    let groups = pools(&state, &fresh)?;
    drop(fresh);
    let first_motor = state.sensor_config().channels() + state.processing_ids().len();
    let boundary = SimTime(state.next_observation_us() - 1);
    let local_state = groups
        .iter()
        .enumerate()
        .map(|(index, contacts)| -> Result<_> {
            let id = NeuronId((first_motor + index) as u64);
            let mut cell = state
                .network()
                .neuron(id)
                .ok_or("missing motor cell")?
                .clone();
            cell.advance_to(boundary)?;
            let s = cell.homeostatic_state();
            let mut diagnostics = json!({
                "input_rate":s.input_avg,"firing_rate":s.firing_avg,
                "current":s.intrinsic_current,"structural_drive":s.structural_drive,
            });
            let rule = state.diagnostic_learning_rule();
            if rule.metaplasticity_config().is_some() {
                diagnostics["metaplasticity"] =
                    json!(contacts.iter().filter_map(|edge| {
                    rule.metaplasticity_factors(edge.id, &cell, boundary).map(|p| json!({
                        "id":edge.id.0, "synapse":<[f32;2]>::from(p.synapse),
                        "neuron":<[f32;2]>::from(p.neuron), "region":<[f32;2]>::from(p.region),
                        "effective":<[f32;2]>::from(p.effective()),
                    }))
                }).collect::<Vec<_>>());
            }
            Ok(diagnostics)
        })
        .collect::<Result<Vec<_>>>()?;
    state.freeze()?;
    let keys = state.config().keyboard.keys();
    let upper = weight_upper_bound(state.config());
    let mut results = json!({});
    let mut arms = ["intact", "sham", "rescaled", "uniform", "initial"]
        .map(|name| (name.to_owned(), None))
        .to_vec();
    let doses = recovery
        .weights
        .iter()
        .copied()
        .map(Intervention::Weight)
        .chain(recovery.current.iter().copied().map(Intervention::Current))
        .chain(
            recovery
                .homeostasis_input_rates
                .iter()
                .copied()
                .map(Intervention::MotorHomeostasis),
        );
    for intervention in doses {
        let (prefix, value, valid) = match intervention {
            Intervention::Weight(fraction) => {
                ("recovery", fraction, 0. < fraction && fraction < 1.)
            }
            Intervention::Current(fraction) => {
                ("current", fraction, 0. < fraction && fraction <= 1.)
            }
            Intervention::MotorHomeostasis(rate) => {
                ("motor_homeostasis", rate, rate.is_finite() && rate >= 0.)
            }
        };
        if !valid {
            return Err(format!("invalid {prefix} value {value}").into());
        }
        let name = format!("{prefix}_{value}");
        if arms.iter().any(|(label, _)| label == &name) {
            return Err("duplicate recovery fraction".into());
        }
        arms.push((name, Some(intervention)));
    }
    'arms: for (arm, intervention) in arms {
        let (weight_arm, fraction) = match intervention {
            Some(Intervention::Weight(fraction)) => (arm.as_str(), Some(fraction)),
            Some(Intervention::Current(_) | Intervention::MotorHomeostasis(_)) => ("intact", None),
            None => (arm.as_str(), None),
        };
        let mut targets = json!({});
        let mut edits = Vec::new();
        for ((key, group), state) in keys.iter().zip(&groups).zip(&local_state) {
            match plan(weight_arm, group, upper, fraction) {
                Ok((weights, mut summary)) => {
                    summary["local_state"] = state.clone();
                    targets[key.qcode()] = summary;
                    edits.extend(group.iter().zip(weights).map(|(e, w)| (e.id, w)));
                }
                Err(reason) => {
                    results[arm] = json!({"valid":false,"target":key.qcode(),"reason":reason,
                                          "targets":{},"responses":[]});
                    continue 'arms;
                }
            }
        }
        let mut branch = state.diagnostic_fork()?;
        let changed_currents = match intervention {
            Some(Intervention::Current(fraction)) => {
                Some(branch.diagnostic_recover_motor_current(fraction)?)
            }
            Some(Intervention::MotorHomeostasis(rate)) => {
                branch.diagnostic_motor_homeostasis(rate)?;
                None
            }
            _ => {
                if arm != "intact" {
                    for (id, w) in edits {
                        branch.diagnostic_synapse_weight(id, w)?;
                    }
                }
                None
            }
        };
        if arm == "sham" && !branch.same_replay_state(&state) {
            return Err("rewriting unchanged weights changed the state".into());
        }
        let mut responses = vec![];
        for frame in images {
            let mut probe = branch.diagnostic_fork()?;
            let mut sequence = vec![];
            for i in 0..horizon {
                probe.record_executed_keys(if i == 0 { pending } else { &[] })?;
                let step = probe.step(frame)?;
                let motor: Vec<_> = keys
                    .iter()
                    .map(|k| step.motor_counts[k.channel() as usize])
                    .collect();
                let selected = if split_desktop_motor {
                    probe.desktop_keys()
                } else {
                    step.keys
                };
                let codes: Vec<_> = selected.iter().map(|k| k.qcode()).collect();
                let mut row = json!({"keys":codes,"motor":motor});
                if matches!(intervention, Some(Intervention::MotorHomeostasis(_))) {
                    let current_sum: f64 = (first_motor..first_motor + keys.len())
                        .map(|index| {
                            probe
                                .network()
                                .neuron(NeuronId(index as u64))
                                .expect("motor cell")
                        })
                        .map(|cell| f64::from(cell.intrinsic_current()))
                        .sum();
                    row["mean_motor_current"] = json!(current_sum / keys.len() as f64);
                }
                sequence.push(row);
            }
            responses.push(sequence);
        }
        let mut result = json!({"valid":true,"targets":targets,"responses":responses});
        if let Some(changed) = changed_currents {
            result["changed_motor_currents"] = json!(changed);
        }
        results[arm] = result;
    }
    if results["intact"] != results["sham"] {
        return Err("sham responses diverged".into());
    }
    Ok(results)
}

fn main() -> Result<()> {
    let req: Experiment = serde_json::from_reader(std::io::stdin().lock())?;
    let images = req
        .stimuli
        .iter()
        .map(|p| Frame::read_ppm(p))
        .collect::<Result<Vec<_>>>()?;
    let report = panel(
        Model::load_checkpoint(req.checkpoint)?,
        req.settings.build()?,
        &images,
        &feedback(&req.pending)?,
        req.horizon,
        req.settings.split_desktop_motor,
        Recovery {
            weights: &req.recovery,
            current: &req.current_recovery,
            homeostasis_input_rates: &req.motor_homeostasis_input_rates,
        },
    )?;
    println!("{report}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mass_controls_preserve_zeros_and_reject_invalid_arms() {
        let edges = [(0., 0.25), (0.125, 0.25), (0.375, 0.5)]
            .into_iter()
            .enumerate()
            .map(|(i, (prior, initial))| Contact {
                id: SynapseId(i as u64),
                prior,
                initial,
            })
            .collect::<Vec<_>>();
        for (arm, expected) in [
            ("rescaled", [0., 0.25, 0.75]),
            ("uniform", [0., 0.5, 0.5]),
            ("initial", [0.25, 0.25, 0.5]),
        ] {
            let (weights, summary) = plan(arm, &edges, 1., None).unwrap();
            assert_eq!(weights, expected);
            assert_eq!(summary["mass"], 1.);
        }
        for arm in ["rescaled", "uniform"] {
            assert!(plan(arm, &edges[..1], 1., None).is_err());
            assert!(plan(arm, &edges, 0.4, None).is_err());
        }
        assert!(plan("uniform", &edges, 0.6, None).is_ok());
        assert!(plan("rescaled", &edges, 0.6, None).is_err());
        let (weights, _) = plan("recovery_0.25", &edges, 1., Some(0.25)).unwrap();
        assert_eq!(weights, [0.0625, 0.15625, 0.40625]);
    }

    #[test]
    fn probes_restart_at_the_same_frozen_state() -> Result<()> {
        let mut settings: Settings = serde_json::from_value(json!({
            "seed":61,"cells":32,"resolution":8,"rgb":false,"coding":"poisson",
            "keyboard":"ad","plastic":true,"feedback":true,"fanout":4,
            "architecture":"cortical","distributed":true,"motor_scale":0.1
        }))?;
        let mut model = settings.build()?;
        let frame = Frame::new(8, 8, [16, 8, 120].repeat(64))?;
        model.step(&frame)?;
        settings.seed += 1;
        assert!(pools(&model, &settings.build()?).is_err());
        settings.seed -= 1;
        let result = panel(
            model,
            settings.build()?,
            &[frame.clone(), frame],
            &[Key::A],
            2,
            false,
            Recovery {
                weights: &[0.25],
                current: &[1.0],
                homeostasis_input_rates: &[35.0],
            },
        )?;
        assert_eq!(result["intact"], result["sham"]);
        for name in [
            "intact",
            "sham",
            "rescaled",
            "uniform",
            "initial",
            "recovery_0.25",
            "current_1",
            "motor_homeostasis_35",
        ] {
            let arm = &result[name];
            assert_eq!(arm["valid"], true);
            assert_eq!(arm["responses"][0], arm["responses"][1]);
            assert_eq!(arm["responses"][0].as_array().unwrap().len(), 2);
            assert_eq!(arm["responses"][0][0]["motor"].as_array().unwrap().len(), 2);
            assert!(arm["targets"]["a"]["local_state"]["input_rate"].is_number());
        }
        Ok(())
    }

    #[test]
    fn desktop_probe_keeps_direction_and_click_in_the_same_window() -> Result<()> {
        let settings: Settings = serde_json::from_value(json!({
            "seed":54,"cells":8,"resolution":8,"rgb":false,"coding":"poisson",
            "keyboard":"full","plastic":false,"feedback":false,"fanout":4,
            "architecture":"cortical","split_desktop_motor":true,"desktop_direction_regulation":true
        }))?;
        let mut model = settings.build()?;
        model.diagnostic_motor_input(Key::Numpad2, 1_000, 2.)?;
        model.diagnostic_motor_input(Key::Numpad5, 2_000, 2.)?;
        let frame = Frame::new(8, 8, [0; 192].to_vec())?;
        let result = panel(
            model,
            settings.build()?,
            &[frame],
            &[],
            1,
            true,
            Recovery::default(),
        )?;
        assert_eq!(
            result["intact"]["responses"][0][0]["keys"],
            json!(["kp_2", "kp_5"])
        );
        Ok(())
    }
}
