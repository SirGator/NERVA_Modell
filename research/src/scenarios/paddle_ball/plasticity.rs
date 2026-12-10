//! Matched closed-loop interventions on synaptic learning, homeostasis and development.
use super::{Config, Controller, PaddleBall, Totals, run_trial};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::core::NeuronRole;
use nerva_vm::model::{HomeostasisScope, PlasticitySettings};
use serde_json::{Value, json};
use std::collections::BTreeMap;

pub struct PaddleBallPlasticity;

// The bit positions follow the independent runtime switches.
const ARMS: [&str; 8] = [
    "frozen",
    "stdp",
    "homeostasis",
    "stdp_homeostasis",
    "development",
    "stdp_development",
    "homeostasis_development",
    "active",
];
const FACTORS: [&str; 3] = ["stdp_and_utility", "homeostasis", "development"];
pub(super) const EFFECT_METRICS: [&str; 3] = [
    "test_paddle_changes",
    "test_motor_spikes",
    "test_first_catches",
];

pub(super) fn settings(mask: usize) -> PlasticitySettings {
    PlasticitySettings {
        learning: mask & 1 != 0,
        homeostasis: mask & 2 != 0,
        development: mask & 4 != 0,
    }
}

fn arm_index(arm: &str) -> Option<usize> {
    ARMS.iter().position(|&name| name == arm)
}

pub(super) fn rules(settings: PlasticitySettings) -> Value {
    json!({
        "stdp_and_utility": settings.learning,
        "homeostasis": settings.homeostasis,
        "development": settings.development,
    })
}

pub(super) fn counters(totals: &Totals) -> Value {
    json!({
        "weight_changes": totals.weight_changes,
        "homeostasis_changes": totals.homeostasis_changes,
        "topology_changes": totals.topology_changes,
        "motor_spikes": totals.motor_spikes,
        "paddle_changes": totals.paddle_changes,
    })
}

pub(super) fn verify_switches(
    settings: PlasticitySettings,
    train: &Totals,
    test: &Totals,
) -> Result<()> {
    for phase in [train, test] {
        if (!settings.learning && phase.weight_changes != 0)
            || (!settings.homeostasis && phase.homeostasis_changes != 0)
            || (!settings.development && phase.topology_changes != 0)
        {
            return Err(error("disabled paddle-ball rules changed model state"));
        }
    }
    Ok(())
}

pub(super) fn motor_checkpoint(controller: &Controller) -> Result<Value> {
    let Controller::Native(model) = controller else {
        return Err(error("plasticity study requires a native controller"));
    };
    let network = model.network();
    let mut motors = Vec::new();
    for neuron in network
        .neurons()
        .filter(|cell| cell.role() == Some(NeuronRole::Motor))
    {
        let edges = network
            .incoming_synapses(neuron.id())
            .map_err(super::fail)?;
        motors.push(json!({
            "id": neuron.id().0,
            "threshold": neuron.params().threshold,
            "intrinsic_current": neuron.intrinsic_current(),
            "afferents": edges.map(|edge| json!({"id": edge.id().0, "source": edge.pre().0,
                "weight": edge.weight().get(), "enabled": edge.is_enabled()})).collect::<Vec<_>>(),
        }));
    }
    let mean_current = model
        .processing_ids()
        .iter()
        .map(|&id| {
            f64::from(
                network
                    .neuron(id)
                    .expect("model processing cell")
                    .intrinsic_current(),
            )
        })
        .sum::<f64>()
        / model.processing_ids().len() as f64;
    let sensor_count = model.sensor_config().channels();
    let mean_sensor_current = (0..sensor_count)
        .map(|id| {
            f64::from(
                network
                    .neuron(nerva::core::NeuronId(id as u64))
                    .expect("model sensor cell")
                    .intrinsic_current(),
            )
        })
        .sum::<f64>()
        / sensor_count as f64;
    Ok(json!({
        "time_us": model.next_observation_us(), "motors": motors,
        "processing_mean_intrinsic": mean_current, "sensor_mean_intrinsic": mean_sensor_current,
    }))
}

pub(super) fn metric(row: &Value, key: &str) -> Result<i64> {
    row["metrics"][key]
        .as_f64()
        .filter(|value| {
            value.is_finite() && *value >= 0.0 && value.fract() == 0.0 && *value <= i64::MAX as f64
        })
        .map(|value| value as i64)
        .ok_or_else(|| error(format!("missing or invalid {key}")))
}

impl Scenario for PaddleBallPlasticity {
    type Config = Config;

    fn name(&self) -> &'static str {
        "paddle_ball_plasticity"
    }
    fn default_config(&self) -> Config {
        PaddleBall.default_config()
    }

    fn set_parameter(&self, c: &mut Config, name: &str, value: &Value) -> Result<()> {
        PaddleBall.set_parameter(c, name, value)
    }

    fn validate(&self, c: &Config) -> Result<()> {
        PaddleBall.validate(c)
    }

    fn snapshot(&self, c: &Config, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = PaddleBall.snapshot(c, seed, arm);
        snapshot["protocol"] = json!("NERVA-Paddle-Ball-Plasticity/1");
        if let Some(mask) = arm_index(&arm.name) {
            snapshot["rules"] = rules(settings(mask));
        }
        snapshot
    }

    fn interventions(&self) -> Vec<Intervention> {
        ARMS.into_iter()
            .map(|name| Intervention { name: name.into() })
            .collect()
    }

    fn metric_names(&self) -> Vec<&'static str> {
        PaddleBall.metric_names()
    }

    fn run(&self, c: &Config, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        let mask =
            arm_index(&arm.name).ok_or_else(|| error("unknown paddle-ball plasticity arm"))?;
        run_trial(
            c,
            seed,
            &arm.name,
            Some(settings(mask)),
            HomeostasisScope::All,
        )
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let groups = paired_groups(records, &ARMS)?;
        let mut paired = !groups.is_empty();
        let mut contrasts = Vec::new();
        let mut sums = [[0_i64; EFFECT_METRICS.len()]; ARMS.len()];
        for ((variant, seed), rows) in &groups {
            let Some(rows) = joined(rows) else {
                paired = false;
                continue;
            };
            let base = rows[0];
            let mut measures = [[0_i64; EFFECT_METRICS.len()]; ARMS.len()];
            for (mask, (row, measure)) in rows.into_iter().zip(&mut measures).enumerate() {
                paired &= same_starts(base, row)
                    && same_network(base, row)
                    && row["details"]["plasticity"]["rules"] == rules(settings(mask))
                    && row["job"]["effective_config"]["rules"] == rules(settings(mask));
                *measure = effects(row)?;
                for (sum, value) in sums[mask].iter_mut().zip(*measure) {
                    *sum += value;
                }
            }
            for (index, factor) in FACTORS.into_iter().enumerate() {
                let bit = 1 << index;
                for off in (0..ARMS.len()).filter(|mask| mask & bit == 0) {
                    let on = off | bit;
                    let differences = EFFECT_METRICS
                        .into_iter()
                        .enumerate()
                        .map(|(i, key)| (key, measures[on][i] - measures[off][i]))
                        .collect::<BTreeMap<_, _>>();
                    contrasts.push(json!({"variant": variant, "seed": seed, "factor": factor,
                        "off": ARMS[off], "on": ARMS[on], "difference": differences}));
                }
            }
        }

        Ok(
            json!({"status": self.name(), "passed": paired && replay, "paired": paired,
            "replay_checked": replay, "matched_seed_groups": groups.len(),
            "totals": totals(&ARMS, sums), "contrasts": contrasts}),
        )
    }
}

pub(super) type PairedGroups<'a, const N: usize> = BTreeMap<(String, u64), [Option<&'a Value>; N]>;

pub(super) fn paired_groups<'a, const N: usize>(
    records: &'a [Value],
    arms: &[&str; N],
) -> Result<PairedGroups<'a, N>> {
    let mut groups = PairedGroups::new();
    for row in records {
        let job = &row["job"];
        let variant = job["variant"]
            .as_str()
            .ok_or_else(|| error("missing paddle-ball variant"))?;
        let seed = job["seed"]
            .as_u64()
            .ok_or_else(|| error("missing paddle-ball seed"))?;
        let name = job["intervention"]
            .as_str()
            .ok_or_else(|| error("missing paddle-ball arm"))?;
        let index = arms
            .iter()
            .position(|&arm| arm == name)
            .ok_or_else(|| error(format!("unexpected paddle-ball arm {name}")))?;
        if groups.entry((variant.into(), seed)).or_insert([None; N])[index]
            .replace(row)
            .is_some()
        {
            return Err(error("duplicate paddle-ball arm"));
        }
    }
    Ok(groups)
}

pub(super) fn joined<'a, const N: usize>(rows: &[Option<&'a Value>; N]) -> Option<[&'a Value; N]> {
    let mut joined = [rows[0]?; N];
    for (&row, slot) in rows.iter().zip(&mut joined) {
        *slot = row?;
    }
    Some(joined)
}

pub(super) fn same_starts(reference: &Value, row: &Value) -> bool {
    ["train_starts", "test_starts"].into_iter().all(|key| {
        row["details"][key].as_array().is_some() && reference["details"][key] == row["details"][key]
    })
}

pub(super) fn same_network(reference: &Value, row: &Value) -> bool {
    let detail = &row["details"];
    let reference = &reference["details"];
    detail["initial_network"].as_str().is_some()
        && detail["initial_network"] == reference["initial_network"]
        && detail["plasticity"]["initial_motor"].as_object().is_some()
        && detail["plasticity"]["initial_motor"] == reference["plasticity"]["initial_motor"]
}

pub(super) fn effects(row: &Value) -> Result<[i64; EFFECT_METRICS.len()]> {
    let mut values = [0; EFFECT_METRICS.len()];
    for (value, key) in values.iter_mut().zip(EFFECT_METRICS) {
        *value = metric(row, key)?;
    }
    Ok(values)
}

pub(super) fn totals<'a, const N: usize>(
    arms: &[&'a str; N],
    sums: [[i64; EFFECT_METRICS.len()]; N],
) -> BTreeMap<&'a str, BTreeMap<&'static str, i64>> {
    arms.iter()
        .copied()
        .zip(sums)
        .map(|(arm, row)| (arm, EFFECT_METRICS.into_iter().zip(row).collect()))
        .collect()
}
