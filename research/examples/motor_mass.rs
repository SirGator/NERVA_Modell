//! Offline readout intervention on copies of a trusted CPU checkpoint.
//! The fresh model supplies only the original core-to-motor edge weights.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::core::{Synapse, SynapseId};
use nerva_qemu::{Result, capture::Frame, keyboard::Key};
use nerva_vm::model::{Model, weight_upper_bound};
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
}

struct Contact {
    id: SynapseId,
    prior: f32,
    initial: f32,
}

fn pools(state: &Model, fresh: &Model) -> Result<Vec<Vec<Contact>>> {
    if state.config() != fresh.config()
        || state.sensor_config() != fresh.sensor_config()
        || state.diagnostic_learning_rule().rate_correction_tau_us()
            != fresh.diagnostic_learning_rule().rate_correction_tau_us()
        || state.diagnostic_learning_rule().three_factor_config()
            != fresh.diagnostic_learning_rule().three_factor_config()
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
) -> std::result::Result<(Vec<f32>, Value), &'static str> {
    let mass: f64 = group.iter().map(|e| f64::from(e.prior)).sum();
    let initial: f64 = group.iter().map(|e| f64::from(e.initial)).sum();
    let positives = group.iter().filter(|e| e.prior > 0.).count();
    if matches!(arm, "rescaled" | "uniform") && positives == 0 {
        return Err("zero remaining input mass");
    }
    let mut weights = Vec::new();
    for e in group {
        let w = match arm {
            "initial" => f64::from(e.initial),
            "intact" | "sham" => f64::from(e.prior),
            "rescaled" => f64::from(e.prior) * (initial / mass),
            "uniform" if e.prior > 0. => initial / positives as f64,
            "uniform" => 0.,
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
) -> Result<Value> {
    if images.is_empty() || horizon == 0 {
        return Err("empty probe".into());
    }
    let groups = pools(&state, &fresh)?;
    drop(fresh);
    state.freeze()?;
    let keys = state.config().keyboard.keys();
    let upper = weight_upper_bound(state.config());
    let mut results = json!({});
    'arms: for arm in ["intact", "sham", "rescaled", "uniform", "initial"] {
        let mut targets = json!({});
        let mut edits = Vec::new();
        for (key, group) in keys.iter().zip(&groups) {
            match plan(arm, group, upper) {
                Ok((weights, summary)) => {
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
        if arm != "intact" {
            for (id, w) in edits {
                branch.diagnostic_synapse_weight(id, w)?;
            }
        }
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
                let codes: Vec<_> = step.keys.iter().map(|k| k.qcode()).collect();
                sequence.push(json!({"keys":codes,"motor":motor}));
            }
            responses.push(sequence);
        }
        results[arm] = json!({"valid":true,"targets":targets,"responses":responses});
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
            let (weights, summary) = plan(arm, &edges, 1.).unwrap();
            assert_eq!(weights, expected);
            assert_eq!(summary["mass"], 1.);
        }
        for arm in ["rescaled", "uniform"] {
            assert!(plan(arm, &edges[..1], 1.).is_err());
            assert!(plan(arm, &edges, 0.4).is_err());
        }
        assert!(plan("uniform", &edges, 0.6).is_ok());
        assert!(plan("rescaled", &edges, 0.6).is_err());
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
        )?;
        assert_eq!(result["intact"], result["sham"]);
        for name in ["intact", "sham", "rescaled", "uniform", "initial"] {
            let arm = &result[name];
            assert_eq!(arm["valid"], true);
            assert_eq!(arm["responses"][0], arm["responses"][1]);
            assert_eq!(arm["responses"][0].as_array().unwrap().len(), 2);
            assert_eq!(arm["responses"][0][0]["motor"].as_array().unwrap().len(), 2);
        }
        Ok(())
    }
}
