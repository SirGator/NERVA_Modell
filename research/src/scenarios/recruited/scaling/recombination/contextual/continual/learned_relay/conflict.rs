//! Two feedback routes disagree about a learned prefix, followed by unambiguous adaptation.

use super::super::{Prototype, identities};
use super::RecruitedLearnedRelay;
use super::feedback::{Endpoint, RecruitedRelayFeedback, add_fixed, wire};
use super::rotation::{
    Family, HOME, MATURATION, ROTATED, Routes, THRESHOLD, assigned, count_fresh, observed_path,
    routes, same_ids,
};
use super::{
    FRAME_US, GRID, Layers, LiveTissue, PREFIX_AT, PROBE_RELAY_AT, REPETITIONS, Reader,
    RecruitmentMatch, RelayPolicy, Trace, exact, fail, shuffle, start_relay_tissue,
    tissue_without_prefix_routes,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::core::SynapseId;
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 3] = ["protected", "legacy", "silent"];
const BRIDGE_US: u64 = 300;
const BRIDGE_WEIGHT: f32 = 0.45;
const PREFIX_WEIGHT: f32 = 0.85;
const NOMINAL_MARKER_US: u64 = 45;
const ORDER_SHIFT_US: i64 = 20;
const CONFLICT_ROUNDS: usize = 12;
const OTHER_ROTATION: [usize; 3] = [2, 0, 1];
const METRICS: [&str; 10] = [
    "grounded_paths",
    "evidence_windows_match",
    "intact_slots_through_conflict",
    "stable_incumbent_weights",
    "conflict_recall",
    "exchange_round_sum",
    "premature_exchange",
    "fresh_contacts",
    "adapted_recall",
    "retained_paths",
];

pub struct RecruitedConflictingFeedback;

#[derive(Clone, Copy, Serialize)]
struct Motif {
    left: Endpoint,
    right: Endpoint,
    receiver: Endpoint,
}

#[derive(Serialize)]
struct Window {
    input: Vec<(u64, u64)>,
    trace: Trace,
    routes: Routes,
}

#[derive(Serialize)]
struct Trial {
    coherent_lead: Vec<Window>,
    disagreement: Vec<Window>,
    conflict_recall: Vec<Trace>,
    adaptation: Vec<Window>,
    adapted_recall: Vec<Trace>,
}

fn present(
    tissue: &mut LiveTissue,
    motif: Motif,
    prefix: usize,
    competing: bool,
    flip: bool,
) -> Result<Window> {
    let Family { delay, .. } = motif.receiver.family;
    let marker_time = PREFIX_AT + delay + NOMINAL_MARKER_US;
    let mut input = vec![(PREFIX_AT, motif.receiver.family.motif.prefixes[prefix])];
    let earlier = if flip {
        ORDER_SHIFT_US
    } else {
        -ORDER_SHIFT_US
    };
    for (endpoint, donor_prefix, shift) in [
        (
            motif.left,
            ROTATED[prefix],
            if competing { earlier } else { 0 },
        ),
        (
            motif.right,
            if competing {
                OTHER_ROTATION[prefix]
            } else {
                ROTATED[prefix]
            },
            if competing { -earlier } else { 0 },
        ),
    ] {
        let relay_time = (marker_time - BRIDGE_US).saturating_add_signed(shift);
        // Keep the donor's learned binding confirmed by a symmetric local payload.
        input.extend(
            endpoint
                .family
                .probe(donor_prefix)
                .map(|(time, cell)| (time - (PROBE_RELAY_AT - relay_time), cell)),
        );
    }
    input.sort_unstable();
    let (trace, _) = tissue.present(&input, FRAME_US)?;
    Ok(Window {
        input,
        trace,
        routes: routes(tissue, motif.receiver.family)?,
    })
}

fn present_rounds(
    tissue: &mut LiveTissue,
    motif: Motif,
    rounds: usize,
    competing: bool,
) -> Result<Vec<Window>> {
    let mut evidence = Vec::new();
    for round in 0..rounds {
        for prefix in HOME {
            evidence.push(present(tissue, motif, prefix, competing, round % 2 != 0)?);
        }
    }
    Ok(evidence)
}

fn trial(
    tissue: &mut LiveTissue,
    motif: Motif,
    pools: &[super::super::RecruitmentPool],
    silent: bool,
) -> Result<Trial> {
    let coherent_lead = present_rounds(tissue, motif, THRESHOLD.get() - 1, false)?;
    let cut = if silent {
        motif
            .left
            .outgoing_bridge
            .into_iter()
            .chain(motif.right.outgoing_bridge)
            .map(|id| {
                tissue
                    .simulation
                    .remove_synapse(SynapseId(id))
                    .map_err(fail)
            })
            .collect::<Result<Vec<_>>>()?
    } else {
        Vec::new()
    };
    let disagreement = present_rounds(tissue, motif, CONFLICT_ROUNDS, true)?;
    // Read the trained network independently so the recall itself adds no votes.
    let reader = Reader {
        network: tissue.simulation.network(),
        pools,
        layers: tissue.layers,
        relays: tissue.relays.clone(),
        at: tissue.frame,
    };
    let conflict_recall = HOME
        .into_iter()
        .map(|prefix| reader.trace(&motif.receiver.family.probe(prefix)))
        .collect::<Result<_>>()?;
    for edge in cut {
        tissue.simulation.add_synapse(edge).map_err(fail)?;
    }
    let adaptation = present_rounds(tissue, motif, THRESHOLD.get(), false)?;
    for _ in 0..MATURATION {
        for prefix in HOME {
            tissue.present(&motif.receiver.family.probe(prefix), FRAME_US)?;
        }
    }
    let adapted_recall = HOME
        .into_iter()
        .map(|prefix| {
            tissue
                .present(&motif.receiver.family.probe(prefix), FRAME_US)
                .map(|(trace, _)| trace)
        })
        .collect::<Result<_>>()?;
    Ok(Trial {
        coherent_lead,
        disagreement,
        conflict_recall,
        adaptation,
        adapted_recall,
    })
}

fn correct_markers(windows: &[Window], motif: Motif, competing: bool, silent: bool) -> usize {
    let time = PREFIX_AT + motif.receiver.family.delay + NOMINAL_MARKER_US;
    windows
        .iter()
        .enumerate()
        .filter(|(index, window)| {
            let prefix = index % HOME.len();
            let observed = window
                .trace
                .sensory
                .iter()
                .copied()
                .filter(|&(_, cell)| motif.receiver.markers.contains(&cell))
                .collect::<Vec<_>>();
            let mut expected = Vec::new();
            if !silent {
                if competing {
                    let left_shift = if (index / HOME.len()).is_multiple_of(2) {
                        -ORDER_SHIFT_US
                    } else {
                        ORDER_SHIFT_US
                    };
                    expected.push((
                        time.saturating_add_signed(left_shift),
                        motif.receiver.markers[ROTATED[prefix]],
                    ));
                    expected.push((
                        time.saturating_add_signed(-left_shift),
                        motif.receiver.markers[OTHER_ROTATION[prefix]],
                    ));
                    expected.sort_unstable();
                } else {
                    expected.push((time, motif.receiver.markers[ROTATED[prefix]]));
                }
            }
            window.trace.settled && observed == expected
        })
        .count()
}

fn correct_recall(
    traces: &[Trace],
    family: Family,
    paths: &[Option<Prototype>; 3],
    targets: [usize; 3],
) -> usize {
    traces
        .iter()
        .zip(targets)
        .filter(|(trace, target)| {
            trace.relays == [(PROBE_RELAY_AT, family.motif.relays[*target])]
                && exact(trace, &paths[*target..*target + 1])
        })
        .count()
}

impl Scenario for RecruitedConflictingFeedback {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_conflicting_feedback"
    }

    fn default_config(&self) -> u64 {
        12
    }

    fn set_parameter(&self, inputs: &mut u64, key: &str, value: &Value) -> Result<()> {
        RecruitedLearnedRelay.set_parameter(inputs, key, value)
    }

    fn validate(&self, inputs: &u64) -> Result<()> {
        RecruitedLearnedRelay.validate(inputs)?;
        if !inputs.is_multiple_of(12) {
            return Err(error(
                "conflicting feedback requires groups of three domains",
            ));
        }
        Ok(())
    }

    fn snapshot(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut settings = RecruitedRelayFeedback::PrefixTrace.snapshot(
            inputs,
            seed,
            &Intervention {
                name: "feedback".into(),
            },
        );
        settings["protocol"] = json!("NERVA-Recruited-Conflicting-Feedback/1");
        settings["intervention"] = json!(arm.name);
        settings["context"] = json!({
            "domains": inputs / 4, "triples": inputs / 12,
            "training_rounds": REPETITIONS, "training_minimum_sources": [4, 1],
            "first_alternative": ROTATED, "second_alternative": OTHER_ROTATION,
            "bridge_delay_us": BRIDGE_US, "bridge_weight": BRIDGE_WEIGHT,
            "prefix_input": PREFIX_WEIGHT, "prefix_to_marker_us": 25,
            "alternating_donor_offset_us": ORDER_SHIFT_US,
            "coherent_lead_rounds": THRESHOLD.get() - 1, "conflict_rounds": CONFLICT_ROUNDS,
            "confirmations": THRESHOLD.get(), "maturation_rounds": MATURATION,
            "bootstrap_before_intervention": true,
            "hold_ambiguous_weights": arm.name != "legacy",
            "cut_two_bridges_during_conflict": arm.name == "silent",
            "same_environment_delay_within_triple": true,
        });
        settings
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
        if !ARMS.contains(&arm.name.as_str()) {
            return Err(error("unknown conflicting feedback intervention"));
        }
        let protocol = RecruitedRelayFeedback::PrefixTrace;
        let layers = Layers { inputs: *inputs };
        let (mut network, families, relays) = tissue_without_prefix_routes(layers, seed)?;
        let mut delays = GRID;
        shuffle(&mut delays, &mut (seed ^ 0x7234_EE14_9547_912F));
        let endpoints = families
            .into_iter()
            .enumerate()
            .map(|(index, motif)| {
                Endpoint::new(
                    protocol,
                    Family {
                        motif,
                        delay: delays[(index / 3) % delays.len()],
                    },
                    index,
                    relays.end,
                )
            })
            .collect::<Vec<_>>();
        let mut groups = Vec::new();
        for (index, &endpoint) in endpoints.iter().enumerate() {
            groups.push(wire(
                &mut network,
                protocol.edge_base(index),
                endpoint,
                PREFIX_WEIGHT,
            )?);
        }
        let triples = endpoints
            .chunks_exact(3)
            .map(|triple| Motif {
                left: triple[0],
                right: triple[1],
                receiver: triple[2],
            })
            .collect::<Vec<_>>();
        for &motif in &triples {
            for donor in [motif.left, motif.right] {
                for slot in HOME {
                    add_fixed(
                        &mut network,
                        donor.outgoing_bridge[slot],
                        donor.family.motif.relays[slot],
                        motif.receiver.markers[slot],
                        BRIDGE_WEIGHT,
                        BRIDGE_US,
                    )?;
                }
            }
        }
        let anatomy = crate::fingerprint_debug(&network);
        let policy = if arm.name == "legacy" {
            RelayPolicy::Exchange(THRESHOLD)
        } else {
            RelayPolicy::ProtectedExchange(THRESHOLD)
        };
        let (mut tissue, mut pools) =
            start_relay_tissue(layers, seed, policy, network, relays, groups, 4)?;
        let mut training_order = (0..endpoints.len())
            .flat_map(|i| HOME.map(|slot| (i, slot)))
            .collect::<Vec<_>>();
        shuffle(&mut training_order, &mut (seed ^ 0xE2B8_97CD_5447_2617));
        for _ in 0..REPETITIONS {
            for &(index, slot) in &training_order {
                tissue.present(&endpoints[index].family.exposure(slot, slot), FRAME_US)?;
            }
        }
        for pool in &mut pools {
            pool.match_rule = RecruitmentMatch::CompletePoolCover;
        }
        let measure = |tissue: &LiveTissue, endpoint: Endpoint, targets: [usize; 3]| -> Result<_> {
            let reader = Reader {
                network: tissue.simulation.network(),
                pools: &pools,
                layers,
                relays: tissue.relays.clone(),
                at: tissue.frame,
            };
            let mut paths = [None; 3];
            for (prefix, target) in targets.into_iter().enumerate() {
                paths[target] = observed_path(&reader, endpoint.family, prefix, target)?;
            }
            Ok((
                paths,
                paths.map(|path| path.map(|path| identities(reader.network, path))),
            ))
        };
        let initial = endpoints
            .iter()
            .map(|&endpoint| {
                let (paths, ids) = measure(&tissue, endpoint, HOME)?;
                Ok((routes(&tissue, endpoint.family)?, paths, ids))
            })
            .collect::<Result<Vec<_>>>()?;
        let silent = arm.name == "silent";
        let trials = triples
            .iter()
            .map(|&motif| trial(&mut tissue, motif, &pools, silent))
            .collect::<Result<Vec<_>>>()?;
        let mut counts = [0; METRICS.len()];
        let mut details = Vec::new();
        for (index, (&motif, trial)) in triples.iter().zip(trials).enumerate() {
            let family = motif.receiver.family;
            let old = &initial[3 * index..3 * index + 3];
            let after = [
                measure(&tissue, motif.left, HOME)?.1,
                measure(&tissue, motif.right, HOME)?.1,
                measure(&tissue, motif.receiver, ROTATED)?.1,
            ];
            let final_routes = routes(&tissue, family)?;
            let baseline = &old[2].0;
            let initial_conflict = &trial.disagreement[HOME.len() - 1].routes;
            let final_conflict = &trial.disagreement.last().unwrap().routes;
            let first_exchange = trial
                .adaptation
                .iter()
                .position(|window| assigned(&window.routes, family, ROTATED));
            let expected_index = if silent {
                HOME.len() - 1
            } else {
                HOME.len() * THRESHOLD.get() - 1
            };
            let fresh = first_exchange.map_or(0, |first| {
                count_fresh(baseline, &trial.adaptation[first].routes)
            });
            let stable_weights = initial_conflict
                .iter()
                .zip(final_conflict)
                .filter(|(before, after)| {
                    matches!((&before[..], &after[..]), ([first], [last])
                    if first.id == last.id && first.weight == last.weight)
                })
                .count();
            let held = trial
                .coherent_lead
                .iter()
                .chain(&trial.disagreement)
                .all(|window| same_ids(baseline, &window.routes));
            let adapted = trial.adaptation.iter().enumerate().all(|(index, window)| {
                if index < expected_index {
                    same_ids(baseline, &window.routes)
                } else {
                    assigned(&window.routes, family, ROTATED)
                        && same_ids(&window.routes, &final_routes)
                }
            });
            let values = [
                old.iter()
                    .map(|(_, paths, _)| paths.iter().flatten().count())
                    .sum(),
                correct_markers(&trial.coherent_lead, motif, false, false)
                    + correct_markers(&trial.disagreement, motif, true, silent)
                    + correct_markers(&trial.adaptation, motif, false, false),
                usize::from(held),
                stable_weights,
                correct_recall(&trial.conflict_recall, family, &old[2].1, HOME),
                first_exchange.map_or(0, |first| first / HOME.len() + 1),
                usize::from(!adapted),
                fresh,
                correct_recall(&trial.adapted_recall, family, &old[2].1, ROTATED),
                old.iter()
                    .flat_map(|(_, _, ids)| ids)
                    .zip(after.iter().flatten())
                    .filter(|(before, after)| before.is_some() && before == after)
                    .count(),
            ];
            counts
                .iter_mut()
                .zip(values)
                .for_each(|(total, value)| *total += value);
            details.push(json!({
                "motif": motif, "boot": old.iter().map(|(routes, _, _)| routes).collect::<Vec<_>>(),
                "initial_paths": old.iter().map(|(_, _, ids)| ids).collect::<Vec<_>>(),
                "final_paths": after, "final_routes": final_routes, "first_exchange": first_exchange,
                "trial": trial,
            }));
        }
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(counts)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"anatomy": anatomy, "training_order": training_order, "triples": details,
                "cells": 25 * endpoints.len()}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let check = |arm: &str, expected: [usize; METRICS.len()]| {
            let mut rows = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            rows.peek().is_some()
                && rows.all(|row| {
                    row["details"]["triples"].as_array().is_some_and(|triples| {
                        METRICS.into_iter().zip(expected).all(|(key, factor)| {
                            row["metrics"][key].as_f64() == Some((triples.len() * factor) as f64)
                        })
                    })
                })
        };
        let windows = HOME.len() * (2 * THRESHOLD.get() - 1 + CONFLICT_ROUNDS);
        let protected = check("protected", [9, windows, 1, 3, 3, 3, 0, 3, 3, 9]);
        let legacy = check("legacy", [9, windows, 1, 0, 0, 3, 0, 3, 3, 9]);
        let silent = check("silent", [9, windows, 1, 0, 0, 1, 0, 3, 3, 9]);
        let paired = records
            .iter()
            .filter(|row| row["job"]["intervention"] == "protected")
            .all(|row| {
                ARMS[1..].iter().all(|arm| {
                    records.iter().any(|control| {
                        control["job"]["intervention"] == *arm
                            && control["job"]["seed"] == row["job"]["seed"]
                            && control["job"]["variant"] == row["job"]["variant"]
                            && control["details"]["anatomy"] == row["details"]["anatomy"]
                            && control["details"]["triples"]
                                .as_array()
                                .zip(row["details"]["triples"].as_array())
                                .is_some_and(|(control, primary)| {
                                    control.len() == primary.len()
                                        && control.iter().zip(primary).all(|(a, b)| {
                                            a["boot"] == b["boot"]
                                                && a["initial_paths"] == b["initial_paths"]
                                        })
                                })
                    })
                })
            });
        Ok(json!({
            "status": self.name(), "passed": protected && legacy && silent && paired && replay,
            "protected": protected, "legacy": legacy, "silent": silent, "paired": paired, "replay_checked": replay,
        }))
    }
}
