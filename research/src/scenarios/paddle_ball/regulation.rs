//! Test existing homeostasis populations in the closed-loop task.
use super::{
    Config, PaddleBall,
    plasticity::{
        EFFECT_METRICS, effects, joined, metric, paired_groups, rules, same_network, same_starts,
        settings, totals,
    },
    run_trial,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva_vm::model::{HomeostasisScope, PlasticitySettings};
use serde_json::{Value, json};
use std::collections::BTreeMap;

pub struct PaddleBallRegulation;

const ARMS: [&str; 7] = [
    "all",
    "core",
    "sensor",
    "core_sensor",
    "unregulated",
    "still",
    "random",
];

fn regulation(arm: &str) -> Option<(Option<PlasticitySettings>, HomeostasisScope)> {
    let scope = match arm {
        "all" | "unregulated" | "still" | "random" => HomeostasisScope::All,
        "core" => HomeostasisScope::Core,
        "sensor" => HomeostasisScope::Sensor,
        "core_sensor" => HomeostasisScope::CoreSensor,
        _ => return None,
    };
    let active = match arm {
        "still" | "random" => None,
        "unregulated" => Some(settings(5)),
        _ => Some(settings(7)),
    };
    Some((active, scope))
}

impl Scenario for PaddleBallRegulation {
    type Config = Config;

    fn name(&self) -> &'static str {
        "paddle_ball_regulation"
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
        snapshot["protocol"] = json!("NERVA-Paddle-Ball-Regulation/1");
        if let Some((active, scope)) = regulation(&arm.name) {
            snapshot["rules"] = json!(active.map(rules));
            snapshot["homeostasis_scope"] = json!(match scope {
                HomeostasisScope::All => "all",
                HomeostasisScope::Core => "core",
                HomeostasisScope::Sensor => "sensor",
                HomeostasisScope::CoreSensor => "core_sensor",
            });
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
        let (active, scope) =
            regulation(&arm.name).ok_or_else(|| error("unknown paddle-ball regulation arm"))?;
        run_trial(c, seed, &arm.name, active, scope)
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let groups = paired_groups(records, &ARMS)?;
        let mut paired = !groups.is_empty();
        let mut sums = [[0_i64; EFFECT_METRICS.len()]; ARMS.len()];
        let mut contrasts = Vec::new();
        for ((variant, seed), optional_rows) in &groups {
            let Some(rows) = joined(optional_rows) else {
                paired = false;
                continue;
            };
            let base = rows[0];
            let base_effect = effects(base)?;
            let still_catches = metric(rows[5], "test_first_catches")?;
            for (index, row) in rows.into_iter().enumerate() {
                let name = ARMS[index];
                let (active, _) = regulation(name).expect("known regulation arm");
                paired &= same_starts(base, row);
                if let Some(active) = active {
                    paired &= same_network(base, row)
                        && row["details"]["plasticity"]["rules"] == rules(active);
                }
                paired &= metric(row, "test_first_catches")?
                    + metric(row, "test_first_losses_vs_fixed")?
                    == still_catches + metric(row, "test_first_gains_vs_fixed")?;
                let measured = effects(row)?;
                for (sum, value) in sums[index].iter_mut().zip(measured) {
                    *sum += value;
                }
                let differences = EFFECT_METRICS
                    .into_iter()
                    .enumerate()
                    .map(|(i, key)| (key, measured[i] - base_effect[i]))
                    .collect::<BTreeMap<_, _>>();
                contrasts.push(json!({"variant": variant, "seed": seed, "scope": name,
                    "relative_to_all": differences, "first_catches_relative_to_still": measured[2] - still_catches}));
            }
        }
        Ok(
            json!({"status": self.name(), "passed": paired && replay, "paired": paired,
            "replay_checked": replay, "matched_seed_groups": groups.len(),
            "totals": totals(&ARMS, sums), "contrasts": contrasts}),
        )
    }
}
