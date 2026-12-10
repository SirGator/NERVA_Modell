//! Native assembly selection for the same payload after different sensory prefixes.

use std::{
    collections::{BTreeMap, BTreeSet},
    ops::Range,
};

use super::super::super::{
    FRAME_US, Network, REPETITIONS, RecruitmentPool, SETTLE_US, cells,
    development::{StructuralRecruitment, start_tissue},
    fail, recruited_cell, run_probe_inputs,
};
use super::overlapping::support;
use super::{
    ESTABLISHED_ARM, Layers, ProbeTiming, RecruitmentMatch, ScaledRecruitment, WINDOW_US, shuffle,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::{NeuronId, NeuronRole, SimTime, Synapse, SynapseId},
    primitives::Weight,
    runtime::ObservationEvent,
};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 3] = ["complete", "partial", "blocked_relay"];
const METRICS: [&str; 9] = [
    "learned_patterns",
    "joint_probes",
    "joint_exact",
    "invalid_probes",
    "invalid_silent",
    "prefix_only_probes",
    "prefix_only_fired",
    "relay_probes",
    "relay_exact",
];
const PREFIX_AT_US: u64 = 1_500;
const RELAY_DELAY_US: u64 = 3_650;
const PAYLOAD_AT_US: u64 = PREFIX_AT_US + RELAY_DELAY_US;
const PAYLOAD_SPACING_US: u64 = 37;
const JITTER_US: [i64; 3] = [-65, 0, 65];
const MISTIMED_US: i64 = 1_200;
const RELAY_EDGE_BASE: u64 = 1 << 32;
const PARTS: [(usize, [usize; 2]); 4] = [(0, [0, 1]), (0, [1, 2]), (1, [1, 2]), (1, [0, 2])];

mod continual;
pub use continual::{
    RecruitedConflictingFeedback, RecruitedContinualRecombination, RecruitedExclusiveRelay,
    RecruitedLearnedRelay, RecruitedRelayCycle, RecruitedRelayExchange, RecruitedRelayFeedback,
    RecruitedSaturatedRecombination, RecruitedSharedSlotCycle,
};

pub struct RecruitedContextualRecombination;

#[derive(Clone, Copy, Serialize)]
struct Motif {
    payload: [u64; 3],
    prefixes: [u64; 3],
    relays: [u64; 3],
}

#[derive(Clone, Copy, Serialize)]
struct Episode {
    prefix: u64,
    relay: u64,
    payload: [u64; 2],
}

impl Motif {
    fn episodes(self) -> [Episode; 4] {
        PARTS.map(|(context, pair)| Episode {
            prefix: self.prefixes[context],
            relay: self.relays[context],
            payload: pair.map(|index| self.payload[index]),
        })
    }
}

fn arrivals(prefixes: &[u64], payload: &[u64], jitter: i64) -> Vec<(u64, u64)> {
    let prefix_at = PREFIX_AT_US.saturating_add_signed(jitter);
    prefixes
        .iter()
        .map(|&id| (prefix_at, id))
        .chain(
            payload
                .iter()
                .enumerate()
                .map(|(index, &id)| (PAYLOAD_AT_US + index as u64 * PAYLOAD_SPACING_US, id)),
        )
        .collect()
}

#[derive(Serialize)]
struct Trace {
    sensory: Vec<(u64, u64)>,
    relays: Vec<(u64, u64)>,
    hidden: Vec<(u64, u64)>,
    motors: Vec<(u64, u64)>,
    settled: bool,
}

struct Reader<'a> {
    network: &'a Network,
    pools: &'a [RecruitmentPool],
    layers: Layers,
    relays: Range<u64>,
    at: u64,
}

impl Reader<'_> {
    fn trace(&self, input: &[(u64, u64)]) -> Result<Trace> {
        let timing = ProbeTiming {
            pools: self.pools,
            window_us: WINDOW_US,
            mixed_offset_us: PAYLOAD_SPACING_US,
        };
        let simulation = run_probe_inputs(
            self.network,
            &timing,
            self.at,
            input.iter().copied(),
            SETTLE_US,
        )?;
        Ok(Trace::from_events(
            simulation.event_log(),
            self.layers,
            &self.relays,
            self.at,
            !simulation.has_pending_non_homeostasis_events(),
        ))
    }
}

impl Trace {
    fn from_events(
        events: &[ObservationEvent],
        layers: Layers,
        relays: &Range<u64>,
        at: u64,
        settled: bool,
    ) -> Self {
        let mut trace = Trace {
            sensory: Vec::new(),
            relays: Vec::new(),
            hidden: Vec::new(),
            motors: Vec::new(),
            settled,
        };
        for event in events {
            if let ObservationEvent::SpikeEmitted(spike) = event {
                let id = spike.neuron_id.0;
                let group = if layers.processing().contains(&id) {
                    &mut trace.hidden
                } else if layers.motor().contains(&id) {
                    &mut trace.motors
                } else if relays.contains(&id) {
                    &mut trace.relays
                } else {
                    &mut trace.sensory
                };
                group.push((spike.time.0 - at, id));
            }
        }
        trace
    }
}

#[derive(Clone, Copy, Serialize)]
struct Prototype {
    hidden: u64,
    motor: u64,
}

fn prototype(network: &Network, episode: Episode, trace: &Trace) -> Option<Prototype> {
    prototype_at(network, episode, trace, PAYLOAD_AT_US)
}

fn prototype_at(
    network: &Network,
    episode: Episode,
    trace: &Trace,
    relay_at: u64,
) -> Option<Prototype> {
    let ([(_, hidden)], [(_, motor)]) = (trace.hidden.as_slice(), trace.motors.as_slice()) else {
        return None;
    };
    (trace.settled
        && trace.relays == [(relay_at, episode.relay)]
        && support(network, *hidden)
            == BTreeSet::from([episode.relay, episode.payload[0], episode.payload[1]])
        && support(network, *motor) == BTreeSet::from([*hidden]))
    .then_some(Prototype {
        hidden: *hidden,
        motor: *motor,
    })
}

#[derive(Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Kind {
    Joint,
    NoPrefix,
    CompetingPrefixes,
    UnseenPrefix,
    PrefixOnly,
    Mistimed,
}

#[derive(Serialize)]
struct Query {
    kind: Kind,
    input: Vec<(u64, u64)>,
    expected_relays: Vec<(u64, u64)>,
    expected_motors: Option<Vec<u64>>,
    relay_exact: bool,
    exact: bool,
    trace: Trace,
}

fn queries(
    motif: Motif,
    reader: &Reader<'_>,
    prototypes: &[Option<Prototype>],
    blocked: bool,
) -> Result<Vec<Query>> {
    let mut result = Vec::new();
    let mut measure = |kind, contexts: &[usize], payload: &[u64], jitter, desired: &[usize]| {
        let prefixes = contexts
            .iter()
            .map(|&index| motif.prefixes[index])
            .collect::<Vec<_>>();
        let mut input = arrivals(&prefixes, payload, jitter);
        input.sort_unstable();
        let trace = reader.trace(&input)?;
        let mut expected_relays = Vec::new();
        if !blocked {
            expected_relays.extend(contexts.iter().map(|&index| {
                (
                    PAYLOAD_AT_US.saturating_add_signed(jitter),
                    motif.relays[index],
                )
            }));
            expected_relays.sort_unstable();
        }
        let mut relays = trace.relays.clone();
        relays.sort_unstable();
        let mut sensory = trace.sensory.clone();
        sensory.sort_unstable();
        let relay_exact = trace.settled && sensory == input && relays == expected_relays;
        let expected = desired
            .iter()
            .map(|&index| prototypes[index])
            .collect::<Option<Vec<_>>>();
        let exact = expected.as_ref().is_some_and(|paths| {
            let ids =
                |spikes: &[(u64, u64)]| spikes.iter().map(|&(_, id)| id).collect::<BTreeSet<_>>();
            trace.hidden.len() == paths.len()
                && trace.motors.len() == paths.len()
                && ids(&trace.hidden) == paths.iter().map(|path| path.hidden).collect()
                && ids(&trace.motors) == paths.iter().map(|path| path.motor).collect()
        });
        result.push(Query {
            kind,
            input,
            expected_relays,
            expected_motors: expected
                .map(|paths| paths.into_iter().map(|path| path.motor).collect()),
            relay_exact,
            exact,
            trace,
        });
        Ok::<(), crate::ExperimentError>(())
    };
    let mut reverse = motif.payload;
    reverse.reverse();
    for payload in [motif.payload, reverse] {
        for jitter in JITTER_US {
            for (context, expected) in [(0, &[0, 1][..]), (1, &[2, 3][..])] {
                measure(Kind::Joint, &[context], &payload, jitter, expected)?;
            }
        }
        for (kind, contexts) in [
            (Kind::NoPrefix, &[][..]),
            (Kind::CompetingPrefixes, &[0, 1][..]),
            (Kind::UnseenPrefix, &[2][..]),
        ] {
            measure(kind, contexts, &payload, 0, &[])?;
        }
    }
    for context in 0..2 {
        measure(Kind::PrefixOnly, &[context], &[], 0, &[])?;
        for jitter in [-MISTIMED_US, MISTIMED_US] {
            measure(Kind::Mistimed, &[context], &motif.payload, jitter, &[])?;
        }
    }
    Ok(result)
}

fn sensory_tissue(layers: Layers, seed: u64) -> Result<(Network, Vec<Motif>, Range<u64>)> {
    let inputs = layers.inputs;
    let motif_count = inputs / 4;
    let prefix_base = 4 * inputs;
    let relay_base = prefix_base + 3 * motif_count;
    let relays = relay_base..relay_base + 3 * motif_count;
    let mut sensory = (0..inputs).collect::<Vec<_>>();
    shuffle(&mut sensory, &mut (seed ^ 0xD159_33FF_82B4_2881));
    let motifs = sensory
        .chunks_exact(4)
        .enumerate()
        .map(|(index, payload)| {
            let offset = 3 * index as u64;
            Motif {
                payload: [payload[0], payload[1], payload[2]],
                prefixes: [0, 1, 2].map(|index| prefix_base + offset + index),
                relays: [0, 1, 2].map(|index| relay_base + offset + index),
            }
        })
        .collect::<Vec<_>>();
    let mut network = cells(layers)?;
    let fixed_weight = Weight::new(1.1).map_err(fail)?;
    for (offset, relay) in relays.clone().enumerate() {
        let prefix = prefix_base + offset as u64;
        network
            .add_neuron(recruited_cell(prefix, NeuronRole::Sensory)?)
            .map_err(fail)?;
        network
            .add_neuron(recruited_cell(relay, NeuronRole::Processing)?)
            .map_err(fail)?;
        network
            .add_synapse(
                Synapse::new(
                    SynapseId(RELAY_EDGE_BASE + offset as u64),
                    NeuronId(prefix),
                    NeuronId(relay),
                    fixed_weight,
                    RELAY_DELAY_US,
                    false,
                )
                .map_err(fail)?,
            )
            .map_err(fail)?;
    }
    Ok((network, motifs, relays))
}

impl Scenario for RecruitedContextualRecombination {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_contextual_recombination"
    }

    fn default_config(&self) -> u64 {
        4
    }

    fn set_parameter(&self, config: &mut u64, key: &str, value: &Value) -> Result<()> {
        ScaledRecruitment.set_parameter(config, key, value)
    }

    fn validate(&self, inputs: &u64) -> Result<()> {
        if !(4..=64).contains(inputs) || !inputs.is_multiple_of(4) {
            return Err(error(
                "contextual recombination requires 4..=64 payload cells in groups of four",
            ));
        }
        Ok(())
    }

    fn snapshot(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = StructuralRecruitment.snapshot(
            &(),
            seed,
            &Intervention {
                name: ESTABLISHED_ARM.into(),
            },
        );
        snapshot["protocol"] = json!("NERVA-Recruited-Contextual-Recombination/1");
        let settings = snapshot.as_object_mut().unwrap();
        for key in [
            "pairs",
            "pool_priorities",
            "training_offsets_us",
            "mixed_probe_offset_us",
        ] {
            settings.remove(key);
        }
        snapshot["development"]
            .as_object_mut()
            .unwrap()
            .remove("retention_gap_us");
        let motif_count = inputs / 4;
        snapshot["intervention"] = json!(arm.name);
        snapshot["initialization"] = json!("fixed_sensory_relays_and_empty_plastic_synapse_table");
        snapshot["sizes"] = json!([
            inputs + 3 * motif_count,
            2 * inputs + 3 * motif_count,
            inputs
        ]);
        snapshot["context"] = json!({
            "motifs":motif_count, "training_parts":PARTS, "training_minimum_sources":[3,1],
            "training_match":["established_pool_covered","overlap"], "prefix_at_us":PREFIX_AT_US,
            "relay_delay_us":RELAY_DELAY_US, "payload_spacing_us":PAYLOAD_SPACING_US,
            "probe_prefix_jitter_us":JITTER_US,"probe_mistiming_us":MISTIMED_US,
            "held_out":"all_joint_payloads_and_unseen_prefix", "relay_weight":1.1,
            "probe_match":if arm.name == "partial" { "unique_pool_cover" } else { "complete_pool_cover" },
            "probe_remove_relay_afferents":arm.name == "blocked_relay", "probe_learning_enabled":false,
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
            return Err(error("unknown contextual recombination intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let motif_count = inputs / 4;
        let (network, motifs, relays) = sensory_tissue(layers, seed)?;
        let relay_sources = relays.clone().map(NeuronId).collect::<Vec<_>>();
        let (mut simulation, mut pools, mut development) = start_tissue(
            layers,
            seed,
            ESTABLISHED_ARM,
            network,
            &relay_sources,
            |rule, pools| {
                pools[0].minimum_sources = 3;
                pools[0].match_rule = RecruitmentMatch::EstablishedPoolCovered;
                Ok(rule)
            },
        )?;
        let episodes = motifs
            .iter()
            .flat_map(|motif| motif.episodes())
            .collect::<Vec<_>>();
        let mut order = (0..episodes.len()).collect::<Vec<_>>();
        shuffle(&mut order, &mut (seed ^ 0xEC13_1DA7_48BE_CEF1));
        let mut frame = 0;
        for repetition in 0..REPETITIONS {
            for &index in &order {
                let episode = episodes[index];
                let mut payload = episode.payload;
                if repetition % 2 == 1 {
                    payload.reverse();
                }
                for (offset, cell) in arrivals(&[episode.prefix], &payload, 0) {
                    simulation
                        .schedule_external_input(SimTime(frame + offset), NeuronId(cell), 1.1)
                        .map_err(fail)?;
                }
                frame += FRAME_US;
                development.advance(&mut simulation, SimTime(frame))?;
            }
        }
        let network = simulation.network();
        for pool in &mut pools {
            pool.match_rule = RecruitmentMatch::CompletePoolCover;
        }
        let reader = Reader {
            network,
            pools: &pools,
            layers,
            relays: relays.clone(),
            at: frame,
        };
        let mut prototypes = Vec::new();
        let mut individual = Vec::new();
        for episode in &episodes {
            let input = arrivals(&[episode.prefix], &episode.payload, 0);
            let trace = reader.trace(&input)?;
            prototypes.push(prototype(network, *episode, &trace));
            individual.push(trace);
        }
        let learned = prototypes.iter().filter(|path| path.is_some()).count();
        let unique_counts = [
            |path: &Prototype| path.hidden,
            |path: &Prototype| path.motor,
        ]
        .map(|cell| {
            prototypes
                .iter()
                .flatten()
                .map(cell)
                .collect::<BTreeSet<_>>()
                .len()
        });
        let native_support_counts = [layers.processing(), layers.motor()].map(|cells| {
            cells
                .filter(|&cell| !support(network, cell).is_empty())
                .count()
        });
        let mut probe_network = network.clone();
        let blocked = arm.name == "blocked_relay";
        if blocked {
            for offset in 0..3 * motif_count {
                probe_network
                    .remove_synapse(SynapseId(RELAY_EDGE_BASE + offset))
                    .map_err(fail)?;
            }
        }
        if arm.name == "partial" {
            for pool in &mut pools {
                pool.match_rule = RecruitmentMatch::UniquePoolCover;
            }
        }
        let reader = Reader {
            network: &probe_network,
            pools: &pools,
            layers,
            relays,
            at: frame,
        };
        let mut observations = Vec::new();
        for (index, motif) in motifs.iter().enumerate() {
            observations.extend(queries(
                *motif,
                &reader,
                &prototypes[4 * index..4 * index + 4],
                blocked,
            )?);
        }
        let count = |predicate: fn(&Query) -> bool| {
            observations.iter().filter(|query| predicate(query)).count() as f64
        };
        Ok(TrialMetrics {
            values: BTreeMap::from([
                ("learned_patterns".into(), learned as f64),
                ("joint_probes".into(), count(|q| q.kind == Kind::Joint)),
                (
                    "joint_exact".into(),
                    count(|q| q.kind == Kind::Joint && q.exact),
                ),
                ("invalid_probes".into(), count(|q| q.kind != Kind::Joint)),
                (
                    "invalid_silent".into(),
                    count(|q| q.kind != Kind::Joint && q.exact),
                ),
                (
                    "prefix_only_probes".into(),
                    count(|q| q.kind == Kind::PrefixOnly),
                ),
                (
                    "prefix_only_fired".into(),
                    count(|q| q.kind == Kind::PrefixOnly && !q.trace.motors.is_empty()),
                ),
                ("relay_probes".into(), observations.len() as f64),
                ("relay_exact".into(), count(|q| q.relay_exact)),
            ]),
            details: json!({
                "motifs":motifs, "episodes":episodes, "training_order":order, "training_duration_us":frame,
                "physical_cells":22 * motif_count, "fixed_relay_edges":3 * motif_count,
                "prototypes":prototypes,"individual":individual, "unique_counts":unique_counts,
                "native_support_counts":native_support_counts, "development_counts":development.topology_counts(),
                "topology_fingerprint":development.topology_fingerprint(),
                "training_state_fingerprint":crate::fingerprint_debug(network),
                "queries":observations,
            }),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, check: fn(&Value, &Value) -> bool| {
            let mut rows = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            rows.peek().is_some() && rows.all(|row| check(&row["metrics"], &row["details"]))
        };
        let training = !records.is_empty()
            && records.iter().all(|row| {
                let metrics = &row["metrics"];
                let details = &row["details"];
                let target = details["episodes"]
                    .as_array()
                    .map(|episodes| episodes.len() as f64);
                [
                    metrics["learned_patterns"].as_f64(),
                    details["unique_counts"][0].as_f64(),
                    details["unique_counts"][1].as_f64(),
                    details["native_support_counts"][0].as_f64(),
                    details["native_support_counts"][1].as_f64(),
                ]
                .into_iter()
                .all(|count| count.is_some() && count == target)
                    && metrics["relay_exact"] == metrics["relay_probes"]
            });
        let complete = all("complete", |m, _| {
            m["joint_exact"] == m["joint_probes"] && m["invalid_silent"] == m["invalid_probes"]
        });
        let partial = all("partial", |m, _| {
            m["joint_exact"] == m["joint_probes"]
                && m["prefix_only_fired"] == m["prefix_only_probes"]
        });
        let blocked = all("blocked_relay", |m, details| {
            m["joint_exact"].as_f64() == Some(0.0)
                && m["invalid_silent"] == m["invalid_probes"]
                && details["queries"].as_array().is_some_and(|queries| {
                    queries.iter().all(|query| {
                        query["trace"]["motors"]
                            .as_array()
                            .is_some_and(Vec::is_empty)
                            && query["trace"]["hidden"]
                                .as_array()
                                .is_some_and(Vec::is_empty)
                    })
                })
        });
        let matched = records
            .iter()
            .filter(|row| row["job"]["intervention"] != "complete")
            .all(|row| {
                records.iter().any(|baseline| {
                    baseline["job"]["intervention"] == "complete"
                        && baseline["job"]["seed"] == row["job"]["seed"]
                        && baseline["job"]["variant"] == row["job"]["variant"]
                        && baseline["details"]["training_state_fingerprint"]
                            == row["details"]["training_state_fingerprint"]
                        && baseline["details"]["individual"] == row["details"]["individual"]
                })
            });
        Ok(json!({
            "status":self.name(), "passed":replay && training && complete && partial && blocked && matched,
            "replay_checked":replay, "grounded_training":training, "complete_conditional_recall":complete,
            "partial_prefix_control":partial, "blocked_relay_control":blocked, "matched_training":matched,
        }))
    }
}
