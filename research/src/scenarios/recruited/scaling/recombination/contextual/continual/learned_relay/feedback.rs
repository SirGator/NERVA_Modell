//! Test whether a learned change travels over a feedback path into local formation.

use super::super::{Prototype, identities};
use super::rotation::{
    Family, HOME, MATURATION, ROTATED, Routes, THRESHOLD, assigned, count_fresh, observed_path,
    routes, same_ids,
};
use super::{
    FRAME_US, GRID, Layers, LiveTissue, OBSERVATION_DELAY_US, OBSERVATION_WEIGHT, PROBE_RELAY_AT,
    RELAY_EDGE_BASE, REPETITIONS, Reader, RecruitedLearnedRelay, RecruitmentMatch, RelayPolicy,
    Trace, exact, fail, shuffle, start_relay_tissue, tissue_without_prefix_routes,
};
use crate::scenarios::recruited::recruited_cell;
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::{Network, NeuronId, NeuronRole, Synapse, SynapseId},
    development::ConfirmedGrowthDomain,
    primitives::Weight,
};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 4] = ["feedback", "forward_cut", "return_cut", "gate_cut"];
const RELAY_TO_MARKER_US: u64 = 300;
const PAYLOAD_TO_MARKER_US: u64 = 25;
const GATE_TO_MARKER_US: u64 = 5;
const MARKER_AT: u64 = PROBE_RELAY_AT + 45;
const WEAK_INPUT: f32 = 0.55;
const STRONG_INPUT: f32 = 1.1;
const AUXILIARY_PER_DOMAIN: u64 = 4;
const METRICS: [&str; 9] = [
    "grounded_paths",
    "forward_marker_windows_match",
    "return_marker_windows_match",
    "forward_rotations",
    "return_rotations",
    "premature_changes",
    "fresh_contacts",
    "correct_recall",
    "retained_paths",
];

pub struct RecruitedRelayFeedback;

#[derive(Clone, Copy, Serialize)]
struct Endpoint {
    family: Family,
    markers: [u64; 3],
    gate: u64,
    gate_edges: [u64; 3],
    outgoing_bridge: [u64; 3],
}

impl Endpoint {
    fn new(family: Family, index: usize, auxiliary_base: u64) -> Self {
        let start = auxiliary_base + AUXILIARY_PER_DOMAIN * index as u64;
        Self {
            family,
            markers: [start, start + 1, start + 2],
            gate: start + 3,
            gate_edges: HOME.map(|slot| RELAY_EDGE_BASE + (12 * index + 6 + slot) as u64),
            outgoing_bridge: HOME.map(|slot| RELAY_EDGE_BASE + (12 * index + 9 + slot) as u64),
        }
    }
}

fn add_fixed(
    network: &mut Network,
    id: u64,
    source: u64,
    target: u64,
    weight: f32,
    delay: u64,
) -> Result<()> {
    network
        .add_synapse(
            Synapse::new(
                SynapseId(id),
                NeuronId(source),
                NeuronId(target),
                Weight::new(weight).map_err(fail)?,
                delay,
                false,
            )
            .map_err(fail)?,
        )
        .map_err(fail)
}

fn wire(network: &mut Network, index: usize, local: Endpoint) -> Result<ConfirmedGrowthDomain> {
    for cell in local.markers.into_iter().chain([local.gate]) {
        network
            .add_neuron(recruited_cell(cell, NeuronRole::Sensory)?)
            .map_err(fail)?;
    }
    let base = RELAY_EDGE_BASE + 12 * index as u64;
    let mut observations = Vec::new();
    for slot in HOME {
        let marker = local.markers[slot];
        let observation = base + slot as u64;
        add_fixed(
            network,
            observation,
            marker,
            local.family.motif.relays[slot],
            OBSERVATION_WEIGHT,
            OBSERVATION_DELAY_US,
        )?;
        observations.push(SynapseId(observation));
        add_fixed(
            network,
            base + 3 + slot as u64,
            local.family.motif.payload[slot],
            marker,
            STRONG_INPUT,
            PAYLOAD_TO_MARKER_US,
        )?;
        add_fixed(
            network,
            local.gate_edges[slot],
            local.gate,
            marker,
            WEAK_INPUT,
            GATE_TO_MARKER_US,
        )?;
    }
    Ok(ConfirmedGrowthDomain {
        sources: local
            .family
            .motif
            .prefixes
            .into_iter()
            .chain(local.markers)
            .map(NeuronId)
            .collect(),
        observations,
    })
}

fn wire_bridge(network: &mut Network, sender: Endpoint, receiver: Endpoint) -> Result<()> {
    for slot in HOME {
        add_fixed(
            network,
            sender.outgoing_bridge[slot],
            sender.family.motif.relays[slot],
            receiver.markers[slot],
            WEAK_INPUT,
            RELAY_TO_MARKER_US,
        )?;
    }
    Ok(())
}

#[derive(Serialize)]
struct Window {
    input: Vec<(u64, u64)>,
    trace: Trace,
    routes: Routes,
}

#[derive(Serialize)]
struct Transfer {
    evidence: Vec<Window>,
    recall: [Trace; 3],
}

fn coupled_input(
    donor: Endpoint,
    recipient: Endpoint,
    donor_prefix: usize,
    recipient_prefix: usize,
) -> Vec<(u64, u64)> {
    let donor_relay_at = MARKER_AT - RELAY_TO_MARKER_US;
    let mut input = donor
        .family
        .probe(donor_prefix)
        .map(|(time, cell)| (time - (PROBE_RELAY_AT - donor_relay_at), cell))
        .to_vec();
    input.extend([
        (
            PROBE_RELAY_AT - recipient.family.delay,
            recipient.family.motif.prefixes[recipient_prefix],
        ),
        (MARKER_AT - GATE_TO_MARKER_US, recipient.gate),
    ]);
    input.sort_unstable();
    input
}

fn transfer(
    tissue: &mut LiveTissue,
    donor: Endpoint,
    recipient: Endpoint,
    prescribed_prefixes: [usize; 3],
) -> Result<Transfer> {
    let mut evidence = Vec::new();
    for (prefix, donor_prefix) in prescribed_prefixes.into_iter().enumerate() {
        let input = coupled_input(donor, recipient, donor_prefix, prefix);
        for _ in 0..THRESHOLD.get() {
            let (trace, _) = tissue.present(&input, FRAME_US)?;
            evidence.push(Window {
                input: input.clone(),
                trace,
                routes: routes(tissue, recipient.family)?,
            });
        }
    }
    for _ in 0..MATURATION {
        // The same three local payload spikes support whichever route now owns the slot.
        for prefix in HOME {
            tissue.present(&recipient.family.probe(prefix), FRAME_US)?;
        }
    }
    let recall = [
        tissue.present(&recipient.family.probe(0), FRAME_US)?.0,
        tissue.present(&recipient.family.probe(1), FRAME_US)?.0,
        tissue.present(&recipient.family.probe(2), FRAME_US)?.0,
    ];
    Ok(Transfer { evidence, recall })
}

fn confirmed_markers(
    transfer: &Transfer,
    recipient: Endpoint,
    expected: Option<[usize; 3]>,
) -> usize {
    transfer
        .evidence
        .iter()
        .enumerate()
        .filter(|(index, window)| {
            let observed = window
                .trace
                .sensory
                .iter()
                .copied()
                .filter(|&(_, cell)| recipient.markers.contains(&cell))
                .collect::<Vec<_>>();
            let target = expected.map(|slots| recipient.markers[slots[index / THRESHOLD.get()]]);
            window.trace.settled && observed == target.map(|cell| (MARKER_AT, cell)).as_slice()
        })
        .count()
}

fn recall_score(
    transfer: &Transfer,
    endpoint: Endpoint,
    paths: &[Option<Prototype>; 3],
    assignment: [usize; 3],
) -> usize {
    transfer
        .recall
        .iter()
        .zip(assignment)
        .filter(|(trace, target)| {
            trace.relays == [(PROBE_RELAY_AT, endpoint.family.motif.relays[*target])]
                && exact(trace, &paths[*target..*target + 1])
        })
        .count()
}

fn early_changes(transfer: &Transfer, initial: &Routes, rotates: bool) -> usize {
    let before = transfer.evidence.len() - usize::from(rotates);
    transfer.evidence[..before]
        .iter()
        .filter(|window| !same_ids(initial, &window.routes))
        .count()
}

impl Scenario for RecruitedRelayFeedback {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_relay_feedback"
    }

    fn default_config(&self) -> u64 {
        8
    }

    fn set_parameter(&self, inputs: &mut u64, key: &str, value: &Value) -> Result<()> {
        RecruitedLearnedRelay.set_parameter(inputs, key, value)
    }

    fn validate(&self, inputs: &u64) -> Result<()> {
        RecruitedLearnedRelay.validate(inputs)?;
        if !inputs.is_multiple_of(8) {
            return Err(error("relay feedback requires paired domains"));
        }
        Ok(())
    }

    fn snapshot(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut settings = RecruitedLearnedRelay.snapshot(
            inputs,
            seed,
            &Intervention {
                name: "learned".into(),
            },
        );
        settings["protocol"] = json!("NERVA-Recruited-Relay-Feedback/1");
        settings["intervention"] = json!(arm.name);
        let domains = inputs / 4;
        settings["sizes"] = json!([inputs + 7 * domains, 2 * inputs + 3 * domains, inputs]);
        settings["context"] = json!({
            "domains": domains, "paired_domains": domains / 2,
            "training_minimum_sources": [4, 1], "training_rounds": REPETITIONS,
            "probe_match": "complete_pool_cover", "probe_learning_enabled": true,
            "forward_prefix_order": ROTATED, "return_prefix_order": HOME,
            "bridge_delay_us": RELAY_TO_MARKER_US, "gate_delay_us": GATE_TO_MARKER_US,
            "payload_to_marker_us": PAYLOAD_TO_MARKER_US, "marker_at_us": MARKER_AT,
            "bridge_weight": WEAK_INPUT, "gate_weight": WEAK_INPUT, "payload_marker_weight": STRONG_INPUT,
            "confirmations": THRESHOLD.get(), "maturation_rounds": MATURATION,
            "ablation_after_shared_bootstrap": arm.name != "feedback",
        });
        let config = settings["relay_learning"].as_object_mut().unwrap();
        for key in ["lesion", "probe_jitters_us", "live_mixture_repetitions"] {
            config.remove(key);
        }
        config.insert("observation_sources".into(), json!("local_marker_cells"));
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
            return Err(error("unknown relay feedback intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (mut network, motifs, relays) = tissue_without_prefix_routes(layers, seed)?;
        let mut delays = GRID;
        shuffle(&mut delays, &mut (seed ^ 0x7234_EE14_9547_912F));
        let endpoints = motifs
            .into_iter()
            .enumerate()
            .map(|(index, motif)| {
                Endpoint::new(
                    Family {
                        motif,
                        delay: delays[index % delays.len()],
                    },
                    index,
                    relays.end,
                )
            })
            .collect::<Vec<_>>();
        let mut groups = Vec::new();
        for (index, &endpoint) in endpoints.iter().enumerate() {
            groups.push(wire(&mut network, index, endpoint)?);
        }
        for (index, &endpoint) in endpoints.iter().enumerate() {
            wire_bridge(&mut network, endpoint, endpoints[index ^ 1])?;
        }
        let anatomy = crate::fingerprint_debug(&network);
        let (mut tissue, mut pools) = start_relay_tissue(
            layers,
            seed,
            RelayPolicy::Exchange(THRESHOLD),
            network,
            relays,
            groups,
            4,
        )?;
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
        let measure =
            |tissue: &LiveTissue, endpoint: Endpoint, assignment: [usize; 3]| -> Result<_> {
                let reader = Reader {
                    network: tissue.simulation.network(),
                    pools: &pools,
                    layers,
                    relays: tissue.relays.clone(),
                    at: tissue.frame,
                };
                let mut paths = [None; 3];
                for (prefix, target) in assignment.into_iter().enumerate() {
                    paths[target] = observed_path(&reader, endpoint.family, prefix, target)?;
                }
                let path_ids = paths.map(|path| path.map(|path| identities(reader.network, path)));
                Ok((paths, path_ids))
            };
        let initial = endpoints
            .iter()
            .map(|&endpoint| {
                let (paths, path_ids) = measure(&tissue, endpoint, HOME)?;
                Ok((routes(&tissue, endpoint.family)?, paths, path_ids))
            })
            .collect::<Result<Vec<_>>>()?;
        let cut_edges = endpoints
            .chunks_exact(2)
            .flat_map(|pair| match arm.name.as_str() {
                "forward_cut" => Some(pair[0].outgoing_bridge),
                "return_cut" => Some(pair[1].outgoing_bridge),
                "gate_cut" => Some(pair[1].gate_edges),
                _ => None,
            })
            .flatten()
            .collect::<Vec<_>>();
        for &edge in &cut_edges {
            tissue
                .simulation
                .remove_synapse(SynapseId(edge))
                .map_err(fail)?;
        }
        let mut transfers = Vec::new();
        for pair in endpoints.chunks_exact(2) {
            let forward = transfer(&mut tissue, pair[0], pair[1], ROTATED)?;
            let returned = transfer(&mut tissue, pair[1], pair[0], HOME)?;
            transfers.push((forward, returned));
        }

        let mut counts = [0; METRICS.len()];
        let mut pairs = Vec::new();
        let advances = matches!(arm.name.as_str(), "feedback" | "return_cut");
        let returns = arm.name == "feedback";
        let forward_slots = if advances { ROTATED } else { HOME };
        let return_slots = if returns { ROTATED } else { HOME };
        for (pair, (forward, returned)) in transfers.into_iter().enumerate() {
            let [a, b] = [endpoints[2 * pair], endpoints[2 * pair + 1]];
            let (a_boot, a_paths, a_initial) = &initial[2 * pair];
            let (b_boot, b_paths, b_initial) = &initial[2 * pair + 1];
            let a_final = routes(&tissue, a.family)?;
            let b_final = routes(&tissue, b.family)?;
            let (_, a_retained) = measure(&tissue, a, return_slots)?;
            let (_, b_retained) = measure(&tissue, b, forward_slots)?;
            let a_transition = &returned.evidence.last().unwrap().routes;
            let b_transition = &forward.evidence.last().unwrap().routes;
            let values = [
                a_paths.iter().flatten().count() + b_paths.iter().flatten().count(),
                confirmed_markers(&forward, b, advances.then_some(ROTATED)),
                confirmed_markers(
                    &returned,
                    a,
                    (arm.name != "return_cut").then_some(forward_slots),
                ),
                usize::from(assigned(b_transition, b.family, ROTATED)),
                usize::from(assigned(a_transition, a.family, ROTATED)),
                early_changes(&forward, b_boot, advances)
                    + early_changes(&returned, a_boot, returns)
                    + usize::from(!same_ids(a_transition, &a_final))
                    + usize::from(!same_ids(b_transition, &b_final)),
                count_fresh(a_boot, a_transition) + count_fresh(b_boot, b_transition),
                recall_score(&returned, a, a_paths, return_slots)
                    + recall_score(&forward, b, b_paths, forward_slots),
                a_initial
                    .iter()
                    .zip(&a_retained)
                    .chain(b_initial.iter().zip(&b_retained))
                    .filter(|(before, after)| before.is_some() && before == after)
                    .count(),
            ];
            counts
                .iter_mut()
                .zip(values)
                .for_each(|(total, value)| *total += value);
            pairs.push(json!({
                "endpoints": [a,b], "boot": [a_boot,b_boot], "initial_paths": [a_initial,b_initial],
                "forward": forward, "return": returned, "final_routes": [a_final,b_final],
                "final_paths": [a_retained,b_retained],
            }));
        }
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(counts)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"anatomy": anatomy, "training_order": training_order, "pairs": pairs,
                "ablation": cut_edges, "cells": 26 * endpoints.len()}),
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
                    row["details"]["pairs"].as_array().is_some_and(|pairs| {
                        METRICS.into_iter().zip(expected).all(|(key, factor)| {
                            row["metrics"][key].as_f64() == Some((pairs.len() * factor) as f64)
                        })
                    })
                })
        };
        let intact = check("feedback", [6, 9, 9, 1, 1, 0, 6, 6, 6]);
        let forward_cut = check("forward_cut", [6, 9, 9, 0, 0, 0, 0, 6, 6]);
        let return_cut = check("return_cut", [6, 9, 9, 1, 0, 0, 3, 6, 6]);
        let gate_cut = check("gate_cut", [6, 9, 9, 0, 0, 0, 0, 6, 6]);
        let paired = records
            .iter()
            .filter(|row| row["job"]["intervention"] == "feedback")
            .all(|row| {
                ARMS[1..].iter().all(|arm| {
                    records.iter().any(|control| {
                        control["job"]["intervention"] == *arm
                            && control["job"]["seed"] == row["job"]["seed"]
                            && control["job"]["variant"] == row["job"]["variant"]
                            && control["details"]["anatomy"] == row["details"]["anatomy"]
                            && control["details"]["pairs"]
                                .as_array()
                                .zip(row["details"]["pairs"].as_array())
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
            "status": self.name(), "passed": intact && forward_cut && return_cut && gate_cut && paired && replay,
            "feedback": intact,"forward_cut": forward_cut,"return_cut": return_cut,"gate_cut": gate_cut,
            "paired": paired, "replay_checked": replay,
        }))
    }
}
