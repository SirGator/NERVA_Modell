//! Recombination and acquisition in the same live simulation.

use std::{collections::BTreeMap, ops::Range};

use super::super::super::super::development::Development;
use super::{
    FRAME_US, JITTER_US, Layers, Motif, Network, Prototype, REPETITIONS, Reader, RecruitmentMatch,
    RecruitmentPool, Trace, arrivals, fail, prototype, sensory_tissue, shuffle, start_tissue,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::{NeuronId, Polarity, SimTime},
    learning::PairStdp,
    runtime::{ObservationEvent, Simulation},
};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 3] = ["continual", "frozen", "legacy"];
const METRICS: [&str; 10] = [
    "initial_paths",
    "acquired_paths",
    "retained_paths",
    "a_probes",
    "a_exact",
    "b_post_exact",
    "b_pre_silent",
    "prefix_only_fired",
    "competing_post_exact",
    "formed_during",
];
const ONLINE_FRAME_US: u64 = 100_000;
const BEFORE_ROUNDS: usize = 2;
const ACQUISITION_ROUNDS: usize = 10;
const AFTER_ROUNDS: usize = 3;

mod learned_relay;
mod saturated;
pub use learned_relay::{
    RecruitedConflictingFeedback, RecruitedExclusiveRelay, RecruitedLearnedRelay,
    RecruitedRelayCycle, RecruitedRelayExchange, RecruitedRelayFeedback, RecruitedSharedSlotCycle,
};
pub use saturated::RecruitedSaturatedRecombination;

pub struct RecruitedContinualRecombination;

#[derive(Clone, Copy, Serialize)]
#[serde(rename_all = "snake_case")]
enum Kind {
    JointA,
    JointB,
    PrefixOnly,
    CompetingPrefixes,
    NewPart,
}

#[derive(Serialize)]
struct Observation {
    kind: Kind,
    motif: usize,
    frame: u64,
    inputs: Vec<(u64, u64)>,
    trace: Trace,
    exact: bool,
    weight_changes: Vec<u64>,
}

struct LiveTissue {
    simulation: Simulation<PairStdp>,
    growth: Development,
    layers: Layers,
    relays: Range<u64>,
    frame: u64,
}

impl LiveTissue {
    fn present(&mut self, input: &[(u64, u64)], interval: u64) -> Result<(Trace, Vec<u64>)> {
        let start = self.frame;
        for &(offset, cell) in input {
            self.simulation
                .schedule_external_input(SimTime(start + offset), NeuronId(cell), 1.1)
                .map_err(fail)?;
        }
        self.frame += interval;
        self.growth
            .advance(&mut self.simulation, SimTime(self.frame))?;
        let settled = !self.simulation.has_pending_non_homeostasis_events();
        let log = self.simulation.drain_event_log();
        let trace = Trace::from_events(log.events(), self.layers, &self.relays, start, settled);
        let changes = log
            .events()
            .iter()
            .filter_map(|event| match event {
                ObservationEvent::WeightChanged { synapse_id, .. } => Some(synapse_id.0),
                _ => None,
            })
            .collect();
        Ok((trace, changes))
    }

    fn external_readout(
        &self,
        motifs: &[Motif],
        pools: &[RecruitmentPool],
    ) -> Result<Vec<[Option<Prototype>; 4]>> {
        let network = self.simulation.network();
        let reader = Reader {
            network,
            pools,
            layers: self.layers,
            relays: self.relays.clone(),
            at: self.frame,
        };
        let mut paths = Vec::new();
        for motif in motifs {
            let mut observed = [None; 4];
            for (index, episode) in motif.episodes().into_iter().enumerate() {
                let input = arrivals(&[episode.prefix], &episode.payload, 0);
                observed[index] = prototype(network, episode, &reader.trace(&input)?);
            }
            paths.push(observed);
        }
        Ok(paths)
    }
}

fn identities(network: &Network, path: Prototype) -> (u64, u64, Vec<(u64, u64, u64)>) {
    let mut support = [path.hidden, path.motor]
        .into_iter()
        .flat_map(|cell| network.incoming_synapse_ids(NeuronId(cell)).iter())
        .filter_map(|&id| network.synapse(id))
        .filter(|edge| {
            edge.is_enabled()
                && edge.weight().get() > 0.0
                && network
                    .neuron(edge.pre())
                    .is_some_and(|cell| cell.polarity() == Polarity::Excitatory)
        })
        .map(|edge| (edge.id().0, edge.pre().0, edge.post().0))
        .collect::<Vec<_>>();
    support.sort_unstable();
    (path.hidden, path.motor, support)
}

fn exact(trace: &Trace, desired: &[Option<Prototype>]) -> bool {
    let Some(paths) = desired.iter().copied().collect::<Option<Vec<_>>>() else {
        return false;
    };
    let ids = |spikes: &[(u64, u64)]| {
        let mut cells = spikes.iter().map(|&(_, cell)| cell).collect::<Vec<_>>();
        cells.sort_unstable();
        cells
    };
    let mut hidden = paths.iter().map(|path| path.hidden).collect::<Vec<_>>();
    let mut motors = paths.iter().map(|path| path.motor).collect::<Vec<_>>();
    hidden.sort_unstable();
    motors.sort_unstable();
    trace.settled && ids(&trace.hidden) == hidden && ids(&trace.motors) == motors
}

fn observe(
    tissue: &mut LiveTissue,
    kind: Kind,
    motif: usize,
    mut inputs: Vec<(u64, u64)>,
    desired: &[Option<Prototype>],
) -> Result<Observation> {
    let frame = tissue.frame;
    inputs.sort_unstable();
    let (trace, weight_changes) = tissue.present(&inputs, ONLINE_FRAME_US)?;
    Ok(Observation {
        kind,
        motif,
        frame,
        exact: exact(&trace, desired),
        trace,
        inputs,
        weight_changes,
    })
}

impl Scenario for RecruitedContinualRecombination {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_continual_recombination"
    }

    fn default_config(&self) -> u64 {
        4
    }

    fn set_parameter(&self, inputs: &mut u64, key: &str, value: &Value) -> Result<()> {
        super::RecruitedContextualRecombination.set_parameter(inputs, key, value)
    }

    fn validate(&self, inputs: &u64) -> Result<()> {
        super::RecruitedContextualRecombination.validate(inputs)
    }

    fn snapshot(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = super::RecruitedContextualRecombination.snapshot(inputs, seed, arm);
        snapshot["protocol"] = json!("NERVA-Recruited-Continual-Recombination/1");
        let context = snapshot["context"].as_object_mut().unwrap();
        for key in [
            "held_out",
            "probe_match",
            "probe_remove_relay_afferents",
            "probe_learning_enabled",
        ] {
            context.remove(key);
        }
        let legacy = arm.name == "legacy";
        context.insert(
            "training_match".into(),
            if legacy {
                json!(["established_pool_covered", "overlap"])
            } else {
                json!(["continual_pool_cover", "continual_pool_cover"])
            },
        );
        snapshot["online"] = json!({
            "frame_us":ONLINE_FRAME_US, "phases_rounds":[BEFORE_ROUNDS,ACQUISITION_ROUNDS,AFTER_ROUNDS],
            "first_patterns":[0,1,2], "delayed_pattern":3,
            "learning_enabled_after_warmup":arm.name != "frozen",
            "formation": if legacy { "immediate_from_recent_spikes" } else { "closed_window_vacancy_only" },
            "frozen_checkpoint_probes":true,
        });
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
        if !ARMS.contains(&arm.name.as_str()) {
            return Err(error("unknown continual recombination intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (network, motifs, relays) = sensory_tissue(layers, seed)?;
        let relay_sources = relays.clone().map(NeuronId).collect::<Vec<_>>();
        let (simulation, mut pools, growth) = start_tissue(
            layers,
            seed,
            super::ESTABLISHED_ARM,
            network,
            &relay_sources,
            |rule, pools| {
                pools[0].minimum_sources = 3;
                pools[0].match_rule = RecruitmentMatch::EstablishedPoolCovered;
                if arm.name != "legacy" {
                    for pool in pools {
                        pool.match_rule = RecruitmentMatch::ContinualPoolCover;
                    }
                }
                Ok(rule)
            },
        )?;
        let mut tissue = LiveTissue {
            simulation,
            growth,
            layers,
            relays,
            frame: 0,
        };
        let mut order = (0..motifs.len())
            .flat_map(|index| (0..3).map(move |part| (index, part)))
            .collect::<Vec<_>>();
        shuffle(&mut order, &mut (seed ^ 0x2343_743A_E28A_176B));
        for repetition in 0..REPETITIONS {
            for &(index, part) in &order {
                let episode = motifs[index].episodes()[part];
                let mut payload = episode.payload;
                if repetition % 2 == 1 {
                    payload.reverse();
                }
                tissue.present(&arrivals(&[episode.prefix], &payload, 0), FRAME_US)?;
            }
        }
        for pool in &mut pools {
            pool.match_rule = RecruitmentMatch::CompletePoolCover;
        }
        let before = tissue.external_readout(&motifs, &pools)?;
        let start_network = tissue.simulation.network();
        let initial_ids = before
            .iter()
            .map(|paths| paths.map(|path| path.map(|path| identities(start_network, path))))
            .collect::<Vec<_>>();
        let fingerprint = crate::fingerprint_debug(start_network);
        let start_topology = tissue.growth.topology_counts();
        if arm.name == "frozen" {
            tissue.simulation.freeze_learning();
        }

        let mut prior = Vec::new();
        for round in 0..BEFORE_ROUNDS {
            for (index, motif) in motifs.iter().enumerate() {
                let paths = &before[index];
                let payload = motif.payload;
                prior.push(observe(
                    &mut tissue,
                    Kind::JointA,
                    index,
                    arrivals(&[motif.prefixes[0]], &payload, JITTER_US[round]),
                    &paths[..2],
                )?);
                prior.push(observe(
                    &mut tissue,
                    Kind::JointB,
                    index,
                    arrivals(&[motif.prefixes[1]], &payload, JITTER_US[round]),
                    &[],
                )?);
                prior.push(observe(
                    &mut tissue,
                    Kind::PrefixOnly,
                    index,
                    arrivals(&[motif.prefixes[round % 2]], &[], 0),
                    &[],
                )?);
            }
        }
        let before_new_topology = tissue.growth.topology_counts();

        let mut acquisition = Vec::new();
        for round in 0..ACQUISITION_ROUNDS {
            for (index, motif) in motifs.iter().enumerate() {
                let paths = &before[index];
                let episode = motif.episodes()[3];
                let mut payload = episode.payload;
                if round % 2 == 1 {
                    payload.reverse();
                }
                let (trace, changes) =
                    tissue.present(&arrivals(&[episode.prefix], &payload, 0), ONLINE_FRAME_US)?;
                acquisition.push(Observation {
                    kind: Kind::NewPart,
                    motif: index,
                    frame: tissue.frame - ONLINE_FRAME_US,
                    inputs: arrivals(&[episode.prefix], &payload, 0),
                    trace,
                    exact: false,
                    weight_changes: changes,
                });
                acquisition.push(observe(
                    &mut tissue,
                    Kind::JointA,
                    index,
                    arrivals(&[motif.prefixes[0]], &motif.payload, JITTER_US[round % 3]),
                    &paths[..2],
                )?);
                acquisition.push(observe(
                    &mut tissue,
                    Kind::PrefixOnly,
                    index,
                    arrivals(&[motif.prefixes[round % 2]], &[], 0),
                    &[],
                )?);
            }
        }
        let after = tissue.external_readout(&motifs, &pools)?;
        let after_new_topology = tissue.growth.topology_counts();
        let mut subsequent = Vec::new();
        for (round, &jitter) in JITTER_US.iter().enumerate().take(AFTER_ROUNDS) {
            for (index, motif) in motifs.iter().enumerate() {
                let mut payload = motif.payload;
                if round % 2 == 1 {
                    payload.reverse();
                }
                let earlier = &before[index];
                let paths = &after[index];
                let (b, combined) = if arm.name == "frozen" {
                    (&[][..], [earlier[0], earlier[2]].to_vec())
                } else {
                    (&paths[2..], Vec::new())
                };
                subsequent.push(observe(
                    &mut tissue,
                    Kind::JointA,
                    index,
                    arrivals(&[motif.prefixes[0]], &payload, jitter),
                    &earlier[..2],
                )?);
                subsequent.push(observe(
                    &mut tissue,
                    Kind::JointB,
                    index,
                    arrivals(&[motif.prefixes[1]], &payload, jitter),
                    b,
                )?);
                subsequent.push(observe(
                    &mut tissue,
                    Kind::CompetingPrefixes,
                    index,
                    arrivals(&motif.prefixes[..2], &payload, jitter),
                    &combined,
                )?);
                subsequent.push(observe(
                    &mut tissue,
                    Kind::PrefixOnly,
                    index,
                    arrivals(&[motif.prefixes[round % 2]], &[], 0),
                    &[],
                )?);
            }
        }
        let final_paths = tissue.external_readout(&motifs, &pools)?;
        let final_network = tissue.simulation.network();
        let final_ids = final_paths
            .iter()
            .map(|paths| paths.map(|path| path.map(|path| identities(final_network, path))))
            .collect::<Vec<_>>();
        let final_topology = tissue.growth.topology_counts();
        let retained = initial_ids
            .iter()
            .zip(&final_ids)
            .map(|(before, after)| {
                (0..3)
                    .filter(|&part| before[part].is_some() && before[part] == after[part])
                    .count()
            })
            .sum::<usize>();
        let acquired = before
            .iter()
            .zip(after.iter().zip(&final_paths))
            .filter(|(old, (new, end))| {
                old[3].is_none()
                    && new[3].is_some()
                    && new[3].zip(end[3]).is_some_and(|(new, end)| {
                        new.hidden == end.hidden && new.motor == end.motor
                    })
            })
            .count();
        let count = |sets: &[&[Observation]], predicate: fn(&Observation) -> bool| {
            sets.iter()
                .flat_map(|set| set.iter())
                .filter(|row| predicate(row))
                .count() as f64
        };
        let phases: &[&[Observation]] = &[&prior, &acquisition, &subsequent];
        Ok(TrialMetrics {
            values: BTreeMap::from([
                (
                    "initial_paths".into(),
                    before
                        .iter()
                        .flatten()
                        .filter(|path| path.is_some())
                        .count() as f64,
                ),
                ("acquired_paths".into(), acquired as f64),
                ("retained_paths".into(), retained as f64),
                (
                    "a_probes".into(),
                    count(phases, |row| matches!(row.kind, Kind::JointA)),
                ),
                (
                    "a_exact".into(),
                    count(phases, |row| matches!(row.kind, Kind::JointA) && row.exact),
                ),
                (
                    "b_post_exact".into(),
                    count(&[&subsequent], |row| {
                        matches!(row.kind, Kind::JointB) && row.exact
                    }),
                ),
                (
                    "b_pre_silent".into(),
                    count(&[&prior], |row| {
                        matches!(row.kind, Kind::JointB) && row.exact
                    }),
                ),
                (
                    "prefix_only_fired".into(),
                    count(phases, |row| {
                        matches!(row.kind, Kind::PrefixOnly) && !row.trace.motors.is_empty()
                    }),
                ),
                (
                    "competing_post_exact".into(),
                    count(&[&subsequent], |row| {
                        matches!(row.kind, Kind::CompetingPrefixes) && row.exact
                    }),
                ),
                (
                    "formed_during".into(),
                    (final_topology[0] - start_topology[0]) as f64,
                ),
            ]),
            details: json!({
                "motifs":motifs, "order":order, "physical_cells":22 * motifs.len(), "simulated_time_us":tissue.frame,
                "before":before, "after_acquisition":after, "final_paths":final_paths,
                "initial_ids":initial_ids, "final_ids":final_ids, "training_state_fingerprint":fingerprint,
                "topology":[start_topology,before_new_topology,after_new_topology,final_topology],
                "prior":prior, "acquisition":acquisition, "subsequent":subsequent,
            }),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, verify: fn(&Value, &Value, usize) -> bool| {
            let mut selected = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            selected.peek().is_some()
                && selected.all(|row| {
                    row["details"]["motifs"]
                        .as_array()
                        .is_some_and(|m| verify(&row["metrics"], &row["details"], m.len()))
                })
        };
        fn check_common(m: &Value, d: &Value, count: usize) -> bool {
            let number = |name| m[name].as_f64();
            number("initial_paths") == Some((3 * count) as f64)
                && number("retained_paths") == Some((3 * count) as f64)
                && m["a_exact"] == m["a_probes"]
                && number("b_pre_silent") == Some((BEFORE_ROUNDS * count) as f64)
                && number("b_post_exact") == Some((AFTER_ROUNDS * count) as f64)
                && number("competing_post_exact") == Some((AFTER_ROUNDS * count) as f64)
                && number("prefix_only_fired") == Some(0.0)
                && d["topology"][0] == d["topology"][1]
                && d["topology"][2] == d["topology"][3]
                && d["topology"][0][2] == d["topology"][3][2]
        }
        let continual = all("continual", |m, d, count| {
            let changes = d["acquisition"].as_array().is_some_and(|rows| {
                (0..count).all(|motif| {
                    let changed = rows
                        .iter()
                        .filter(|row| row["kind"] == "new_part" && row["motif"] == motif)
                        .filter_map(|row| row["weight_changes"].as_array())
                        .flatten()
                        .filter_map(Value::as_u64)
                        .collect::<std::collections::BTreeSet<_>>();
                    d["final_ids"][motif][3][2].as_array().is_some_and(|edges| {
                        edges.len() == 4
                            && edges.iter().all(|edge| {
                                edge[0].as_u64().is_some_and(|id| changed.contains(&id))
                            })
                    })
                })
            });
            check_common(m, d, count)
                && changes
                && m["acquired_paths"].as_f64() == Some(count as f64)
                && m["formed_during"].as_f64() == Some((4 * count) as f64)
        });
        let frozen = all("frozen", |m, d, count| {
            check_common(m, d, count)
                && m["acquired_paths"].as_f64() == Some(0.0)
                && m["formed_during"].as_f64() == Some(0.0)
        });
        let legacy = all("legacy", |m, _, _| {
            m["a_exact"].as_f64() == Some(0.0)
                && m["prefix_only_fired"]
                    .as_f64()
                    .is_some_and(|count| count > 0.0)
        });
        let matched = records
            .iter()
            .filter(|row| row["job"]["intervention"] == "frozen")
            .all(|row| {
                records.iter().any(|other| {
                    other["job"]["intervention"] == "continual"
                        && row["job"]["seed"] == other["job"]["seed"]
                        && row["job"]["variant"] == other["job"]["variant"]
                        && row["details"]["training_state_fingerprint"]
                            == other["details"]["training_state_fingerprint"]
                })
            });
        Ok(json!({
            "status":self.name(), "passed":replay && continual && frozen && legacy && matched,
            "replay_checked":replay, "live_acquisition_and_recombination":continual,
            "frozen_acquisition_control":frozen, "legacy_control":legacy, "matched_training":matched,
        }))
    }
}
