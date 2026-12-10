//! Test independently confirmed changes between two occupied equal-delay slots.

use super::super::fit_with_timing;
use super::{
    CONFIRMATIONS, Contact, FRAME_US, Family, Fitted, LiveTissue, Prototype, RecruitedLearnedRelay,
    RelayPolicy, Trace, binding, contact_snapshot, contacts, identities, joint, joint_matches,
    measure_atoms,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 3] = ["exchange", "free_target_only", "withdrawn"];
const MATURATION_ROUNDS: usize = 6;
const METRICS: [&str; 9] = [
    "grounded_atoms",
    "full_slots",
    "partial_exchanges",
    "exchanges",
    "returns",
    "zero_weight_replacements",
    "rerouted_recall",
    "original_recall",
    "retained_atoms",
];

pub struct RecruitedRelayExchange;

type Routes = [Vec<Contact>; 2];

#[derive(Serialize)]
struct RecordedWindow {
    input: Vec<(u64, u64)>,
    trace: Trace,
    routes: Routes,
}

#[derive(Serialize)]
struct Transition {
    windows: Vec<RecordedWindow>,
    recall: [Trace; 2],
}

fn snapshot(tissue: &LiveTissue, family: Family) -> Result<Routes> {
    Ok([contacts(tissue, family, 0)?, contacts(tissue, family, 1)?])
}

fn exposure(family: Family, prefix: usize, target: usize) -> [(u64, u64); 3] {
    // Both target orders use the same previously encountered payload pair.
    let mut input = family.exposure(1 + target);
    input[0].1 = family.motif.prefixes[prefix];
    input
}

fn observe(
    tissue: &mut LiveTissue,
    family: Family,
    input: &[(u64, u64)],
) -> Result<RecordedWindow> {
    let (trace, _) = tissue.present(input, FRAME_US)?;
    Ok(RecordedWindow {
        input: input.to_vec(),
        trace,
        routes: snapshot(tissue, family)?,
    })
}

fn transition(
    tissue: &mut LiveTissue,
    family: Family,
    first: usize,
    targets: [usize; 2],
    reaffirm: bool,
) -> Result<Transition> {
    let second = 1 - first;
    let mut windows = Vec::new();
    for _ in 0..CONFIRMATIONS {
        windows.push(observe(
            tissue,
            family,
            &exposure(family, first, targets[first]),
        )?);
    }
    let old = exposure(family, first, 1 - targets[first]);
    windows.push(observe(tissue, family, if reaffirm { &old } else { &[] })?);
    for _ in 0..CONFIRMATIONS {
        windows.push(observe(
            tissue,
            family,
            &exposure(family, second, targets[second]),
        )?);
    }
    // The withdrawal control rehearses its original routes after the decision
    // so the withdrawn proposal cannot qualify again during maturation.
    let rehearsal = if reaffirm { [0, 1] } else { targets };
    for _ in 0..MATURATION_ROUNDS {
        for prefix in [first, second] {
            tissue.present(&exposure(family, prefix, rehearsal[prefix]), FRAME_US)?;
        }
    }
    let (a, _) = tissue.present(&joint(family, 0), FRAME_US)?;
    let (b, _) = tissue.present(&joint(family, 1), FRAME_US)?;
    Ok(Transition {
        windows,
        recall: [a, b],
    })
}

fn routed(routes: &Routes, family: Family, assignments: [usize; 2]) -> bool {
    assignments
        .into_iter()
        .enumerate()
        .all(|(prefix, target)| binding(&routes[prefix], family, prefix, target))
}

fn same_contact_ids(before: &Routes, after: &Routes) -> bool {
    before.iter().zip(after).all(|(old, new)| {
        old.iter()
            .map(|contact| contact.id)
            .eq(new.iter().map(|contact| contact.id))
    })
}

fn exact_recall(
    transition: &Transition,
    family: Family,
    paths: &[Option<Prototype>; 4],
    targets: [usize; 2],
) -> usize {
    transition
        .recall
        .iter()
        .zip(targets)
        .filter(|(trace, target)| joint_matches(trace, family, *target, paths))
        .count()
}

impl Scenario for RecruitedRelayExchange {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_relay_exchange"
    }

    fn default_config(&self) -> u64 {
        4
    }

    fn set_parameter(&self, inputs: &mut u64, key: &str, value: &Value) -> Result<()> {
        RecruitedLearnedRelay.set_parameter(inputs, key, value)
    }

    fn validate(&self, inputs: &u64) -> Result<()> {
        RecruitedLearnedRelay.validate(inputs)
    }

    fn snapshot(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut config = RecruitedLearnedRelay.snapshot(
            inputs,
            seed,
            &Intervention {
                name: "learned".into(),
            },
        );
        config["protocol"] = json!("NERVA-Recruited-Relay-Exchange/1");
        config["intervention"] = json!(arm.name);
        config["context"]["held_out"] = json!("joint_payloads");
        config["context"]["probe_learning_enabled"] = json!(true);
        config["exchange"] = json!({
            "shared_delay": true,
            "contacts_per_destination_and_delay": 1,
            "independent_confirmation_windows": CONFIRMATIONS,
            "maturation_rounds": MATURATION_ROUNDS,
            "reaffirm_first_owner": arm.name == "withdrawn",
            "rehearsal_after_withdrawal": "original_routes",
        });
        let config_map = config["relay_learning"].as_object_mut().unwrap();
        config_map.remove("lesion");
        config_map.remove("probe_jitters_us");
        config_map.remove("live_mixture_repetitions");
        config
    }

    fn interventions(&self) -> Vec<Intervention> {
        ARMS.into_iter()
            .map(|name| Intervention { name: name.into() })
            .collect()
    }

    fn metric_names(&self) -> Vec<&'static str> {
        METRICS.to_vec()
    }

    fn run(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        self.validate(inputs)?;
        let threshold = CONFIRMATIONS.try_into().expect("positive threshold");
        let policy = match arm.name.as_str() {
            "exchange" | "withdrawn" => RelayPolicy::Exchange(threshold),
            "free_target_only" => RelayPolicy::Exclusive(threshold),
            _ => return Err(error("unknown relay exchange intervention")),
        };
        let Fitted {
            mut tissue,
            pools,
            families,
            anatomy,
            order,
            ..
        } = fit_with_timing(*inputs, seed, policy, true)?;
        let atoms = measure_atoms(&tissue, &pools, &families)?;
        let path_ids = |tissue: &LiveTissue, paths: &[[Option<Prototype>; 4]]| {
            paths
                .iter()
                .map(|group| {
                    group.map(|path| path.map(|path| identities(tissue.simulation.network(), path)))
                })
                .collect::<Vec<_>>()
        };
        let initial_path_ids = path_ids(&tissue, &atoms);
        let boot = contact_snapshot(&tissue, &families)?;
        let old_order = [0, 1];
        let new_order = [1, 0];
        let mut phases = Vec::new();
        let mut full_slots = 0;
        let mut partial = 0;
        let mut exchanges = 0;
        let mut returns = 0;
        let mut fresh = 0;
        let mut rerouted_recall = 0;
        let mut original_recall = 0;
        for (index, &family) in families.iter().enumerate() {
            let swap = transition(&mut tissue, family, 0, new_order, arm.name == "withdrawn")?;
            let back = transition(&mut tissue, family, 1, old_order, false)?;
            let baseline = &boot[index];
            let switched = &swap.windows.last().unwrap().routes;
            let returned = &back.windows.last().unwrap().routes;
            let changed = routed(switched, family, new_order);
            full_slots += usize::from(
                routed(baseline, family, old_order)
                    && [swap.windows.as_slice(), back.windows.as_slice()]
                        .into_iter()
                        .flatten()
                        .all(|window| {
                            routed(&window.routes, family, old_order)
                                || routed(&window.routes, family, new_order)
                        }),
            );
            partial += swap.windows[..swap.windows.len() - 1]
                .iter()
                .filter(|window| !same_contact_ids(baseline, &window.routes))
                .count();
            partial += back.windows[..back.windows.len() - 1]
                .iter()
                .filter(|window| !same_contact_ids(switched, &window.routes))
                .count();
            exchanges += usize::from(changed);
            returns += usize::from(changed && routed(returned, family, old_order));
            if changed {
                for (before, after) in [(baseline, switched), (switched, returned)] {
                    fresh += before.iter().zip(after).filter(|(previous, current)| {
                        matches!((&previous[..], &current[..]), ([old], [new]) if old.id != new.id && new.weight == 0.0)
                    }).count();
                }
            } else {
                partial += usize::from(
                    !same_contact_ids(baseline, switched) || !same_contact_ids(switched, returned),
                );
            }
            rerouted_recall += exact_recall(&swap, family, &atoms[index], new_order);
            original_recall += exact_recall(&swap, family, &atoms[index], old_order)
                + exact_recall(&back, family, &atoms[index], old_order);
            phases.push([swap, back]);
        }
        let final_atoms = measure_atoms(&tissue, &pools, &families)?;
        let final_path_ids = path_ids(&tissue, &final_atoms);
        let retained = initial_path_ids
            .iter()
            .flatten()
            .zip(final_path_ids.iter().flatten())
            .filter(|(initial, final_path)| initial.is_some() && initial == final_path)
            .count();
        let counts = [
            atoms.iter().flatten().flatten().count(),
            full_slots,
            partial,
            exchanges,
            returns,
            fresh,
            rerouted_recall,
            original_recall,
            retained,
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(counts)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({
                "families": families, "anatomy": anatomy, "order": order, "atoms": atoms,
                "physical_cells": 22 * families.len(), "end_time_us": tissue.frame,
                "initial_path_ids": initial_path_ids, "final_path_ids": final_path_ids,
                "boot": boot, "phases": phases,
                "final_routes": contact_snapshot(&tissue, &families)?,
            }),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let matches = |arm: &str, factors: [usize; METRICS.len()]| {
            let mut rows = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            rows.peek().is_some()
                && rows.all(|row| {
                    row["details"]["families"]
                        .as_array()
                        .is_some_and(|families| {
                            METRICS.into_iter().zip(factors).all(|(key, factor)| {
                                row["metrics"][key].as_f64()
                                    == Some((families.len() * factor) as f64)
                            })
                        })
                })
        };
        let exchange = matches("exchange", [4, 1, 0, 1, 1, 4, 2, 2, 4]);
        let free_target_only = matches("free_target_only", [4, 1, 0, 0, 0, 0, 0, 0, 4]);
        let withdrawn = matches("withdrawn", [4, 1, 0, 0, 0, 0, 0, 4, 4]);
        let paired = records
            .iter()
            .filter(|row| row["job"]["intervention"] == "exchange")
            .all(|row| {
                ARMS[1..].iter().all(|arm| {
                    records.iter().any(|control| {
                        control["job"]["intervention"] == *arm
                            && control["job"]["seed"] == row["job"]["seed"]
                            && control["job"]["variant"] == row["job"]["variant"]
                            && ["anatomy", "boot", "initial_path_ids"]
                                .iter()
                                .all(|key| control["details"][key] == row["details"][key])
                    })
                })
            });
        Ok(json!({
            "status": self.name(), "passed": exchange && free_target_only && withdrawn && paired && replay,
            "paired_boot": paired, "full_exchange": exchange,
            "blocked_without_exchange_policy": free_target_only,
            "blocked_when_evidence_withdrawn": withdrawn,
            "replay_checked": replay,
        }))
    }
}
