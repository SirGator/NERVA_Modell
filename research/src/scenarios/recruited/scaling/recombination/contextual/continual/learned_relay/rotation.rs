//! Rotate three independently learned bindings with no spare target slot.

use std::{collections::BTreeSet, num::NonZeroUsize};

use super::super::super::support;
use super::super::{Prototype, identities};
use super::{
    FRAME_US, GRID, Layers, LiveTissue, Motif, OBSERVATION_DELAY_US, OBSERVATION_WEIGHT,
    PAYLOAD_MARKER_US, PAYLOAD_SPACING_US, PREFIX_AT, PROBE_RELAY_AT, RELAY_EDGE_BASE, REPETITIONS,
    Reader, RecruitedLearnedRelay, RecruitmentMatch, RelayPolicy, Trace, exact, fail, shuffle,
    start_relay_tissue, tissue_without_prefix_routes,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::{NeuronId, Synapse, SynapseId},
    development::ConfirmedGrowthDomain,
    primitives::Weight,
};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 3] = ["cycle", "free_target_only", "third_unconfirmed"];
pub(super) const HOME: [usize; 3] = [0, 1, 2];
pub(super) const ROTATED: [usize; 3] = [1, 2, 0];
const EARLY_PAYLOAD_US: [u64; 2] = [120, 65];
pub(super) const THRESHOLD: NonZeroUsize = NonZeroUsize::new(3).unwrap();
pub(super) const MATURATION: usize = 6;
const METRICS: [&str; 8] = [
    "grounded_paths",
    "full_motifs",
    "premature_changes",
    "rotated",
    "restored",
    "fresh_contacts",
    "correct_recall",
    "retained_paths",
];

pub struct RecruitedRelayCycle;

#[derive(Clone, Copy, Serialize)]
pub(super) struct Family {
    pub(super) motif: Motif,
    pub(super) delay: u64,
}

impl Family {
    pub(super) fn exposure(self, source: usize, target: usize) -> [(u64, u64); 4] {
        let arrival = PREFIX_AT + self.delay;
        [
            (PREFIX_AT, self.motif.prefixes[source]),
            (
                arrival - EARLY_PAYLOAD_US[0],
                self.motif.payload[(target + 1) % 3],
            ),
            (
                arrival - EARLY_PAYLOAD_US[1],
                self.motif.payload[(target + 2) % 3],
            ),
            (arrival + PAYLOAD_MARKER_US, self.motif.payload[target]),
        ]
    }

    pub(super) fn probe(self, prefix: usize) -> [(u64, u64); 4] {
        [
            (PROBE_RELAY_AT - self.delay, self.motif.prefixes[prefix]),
            (PROBE_RELAY_AT, self.motif.payload[0]),
            (PROBE_RELAY_AT + PAYLOAD_SPACING_US, self.motif.payload[1]),
            (
                PROBE_RELAY_AT + 2 * PAYLOAD_SPACING_US,
                self.motif.payload[2],
            ),
        ]
    }
}

#[derive(Clone, Copy, Serialize)]
pub(super) struct Contact {
    pub(super) id: u64,
    target: u64,
    delay: u64,
    pub(super) weight: f32,
}

pub(super) type Routes = [Vec<Contact>; 3];

pub(super) fn routes(tissue: &LiveTissue, family: Family) -> Result<Routes> {
    let network = tissue.simulation.network();
    let mut result = Routes::default();
    for (prefix, outgoing) in result.iter_mut().enumerate() {
        let source = NeuronId(family.motif.prefixes[prefix]);
        *outgoing = network
            .outgoing_synapses(source)
            .map_err(fail)?
            .filter(|edge| {
                edge.is_plastic()
                    && edge.is_enabled()
                    && family.motif.relays.contains(&edge.post().0)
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

pub(super) fn assigned(routes: &Routes, family: Family, targets: [usize; 3]) -> bool {
    routes.iter().zip(targets).all(|(contacts, target)| {
        matches!(contacts.as_slice(), [edge]
            if edge.target == family.motif.relays[target] && edge.delay == family.delay)
    })
}

pub(super) fn same_ids(old: &Routes, new: &Routes) -> bool {
    old.iter().zip(new).all(|(previous, current)| {
        previous
            .iter()
            .map(|edge| edge.id)
            .eq(current.iter().map(|edge| edge.id))
    })
}

#[derive(Serialize)]
struct Window {
    input: Vec<(u64, u64)>,
    trace: Trace,
    routes: Routes,
}

#[derive(Serialize)]
struct Phase {
    windows: Vec<Window>,
    recall: [Trace; 3],
}

fn phase(
    tissue: &mut LiveTissue,
    family: Family,
    order: [usize; 3],
    targets: [usize; 3],
    incomplete: bool,
    rehearsal: [usize; 3],
) -> Result<Phase> {
    let mut windows = Vec::new();
    for (position, prefix) in order.into_iter().enumerate() {
        let presentation = family.exposure(prefix, targets[prefix]);
        for observation in 1..=THRESHOLD.get() {
            let input = if incomplete && position == 2 && observation == THRESHOLD.get() {
                &[][..]
            } else {
                &presentation
            };
            let (trace, _) = tissue.present(input, FRAME_US)?;
            windows.push(Window {
                input: input.to_vec(),
                trace,
                routes: routes(tissue, family)?,
            });
        }
    }
    for _ in 0..MATURATION {
        for (prefix, target) in rehearsal.into_iter().enumerate() {
            tissue.present(&family.exposure(prefix, target), FRAME_US)?;
        }
    }
    let recall = [
        tissue.present(&family.probe(0), FRAME_US)?.0,
        tissue.present(&family.probe(1), FRAME_US)?.0,
        tissue.present(&family.probe(2), FRAME_US)?.0,
    ];
    Ok(Phase { windows, recall })
}

pub(super) fn observed_path(
    reader: &Reader<'_>,
    family: Family,
    prefix: usize,
    target: usize,
) -> Result<Option<Prototype>> {
    let trace = reader.trace(&family.probe(prefix))?;
    let ([(_, hidden)], [(_, motor)]) = (trace.hidden.as_slice(), trace.motors.as_slice()) else {
        return Ok(None);
    };
    let relay = family.motif.relays[target];
    let expected_support = family
        .motif
        .payload
        .into_iter()
        .chain([relay])
        .collect::<BTreeSet<_>>();
    Ok((trace.settled
        && trace.relays == [(PROBE_RELAY_AT, relay)]
        && support(reader.network, *hidden) == expected_support
        && support(reader.network, *motor) == BTreeSet::from([*hidden]))
    .then_some(Prototype {
        hidden: *hidden,
        motor: *motor,
    }))
}

pub(super) fn count_fresh(old: &Routes, new: &Routes) -> usize {
    old.iter().zip(new).filter(|(previous, current)| {
        matches!((&previous[..], &current[..]), ([a], [b]) if a.id != b.id && b.weight == 0.0)
    }).count()
}

impl Scenario for RecruitedRelayCycle {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_relay_cycle"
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
        let mut settings = RecruitedLearnedRelay.snapshot(
            inputs,
            seed,
            &Intervention {
                name: "learned".into(),
            },
        );
        settings["protocol"] = json!("NERVA-Recruited-Relay-Cycle/1");
        settings["intervention"] = json!(arm.name);
        settings["context"] = json!({
            "motifs": inputs / 4, "training_minimum_sources": [4, 1],
            "training_match": ["continual_pool_cover", "continual_pool_cover"],
            "probe_match": "complete_pool_cover", "probe_learning_enabled": true,
            "payload_spacing_us": PAYLOAD_SPACING_US, "training_rounds": REPETITIONS,
            "first_payload_leads_us": EARLY_PAYLOAD_US, "prefix_at_us": PREFIX_AT,
            "cycle": ROTATED, "confirmations": THRESHOLD.get(), "maturation_rounds": MATURATION,
            "third_confirmation_omitted": arm.name == "third_unconfirmed",
            "rehearsal": if arm.name == "cycle" { "rotated_then_original" } else { "original" },
        });
        let config = settings["relay_learning"].as_object_mut().unwrap();
        for key in ["lesion", "probe_jitters_us", "live_mixture_repetitions"] {
            config.remove(key);
        }
        config.insert("observation_sources".into(), json!(HOME));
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
        let policy = match arm.name.as_str() {
            "cycle" | "third_unconfirmed" => RelayPolicy::Exchange(THRESHOLD),
            "free_target_only" => RelayPolicy::Exclusive(THRESHOLD),
            _ => return Err(error("unknown relay cycle intervention")),
        };
        let layers = Layers { inputs: *inputs };
        let (mut network, motifs, relays) = tissue_without_prefix_routes(layers, seed)?;
        let mut delays = GRID;
        shuffle(&mut delays, &mut (seed ^ 0x7234_EE14_9547_912F));
        let families = motifs
            .into_iter()
            .enumerate()
            .map(|(index, motif)| Family {
                motif,
                delay: delays[index % delays.len()],
            })
            .collect::<Vec<_>>();
        let mut domains = Vec::new();
        let weight = Weight::new(OBSERVATION_WEIGHT).map_err(fail)?;
        for (index, family) in families.iter().enumerate() {
            let observation_ids =
                HOME.map(|target| SynapseId(RELAY_EDGE_BASE + (3 * index + target) as u64));
            for (target, id) in observation_ids.into_iter().enumerate() {
                network
                    .add_synapse(
                        Synapse::new(
                            id,
                            NeuronId(family.motif.payload[target]),
                            NeuronId(family.motif.relays[target]),
                            weight,
                            OBSERVATION_DELAY_US,
                            false,
                        )
                        .map_err(fail)?,
                    )
                    .map_err(fail)?;
            }
            domains.push(ConfirmedGrowthDomain {
                sources: family
                    .motif
                    .prefixes
                    .into_iter()
                    .chain(family.motif.payload)
                    .map(NeuronId)
                    .collect(),
                observations: observation_ids.to_vec(),
            });
        }
        let anatomy = crate::fingerprint_debug(&network);
        let (mut tissue, mut pools) =
            start_relay_tissue(layers, seed, policy, network, relays, domains, 4)?;
        let mut training_order = (0..families.len())
            .flat_map(|i| HOME.map(|target| (i, target)))
            .collect::<Vec<_>>();
        shuffle(&mut training_order, &mut (seed ^ 0xE2B8_97CD_5447_2617));
        for _ in 0..REPETITIONS {
            for &(index, target) in &training_order {
                tissue.present(&families[index].exposure(target, target), FRAME_US)?;
            }
        }
        for pool in &mut pools {
            pool.match_rule = RecruitmentMatch::CompletePoolCover;
        }
        let measure = |tissue: &LiveTissue, family: Family| -> Result<_> {
            let reader = Reader {
                network: tissue.simulation.network(),
                pools: &pools,
                layers,
                relays: tissue.relays.clone(),
                at: tissue.frame,
            };
            Ok([
                observed_path(&reader, family, 0, 0)?,
                observed_path(&reader, family, 1, 1)?,
                observed_path(&reader, family, 2, 2)?,
            ])
        };
        let mut counts = [0; METRICS.len()];
        let mut details = Vec::new();
        let rotated = arm.name == "cycle";
        let forward_rehearsal = if rotated { ROTATED } else { HOME };
        let path_ids = |tissue: &LiveTissue, paths: [Option<Prototype>; 3]| {
            paths.map(|path| path.map(|path| identities(tissue.simulation.network(), path)))
        };
        let initial = families
            .iter()
            .map(|&family| {
                let paths = measure(&tissue, family)?;
                Ok((routes(&tissue, family)?, paths, path_ids(&tissue, paths)))
            })
            .collect::<Result<Vec<_>>>()?;
        let mut trials = Vec::new();
        for &family in &families {
            let forward = phase(
                &mut tissue,
                family,
                HOME,
                ROTATED,
                arm.name == "third_unconfirmed",
                forward_rehearsal,
            )?;
            let reverse = phase(&mut tissue, family, [2, 1, 0], HOME, false, HOME)?;
            trials.push([forward, reverse]);
        }
        for ((&family, (boot, baseline, original_paths)), [forward, reverse]) in
            families.iter().zip(initial).zip(trials)
        {
            let now = routes(&tissue, family)?;
            let final_paths = path_ids(&tissue, measure(&tissue, family)?);
            let turned = &forward.windows.last().unwrap().routes;
            let restored = &reverse.windows.last().unwrap().routes;
            let full = assigned(&boot, family, HOME)
                && assigned(&now, family, HOME)
                && [&forward, &reverse]
                    .into_iter()
                    .flat_map(|p| &p.windows)
                    .all(|window| {
                        assigned(&window.routes, family, HOME)
                            || assigned(&window.routes, family, ROTATED)
                    });
            let early = [(&forward, &boot), (&reverse, turned)]
                .into_iter()
                .map(|(phase, start)| {
                    let check = phase.windows.len() - usize::from(rotated);
                    phase.windows[..check]
                        .iter()
                        .filter(|window| !same_ids(start, &window.routes))
                        .count()
                })
                .sum::<usize>();
            let exact = [(&forward, forward_rehearsal), (&reverse, HOME)]
                .into_iter()
                .map(|(phase, targets)| {
                    phase
                        .recall
                        .iter()
                        .zip(targets)
                        .filter(|(trace, target)| {
                            trace.relays == [(PROBE_RELAY_AT, family.motif.relays[*target])]
                                && exact(trace, &baseline[*target..*target + 1])
                        })
                        .count()
                })
                .sum::<usize>();
            let did_rotate = assigned(turned, family, ROTATED);
            let values = [
                baseline.iter().flatten().count(),
                usize::from(full),
                early + usize::from(!same_ids(restored, &now)),
                usize::from(did_rotate),
                usize::from(did_rotate && assigned(restored, family, HOME)),
                count_fresh(&boot, turned) + count_fresh(turned, restored),
                exact,
                original_paths
                    .iter()
                    .zip(&final_paths)
                    .filter(|(old, new)| old.is_some() && old == new)
                    .count(),
            ];
            counts
                .iter_mut()
                .zip(values)
                .for_each(|(total, value)| *total += value);
            details.push(json!({
                "family": family, "boot": boot, "forward": forward, "reverse": reverse,
                "final_routes": now, "initial_paths": original_paths, "final_paths": final_paths,
            }));
        }
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(counts)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"anatomy": anatomy, "training_order": training_order, "motifs": details, "cells": 22 * families.len()}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let check = |arm: &str, factors: [usize; METRICS.len()]| {
            let mut rows = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            rows.peek().is_some()
                && rows.all(|row| {
                    row["details"]["motifs"].as_array().is_some_and(|motifs| {
                        METRICS.into_iter().zip(factors).all(|(key, factor)| {
                            row["metrics"][key].as_f64() == Some((motifs.len() * factor) as f64)
                        })
                    })
                })
        };
        let cycle = check("cycle", [3, 1, 0, 1, 1, 6, 6, 3]);
        let free_target_only = check("free_target_only", [3, 1, 0, 0, 0, 0, 6, 3]);
        let third_unconfirmed = check("third_unconfirmed", [3, 1, 0, 0, 0, 0, 6, 3]);
        let paired = records
            .iter()
            .filter(|row| row["job"]["intervention"] == "cycle")
            .all(|row| {
                ARMS[1..].iter().all(|arm| {
                    records.iter().any(|control| {
                        control["job"]["intervention"] == *arm
                            && control["job"]["seed"] == row["job"]["seed"]
                            && control["job"]["variant"] == row["job"]["variant"]
                            && control["details"]["anatomy"] == row["details"]["anatomy"]
                            && control["details"]["motifs"]
                                .as_array()
                                .zip(row["details"]["motifs"].as_array())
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
            "status": self.name(), "passed": cycle && free_target_only && third_unconfirmed && paired && replay,
            "cycle": cycle, "free_target_only": free_target_only, "third_unconfirmed": third_unconfirmed,
            "paired": paired, "replay_checked": replay,
        }))
    }
}
