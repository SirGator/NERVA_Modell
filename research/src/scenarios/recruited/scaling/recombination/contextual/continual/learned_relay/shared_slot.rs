//! Two candidate cycles contend for the vacancy made by one shared departure.

use super::super::super::Episode;
use super::super::{Prototype, identities};
use super::feedback::add_fixed;
use super::rotation::{MATURATION, THRESHOLD};
use super::{
    FRAME_US, GRID, Layers, LiveTissue, OBSERVATION_DELAY_US, OBSERVATION_WEIGHT, PREFIX_AT,
    PROBE_RELAY_AT, RELAY_EDGE_BASE, REPETITIONS, Reader, RecruitedLearnedRelay, RecruitmentMatch,
    RelayPolicy, Trace, exact, fail, prototype_at, shuffle, start_relay_tissue,
};
use crate::scenarios::recruited::{cells, recruited_cell};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::{NeuronId, NeuronRole, SynapseId},
    development::ConfirmedGrowthDomain,
};
use serde::Serialize;
use serde_json::{Value, json};
use std::num::NonZeroUsize;

const ARMS: [&str; 3] = ["withdraw_left", "withdraw_right", "both_confirmed"];
const CAPACITY: NonZeroUsize = NonZeroUsize::new(2).unwrap();
const HOME: [usize; 8] = [0, 0, 1, 1, 2, 2, 3, 3];
const LEFT: [usize; 8] = [1, 0, 2, 1, 0, 2, 3, 3];
const RIGHT: [usize; 8] = [1, 0, 1, 3, 2, 2, 0, 3];
const BRANCHES: [(usize, usize); 4] = [(2, 2), (3, 3), (4, 0), (6, 0)];
const SHARED: (usize, usize) = (0, 1);
const ANCHOR_AFTER_RELAY_US: u64 = 55;
const SLOTS: usize = 4;
const CELLS_PER_MESH: usize = 32;
const METRICS: [&str; 8] = [
    "grounded_paths",
    "full_meshes",
    "unchanged_before_withdrawal",
    "pre_withdrawal_recall",
    "selected_moves",
    "fresh_contacts",
    "post_withdrawal_recall",
    "retained_paths",
];

pub struct RecruitedSharedSlotCycle;

#[derive(Clone, Copy, Serialize)]
struct Mesh {
    payload: [u64; 2],
    prefixes: [u64; 8],
    observations: [u64; SLOTS],
    relays: [u64; SLOTS],
    delay: u64,
}

impl Mesh {
    fn exposure(self, prefix: usize, target: usize) -> [(u64, u64); 4] {
        let due = PREFIX_AT + self.delay;
        [
            (PREFIX_AT, self.prefixes[prefix]),
            (due - 65, self.payload[0]),
            (due + 45, self.payload[1]),
            (due + ANCHOR_AFTER_RELAY_US, self.observations[target]),
        ]
    }

    fn balanced(self, prefix: usize) -> Vec<(u64, u64)> {
        let due = PREFIX_AT + self.delay;
        let mut input = vec![
            (PREFIX_AT, self.prefixes[prefix]),
            (due - 65, self.payload[0]),
            (due + 45, self.payload[1]),
        ];
        input.extend(
            self.observations
                .iter()
                .enumerate()
                .map(|(slot, &cell)| (due + 30 + 7 * slot as u64, cell)),
        );
        input.sort_unstable();
        input
    }

    fn probe(self, prefix: usize) -> [(u64, u64); 3] {
        [
            (PROBE_RELAY_AT - self.delay, self.prefixes[prefix]),
            (PROBE_RELAY_AT, self.payload[0]),
            (PROBE_RELAY_AT + 37, self.payload[1]),
        ]
    }
}

#[derive(Clone, Copy, Serialize)]
struct Contact {
    id: u64,
    target: u64,
    delay: u64,
    weight: f32,
}

type Routes = [Vec<Contact>; 8];

fn routes(tissue: &LiveTissue, mesh: Mesh) -> Result<Routes> {
    let network = tissue.simulation.network();
    let mut result = Routes::default();
    for (prefix, contacts) in result.iter_mut().enumerate() {
        *contacts = network
            .outgoing_synapses(NeuronId(mesh.prefixes[prefix]))
            .map_err(fail)?
            .filter(|edge| {
                edge.is_plastic() && edge.is_enabled() && mesh.relays.contains(&edge.post().0)
            })
            .map(|edge| Contact {
                id: edge.id().0,
                target: edge.post().0,
                delay: edge.delay_us(),
                weight: edge.weight().get(),
            })
            .collect();
    }
    Ok(result)
}

fn full(tissue: &LiveTissue, mesh: Mesh) -> Result<bool> {
    for relay in mesh.relays {
        let active = tissue
            .simulation
            .network()
            .incoming_synapses(NeuronId(relay))
            .map_err(fail)?
            .filter(|edge| edge.is_plastic() && edge.is_enabled() && edge.delay_us() == mesh.delay)
            .count();
        if active != CAPACITY.get() {
            return Ok(false);
        }
    }
    Ok(true)
}

fn assigned(routes: &Routes, mesh: Mesh, targets: [usize; 8]) -> bool {
    routes.iter().zip(targets).all(|(contacts, target)| {
        matches!(contacts.as_slice(), [one] if one.target == mesh.relays[target] && one.delay == mesh.delay)
    })
}

fn same_ids(old: &Routes, new: &Routes) -> bool {
    old.iter().zip(new).all(|(a, b)| {
        a.iter()
            .map(|edge| edge.id)
            .eq(b.iter().map(|edge| edge.id))
    })
}

#[derive(Serialize)]
struct Window {
    input: [(u64, u64); 4],
    trace: Trace,
    routes: Routes,
    full: bool,
}

fn present(
    tissue: &mut LiveTissue,
    mesh: Mesh,
    (prefix, target): (usize, usize),
) -> Result<Window> {
    let input = mesh.exposure(prefix, target);
    let (trace, _) = tissue.present(&input, FRAME_US)?;
    Ok(Window {
        input,
        trace,
        routes: routes(tissue, mesh)?,
        full: full(tissue, mesh)?,
    })
}

#[derive(Serialize)]
struct Trial {
    preparation: Vec<Window>,
    waiting_recall: Vec<Trace>,
    choice: Window,
    live_recall: Vec<Trace>,
}

fn trial(
    tissue: &mut LiveTissue,
    mesh: Mesh,
    pools: &[super::super::RecruitmentPool],
    observation: (usize, usize),
) -> Result<Trial> {
    let mut preparation = Vec::new();
    for (prefix, target) in BRANCHES.into_iter().chain([SHARED]) {
        for _ in 0..THRESHOLD.get() {
            preparation.push(present(tissue, mesh, (prefix, target))?);
        }
    }
    let reader = Reader {
        network: tissue.simulation.network(),
        pools,
        layers: tissue.layers,
        relays: tissue.relays.clone(),
        at: tissue.frame,
    };
    let waiting_recall = (0..HOME.len())
        .map(|prefix| reader.trace(&mesh.probe(prefix)))
        .collect::<Result<_>>()?;
    let choice = present(tissue, mesh, observation)?;
    for _ in 0..MATURATION {
        for prefix in 0..HOME.len() {
            tissue.present(&mesh.balanced(prefix), FRAME_US)?;
        }
    }
    let live_recall = (0..HOME.len())
        .map(|prefix| {
            tissue
                .present(&mesh.probe(prefix), FRAME_US)
                .map(|(trace, _)| trace)
        })
        .collect::<Result<_>>()?;
    Ok(Trial {
        preparation,
        waiting_recall,
        choice,
        live_recall,
    })
}

fn paths(
    tissue: &LiveTissue,
    mesh: Mesh,
    pools: &[super::super::RecruitmentPool],
    targets: [usize; 8],
) -> Result<[Option<Prototype>; SLOTS]> {
    let reader = Reader {
        network: tissue.simulation.network(),
        pools,
        layers: tissue.layers,
        relays: tissue.relays.clone(),
        at: tissue.frame,
    };
    let mut paths = [None; SLOTS];
    for (prefix, target) in targets.into_iter().enumerate() {
        if paths[target].is_some() {
            continue;
        }
        let episode = Episode {
            prefix: mesh.prefixes[prefix],
            relay: mesh.relays[target],
            payload: mesh.payload,
        };
        let trace = reader.trace(&mesh.probe(prefix))?;
        paths[target] = prototype_at(reader.network, episode, &trace, PROBE_RELAY_AT);
    }
    Ok(paths)
}

fn recalls(
    traces: &[Trace],
    mesh: Mesh,
    initial_paths: &[Option<Prototype>; SLOTS],
    targets: [usize; 8],
) -> usize {
    traces
        .iter()
        .zip(targets)
        .filter(|(trace, target)| {
            trace.relays == [(PROBE_RELAY_AT, mesh.relays[*target])]
                && exact(trace, &initial_paths[*target..*target + 1])
        })
        .count()
}

impl Scenario for RecruitedSharedSlotCycle {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_shared_slot_cycle"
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
        let mut snapshot = RecruitedLearnedRelay.snapshot(
            inputs,
            seed,
            &Intervention {
                name: "learned".into(),
            },
        );
        snapshot["protocol"] = json!("NERVA-Recruited-Shared-Slot-Cycle/1");
        snapshot["intervention"] = json!(arm.name);
        let meshes = inputs / 4;
        snapshot["sizes"] = json!([inputs + 12 * meshes, 2 * inputs + 4 * meshes, inputs]);
        snapshot["context"] = json!({
            "meshes": meshes, "relay_slots": SLOTS, "capacity": CAPACITY.get(), "training_rounds": REPETITIONS,
            "initial_targets": HOME, "preparation": BRANCHES, "shared_departure": SHARED,
            "confirmations": THRESHOLD.get(), "maturation_rounds": MATURATION,
            "memory_support": ["two_payload_sources", "selected_relay"],
            "training_minimum_sources": [3, 1],
            "pre_withdrawal_probe": "diagnostic_readonly",
            "post_withdrawal_probe": "active",
        });
        let config = snapshot["relay_learning"].as_object_mut().unwrap();
        for key in [
            "observation_sources",
            "probe_jitters_us",
            "lesion",
            "live_mixture_repetitions",
        ] {
            config.remove(key);
        }
        config.insert("candidates_per_delay".into(), json!(CAPACITY.get()));
        config.insert(
            "marker_after_context_us".into(),
            json!(ANCHOR_AFTER_RELAY_US),
        );
        config.insert(
            "observation_sources".into(),
            json!("one_fixed_observation_afferent_per_relay"),
        );
        snapshot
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
        let (observation, expected) = match arm.name.as_str() {
            "withdraw_left" => ((4, 2), RIGHT),
            "withdraw_right" => ((6, 3), LEFT),
            "both_confirmed" => ((4, 0), HOME),
            _ => return Err(error("unknown shared slot intervention")),
        };
        let layers = Layers { inputs: *inputs };
        let mut network = cells(layers)?;
        let groups = inputs / 4;
        let relay_base = 4 * inputs + 12 * groups;
        let relays = relay_base..relay_base + 4 * groups;
        let mut delays = GRID;
        shuffle(&mut delays, &mut (seed ^ 0x7234_EE14_9547_912F));
        let mut payload = (0..*inputs).collect::<Vec<_>>();
        shuffle(&mut payload, &mut (seed ^ 0xD159_33FF_82B4_2881));
        let mut domains = Vec::new();
        let mut meshes = Vec::new();
        for index in 0..groups {
            let start = 4 * inputs + 12 * index;
            let mesh = Mesh {
                payload: [
                    payload[(4 * index) as usize],
                    payload[(4 * index + 1) as usize],
                ],
                prefixes: std::array::from_fn(|prefix| start + prefix as u64),
                observations: std::array::from_fn(|slot| start + 8 + slot as u64),
                relays: std::array::from_fn(|slot| relay_base + 4 * index + slot as u64),
                delay: delays[index as usize % delays.len()],
            };
            for id in mesh.prefixes.into_iter().chain(mesh.observations) {
                network
                    .add_neuron(recruited_cell(id, NeuronRole::Sensory)?)
                    .map_err(fail)?;
            }
            let mut observations = Vec::new();
            for (slot, &relay) in mesh.relays.iter().enumerate() {
                network
                    .add_neuron(recruited_cell(relay, NeuronRole::Processing)?)
                    .map_err(fail)?;
                let edge = RELAY_EDGE_BASE + 4 * index + slot as u64;
                add_fixed(
                    &mut network,
                    edge,
                    mesh.observations[slot],
                    relay,
                    OBSERVATION_WEIGHT,
                    OBSERVATION_DELAY_US,
                )?;
                observations.push(SynapseId(edge));
            }
            domains.push(ConfirmedGrowthDomain {
                sources: mesh
                    .prefixes
                    .into_iter()
                    .chain(mesh.observations)
                    .map(NeuronId)
                    .collect(),
                observations,
            });
            meshes.push(mesh);
        }
        let anatomy = crate::fingerprint_debug(&network);
        let (mut tissue, mut pools) = start_relay_tissue(
            layers,
            seed,
            RelayPolicy::ExchangeWithCapacity {
                confirmations: THRESHOLD,
                capacity: CAPACITY,
            },
            network,
            relays,
            domains,
            3,
        )?;
        let mut training_order = (0..meshes.len())
            .flat_map(|mesh| (0..HOME.len()).map(move |prefix| (mesh, prefix)))
            .collect::<Vec<_>>();
        shuffle(&mut training_order, &mut (seed ^ 0xE2B8_97CD_5447_2617));
        for _ in 0..REPETITIONS {
            for &(index, prefix) in &training_order {
                tissue.present(&meshes[index].exposure(prefix, HOME[prefix]), FRAME_US)?;
            }
        }
        for pool in &mut pools {
            pool.match_rule = RecruitmentMatch::CompletePoolCover;
        }
        let identify = |tissue: &LiveTissue, mesh: Mesh, targets| -> Result<_> {
            let learned = paths(tissue, mesh, &pools, targets)?;
            let ids =
                learned.map(|path| path.map(|path| identities(tissue.simulation.network(), path)));
            Ok((learned, ids))
        };
        let baseline = meshes
            .iter()
            .map(|&mesh| {
                let (learned, ids) = identify(&tissue, mesh, HOME)?;
                Ok((routes(&tissue, mesh)?, full(&tissue, mesh)?, learned, ids))
            })
            .collect::<Result<Vec<_>>>()?;
        let trials = meshes
            .iter()
            .map(|&mesh| trial(&mut tissue, mesh, &pools, observation))
            .collect::<Result<Vec<_>>>()?;
        let mut counts = [0; METRICS.len()];
        let mut details = Vec::new();
        for ((&mesh, trial), (boot, boot_full, learned, before)) in
            meshes.iter().zip(trials).zip(baseline)
        {
            let (_, after) = identify(&tissue, mesh, expected)?;
            let final_routes = routes(&tissue, mesh)?;
            let changed_after_choice = boot
                .iter()
                .zip(&trial.choice.routes)
                .filter(
                    |(a, b)| matches!((&a[..], &b[..]), ([first], [last]) if first.id != last.id),
                )
                .count();
            let fresh = boot.iter().zip(&trial.choice.routes).filter(|(a, b)| {
                matches!((&a[..], &b[..]), ([first], [last]) if first.id != last.id && last.weight == 0.0)
            }).count();
            let final_assignment = assigned(&trial.choice.routes, mesh, expected)
                && same_ids(&trial.choice.routes, &final_routes);
            let held = assigned(&boot, mesh, HOME)
                && trial
                    .preparation
                    .iter()
                    .all(|window| same_ids(&window.routes, &boot));
            let full = boot_full
                && trial.preparation.iter().all(|window| window.full)
                && trial.choice.full
                && full(&tissue, mesh)?;
            let values = [
                learned.iter().flatten().count(),
                usize::from(full),
                usize::from(held),
                recalls(&trial.waiting_recall, mesh, &learned, HOME),
                if final_assignment {
                    changed_after_choice
                } else {
                    HOME.len() + 1
                },
                fresh,
                recalls(&trial.live_recall, mesh, &learned, expected),
                before
                    .iter()
                    .zip(&after)
                    .filter(|(a, b)| a.is_some() && a == b)
                    .count(),
            ];
            counts
                .iter_mut()
                .zip(values)
                .for_each(|(total, value)| *total += value);
            details.push(json!({
                "mesh": mesh, "boot": boot, "initial_paths": before, "final_paths": after,
                "final_routes": final_routes, "trial": trial,
            }));
        }
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(counts)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"anatomy": anatomy, "training_order": training_order, "meshes": details,
                "cells": CELLS_PER_MESH * meshes.len()}),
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
                    row["details"]["meshes"].as_array().is_some_and(|meshes| {
                        METRICS.into_iter().zip(expected).all(|(key, factor)| {
                            row["metrics"][key].as_f64() == Some((meshes.len() * factor) as f64)
                        })
                    })
                })
        };
        let withdrew_left = check("withdraw_left", [4, 1, 1, 8, 3, 3, 8, 4]);
        let withdrew_right = check("withdraw_right", [4, 1, 1, 8, 3, 3, 8, 4]);
        let both_confirmed = check("both_confirmed", [4, 1, 1, 8, 0, 0, 8, 4]);
        let paired = records
            .iter()
            .filter(|row| row["job"]["intervention"] == "both_confirmed")
            .all(|row| {
                ARMS[..2].iter().all(|arm| {
                    records.iter().any(|control| {
                        control["job"]["intervention"] == *arm
                            && control["job"]["seed"] == row["job"]["seed"]
                            && control["job"]["variant"] == row["job"]["variant"]
                            && control["details"]["anatomy"] == row["details"]["anatomy"]
                            && control["details"]["meshes"]
                                .as_array()
                                .zip(row["details"]["meshes"].as_array())
                                .is_some_and(|(control, primary)| {
                                    control.len() == primary.len()
                                        && control.iter().zip(primary).all(|(a, b)| {
                                            a["boot"] == b["boot"]
                                                && a["initial_paths"] == b["initial_paths"]
                                                && a["trial"]["preparation"]
                                                    == b["trial"]["preparation"]
                                        })
                                })
                    })
                })
            });
        Ok(json!({
            "status": self.name(), "passed": withdrew_left && withdrew_right && both_confirmed && paired && replay,
            "withdraw_left": withdrew_left, "withdraw_right": withdrew_right,
            "both_confirmed": both_confirmed, "paired": paired, "replay_checked": replay,
        }))
    }
}
