//! Learn the prefix conduits from the payload itself and recruit the downstream paths.

use std::collections::{BTreeMap, BTreeSet};

use super::super::{
    FRAME_US, Layers, Motif, PAYLOAD_SPACING_US, RELAY_EDGE_BASE, REPETITIONS, Reader,
    RecruitmentMatch, Trace, fail, prototype_at, sensory_tissue, shuffle, start_tissue,
};
use super::{LiveTissue, exact};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::{NeuronId, Synapse, SynapseId},
    development::{ConfirmedGrowthConfig, ConfirmedGrowthDomain},
    primitives::Weight,
};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 3] = ["learned", "no_growth", "shifted_grid"];
const GRID: [u64; 4] = [2_400, 3_700, 5_100, 6_700];
const GRID_SHIFT: u64 = 600;
const PREFIX_AT: u64 = 1_500;
const PAYLOAD_MARKER_US: u64 = 45;
const SECONDARY_LEAD_US: u64 = 65;
const OBSERVATION_DELAY_US: u64 = 25;
const CONFIRMATION_US: u64 = 150;
const PROBE_RELAY_AT: u64 = 10_000;
const JITTERS: [i64; 3] = [-55, 0, 55];
const OBSERVATION_WEIGHT: f32 = 0.1;
const POTENTIATION: f32 = 0.7;
const DEPRESSION: f32 = 0.15;
const LIVE_MIXTURES: usize = 6;
const METRICS: [&str; 12] = [
    "learned_relays",
    "learned_atoms",
    "joint_exact",
    "joint_silent",
    "joint_probes",
    "negative_silent",
    "negative_probes",
    "timing_exact",
    "timing_probes",
    "causal_pairs",
    "live_cross_routes",
    "recovered_after_cross_lesion",
];

pub struct RecruitedLearnedRelay;

#[derive(Clone, Copy, Serialize)]
struct Family {
    motif: Motif,
    delays: [u64; 2],
}

impl Family {
    fn exposure(self, index: usize) -> [(u64, u64); 3] {
        let context = index / 2;
        let atom = self.motif.episodes()[index];
        let anchor = self.motif.payload[context + 1];
        let secondary = atom
            .payload
            .into_iter()
            .find(|&cell| cell != anchor)
            .unwrap();
        let relay_at = PREFIX_AT + self.delays[context];
        [
            (PREFIX_AT, atom.prefix),
            (relay_at - SECONDARY_LEAD_US, secondary),
            (relay_at + PAYLOAD_MARKER_US, anchor),
        ]
    }

    fn probes(self, prefixes: &[(usize, u64)], payload: &[u64]) -> Vec<(u64, u64)> {
        let mut input =
            prefixes
                .iter()
                .map(|&(context, arrive)| (arrive, self.motif.prefixes[context]))
                .chain(payload.iter().enumerate().map(|(index, &cell)| {
                    (PROBE_RELAY_AT + index as u64 * PAYLOAD_SPACING_US, cell)
                }))
                .collect::<Vec<_>>();
        input.sort_unstable();
        input
    }
}

#[derive(Clone, Copy, Serialize)]
struct Route {
    id: u64,
    delay_us: u64,
    weight: f32,
}

fn established_route(
    network: &nerva::core::Network,
    family: Family,
    context: usize,
) -> Option<Route> {
    let relay = NeuronId(family.motif.relays[context]);
    let mut learned = network
        .incoming_synapses(relay)
        .ok()?
        .filter(|edge| edge.is_plastic());
    let contact = learned.next()?;
    (learned.next().is_none()
        && contact.pre() == NeuronId(family.motif.prefixes[context])
        && contact.delay_us() == family.delays[context]
        && contact.is_enabled()
        && contact.weight().get() >= 1.0)
        .then_some(Route {
            id: contact.id().0,
            delay_us: contact.delay_us(),
            weight: contact.weight().get(),
        })
}

#[derive(Serialize)]
struct Query {
    kind: &'static str,
    input: Vec<(u64, u64)>,
    trace: Trace,
    exact: bool,
    timing_exact: bool,
}

fn observe(
    reader: &Reader<'_>,
    kind: &'static str,
    input: Vec<(u64, u64)>,
    expected_relays: &[(u64, u64)],
    expected: &[Option<super::Prototype>],
) -> Result<Query> {
    let trace = reader.trace(&input)?;
    let mut sensory = trace.sensory.clone();
    sensory.sort_unstable();
    let mut relays = trace.relays.clone();
    relays.sort_unstable();
    let mut expected_relays = expected_relays.to_vec();
    expected_relays.sort_unstable();
    let timing_exact = sensory == input && relays == expected_relays && trace.settled;
    let exact = exact(&trace, expected);
    Ok(Query {
        kind,
        input,
        trace,
        exact,
        timing_exact,
    })
}

#[derive(Default, Serialize)]
struct LiveMixtures {
    traces: Vec<Vec<Trace>>,
    cross_routes: Vec<Option<u64>>,
    lost_recall: Vec<bool>,
    recovered: Vec<bool>,
}

fn live_mixtures(
    tissue: &mut LiveTissue,
    families: &[Family],
    pools: &[super::RecruitmentPool],
    prototypes: &[[Option<super::Prototype>; 4]],
) -> Result<LiveMixtures> {
    let input = |family: Family| {
        family.probes(
            &[(0, PROBE_RELAY_AT - family.delays[0])],
            &family.motif.payload,
        )
    };
    let mut result = LiveMixtures::default();
    for _ in 0..LIVE_MIXTURES {
        let mut round = Vec::new();
        for &family in families {
            let (trace, _) = tissue.present(&input(family), FRAME_US)?;
            round.push(trace);
        }
        result.traces.push(round);
    }
    let network = tissue.simulation.network();
    let mut lesioned = network.clone();
    for family in families {
        let cross = network
            .incoming_synapses(NeuronId(family.motif.relays[1]))
            .map_err(fail)?
            .find(|edge| {
                edge.pre() == NeuronId(family.motif.prefixes[0])
                    && edge.delay_us() == family.delays[0]
                    && edge.is_plastic()
                    && edge.is_enabled()
                    && edge.weight().get() >= 1.0
            })
            .map(|edge| edge.id());
        if let Some(id) = cross {
            lesioned.remove_synapse(id).map_err(fail)?;
        }
        result.cross_routes.push(cross.map(|id| id.0));
    }
    let reader = Reader {
        network: &lesioned,
        pools,
        layers: tissue.layers,
        relays: tissue.relays.clone(),
        at: tissue.frame,
    };
    for (index, &family) in families.iter().enumerate() {
        let paths = &prototypes[index][..2];
        let first = &result.traces[0][index];
        let last = &result.traces[LIVE_MIXTURES - 1][index];
        let both_relays = family.motif.relays[..2]
            .iter()
            .all(|&relay| last.relays.contains(&(PROBE_RELAY_AT, relay)));
        let lost =
            exact(first, paths) && both_relays && last.hidden.is_empty() && last.motors.is_empty();
        result.lost_recall.push(lost);
        result.recovered.push(
            lost && result.cross_routes[index].is_some()
                && exact(&reader.trace(&input(family))?, paths),
        );
    }
    Ok(result)
}

mod conflict;
mod exclusive;
mod feedback;
mod rotation;
mod shared_slot;
pub use conflict::RecruitedConflictingFeedback;
pub use exclusive::{RecruitedExclusiveRelay, RecruitedRelayExchange};
pub use feedback::RecruitedRelayFeedback;
pub use rotation::RecruitedRelayCycle;
pub use shared_slot::RecruitedSharedSlotCycle;

#[derive(Clone, Copy, PartialEq, Eq)]
enum RelayPolicy {
    Off,
    Open,
    Shifted,
    Exclusive(std::num::NonZeroUsize),
    Exchange(std::num::NonZeroUsize),
    ExchangeWithCapacity {
        confirmations: std::num::NonZeroUsize,
        capacity: std::num::NonZeroUsize,
        ranked: bool,
    },
    ProtectedExchange(std::num::NonZeroUsize),
}

impl RelayPolicy {
    fn delays(self) -> Vec<u64> {
        let shift = if self == Self::Shifted { GRID_SHIFT } else { 0 };
        GRID.into_iter().map(|delay| delay + shift).collect()
    }
}

struct Fitted {
    tissue: LiveTissue,
    pools: Vec<super::RecruitmentPool>,
    families: Vec<Family>,
    anatomy: String,
    order: Vec<(usize, usize)>,
    first_native_relay: Vec<[Option<u64>; 2]>,
}

fn tissue_without_prefix_routes(
    layers: Layers,
    seed: u64,
) -> Result<(nerva::core::Network, Vec<Motif>, std::ops::Range<u64>)> {
    let (mut network, motifs, relays) = sensory_tissue(layers, seed)?;
    for offset in 0..(relays.end - relays.start) {
        network
            .remove_synapse(SynapseId(RELAY_EDGE_BASE + offset))
            .map_err(fail)?;
    }
    Ok((network, motifs, relays))
}

fn fit(inputs: u64, seed: u64, policy: RelayPolicy) -> Result<Fitted> {
    fit_with_timing(inputs, seed, policy, false)
}

fn fit_with_timing(
    inputs: u64,
    seed: u64,
    policy: RelayPolicy,
    shared_delay: bool,
) -> Result<Fitted> {
    let layers = Layers { inputs };
    let (mut network, motifs, relays) = tissue_without_prefix_routes(layers, seed)?;
    let mut delay_order = [0, 1, 2, 3];
    shuffle(&mut delay_order, &mut (seed ^ 0x7234_EE14_9547_912F));
    let families = motifs
        .into_iter()
        .enumerate()
        .map(|(index, motif)| {
            let first = index % GRID.len();
            let separation = 1 + (index / GRID.len()) % (GRID.len() - 1);
            let second = if shared_delay {
                first
            } else {
                (first + separation) % GRID.len()
            };
            Family {
                motif,
                delays: [GRID[delay_order[first]], GRID[delay_order[second]]],
            }
        })
        .collect::<Vec<_>>();
    let mut domains = Vec::new();
    for (index, family) in families.iter().enumerate() {
        let weights = Weight::new(OBSERVATION_WEIGHT).map_err(fail)?;
        let observations =
            [0, 1].map(|context| SynapseId(RELAY_EDGE_BASE + 2 * index as u64 + context));
        for (context, id) in observations.into_iter().enumerate() {
            network
                .add_synapse(
                    Synapse::new(
                        id,
                        NeuronId(family.motif.payload[context + 1]),
                        NeuronId(family.motif.relays[context]),
                        weights,
                        OBSERVATION_DELAY_US,
                        false,
                    )
                    .map_err(fail)?,
                )
                .map_err(fail)?;
        }
        domains.push(ConfirmedGrowthDomain {
            sources: family.motif.prefixes[..2]
                .iter()
                .chain(&family.motif.payload[1..])
                .copied()
                .map(NeuronId)
                .collect(),
            observations: observations.to_vec(),
        });
    }
    let anatomy = crate::fingerprint_debug(&network);
    let (mut tissue, mut pools) =
        start_relay_tissue(layers, seed, policy, network, relays, domains, 3)?;
    let mut order = (0..families.len())
        .flat_map(|family| (0..4).map(move |episode| (family, episode)))
        .collect::<Vec<_>>();
    shuffle(&mut order, &mut (seed ^ 0xE2B8_97CD_5447_2617));
    let mut first_native_relay = vec![[None, None]; families.len()];
    for repetition in 0..REPETITIONS {
        for &(index, episode) in &order {
            let (trace, _) = tissue.present(&families[index].exposure(episode), FRAME_US)?;
            if trace.relays
                == [(
                    PREFIX_AT + families[index].delays[episode / 2],
                    families[index].motif.relays[episode / 2],
                )]
            {
                first_native_relay[index][episode / 2].get_or_insert(repetition + 1);
            }
        }
    }
    for pool in &mut pools {
        pool.match_rule = RecruitmentMatch::CompletePoolCover;
    }
    Ok(Fitted {
        tissue,
        pools,
        families,
        anatomy,
        order,
        first_native_relay,
    })
}

fn start_relay_tissue(
    layers: Layers,
    seed: u64,
    policy: RelayPolicy,
    network: nerva::core::Network,
    relays: std::ops::Range<u64>,
    domains: Vec<ConfirmedGrowthDomain>,
    minimum_sources: usize,
) -> Result<(LiveTissue, Vec<super::RecruitmentPool>)> {
    let relay_sources = relays.clone().map(NeuronId).collect::<Vec<_>>();
    let (mut simulation, pools, growth) = start_tissue(
        layers,
        seed,
        super::super::ESTABLISHED_ARM,
        network,
        &relay_sources,
        |rule, pools| {
            pools[0].minimum_sources = minimum_sources;
            for pool in pools {
                pool.match_rule = RecruitmentMatch::ContinualPoolCover;
            }
            Ok(rule)
        },
    )?;
    if policy != RelayPolicy::Off {
        simulation = simulation
            .with_confirmed_growth(ConfirmedGrowthConfig {
                delays_us: policy.delays(),
                window_us: CONFIRMATION_US,
                candidates_per_delay: match policy {
                    RelayPolicy::ExchangeWithCapacity { capacity, .. } => capacity.get(),
                    _ => 1,
                },
                potentiation: POTENTIATION,
                depression: DEPRESSION,
                domains,
            })
            .map_err(fail)?;
    }
    simulation = match policy {
        RelayPolicy::Exclusive(votes) => simulation
            .with_exclusive_confirmed_routes(votes)
            .map_err(fail)?,
        RelayPolicy::ExchangeWithCapacity {
            confirmations: votes,
            ranked: true,
            ..
        } => simulation
            .with_ranked_confirmed_route_exchanges(votes)
            .map_err(fail)?,
        RelayPolicy::Exchange(votes)
        | RelayPolicy::ExchangeWithCapacity {
            confirmations: votes,
            ..
        } => simulation
            .with_confirmed_route_exchanges(votes)
            .map_err(fail)?,
        RelayPolicy::ProtectedExchange(votes) => simulation
            .with_confirmed_route_exchanges(votes)
            .and_then(|sim| sim.with_ambiguous_route_weight_hold())
            .map_err(fail)?,
        _ => simulation,
    };
    let tissue = LiveTissue {
        simulation,
        growth,
        layers,
        relays,
        frame: 0,
    };
    Ok((tissue, pools))
}

impl Scenario for RecruitedLearnedRelay {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_learned_relay_recombination"
    }

    fn default_config(&self) -> u64 {
        4
    }

    fn set_parameter(&self, inputs: &mut u64, key: &str, value: &Value) -> Result<()> {
        super::RecruitedContinualRecombination.set_parameter(inputs, key, value)
    }

    fn validate(&self, inputs: &u64) -> Result<()> {
        super::RecruitedContinualRecombination.validate(inputs)
    }

    fn snapshot(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot =
            super::super::RecruitedContextualRecombination.snapshot(inputs, seed, arm);
        snapshot["protocol"] = json!("NERVA-Recruited-Learned-Relay-Recombination/1");
        snapshot["initialization"] =
            json!("weak_payload_observations_and_empty_plastic_synapse_table");
        let context = snapshot["context"].as_object_mut().unwrap();
        for key in [
            "relay_delay_us",
            "relay_weight",
            "probe_prefix_jitter_us",
            "probe_mistiming_us",
            "probe_remove_relay_afferents",
        ] {
            context.remove(key);
        }
        context.insert(
            "training_match".into(),
            json!(["continual_pool_cover", "continual_pool_cover"]),
        );
        snapshot["relay_learning"] = json!({
            "environment_delay_us":GRID, "candidate_delays_us":policy(arm).delays(),
            "formation_enabled":arm.name!="no_growth", "confirmation_window_us":CONFIRMATION_US,
            "potentiation":POTENTIATION, "depression":DEPRESSION,
            "observation_sources":[1,2], "observation_weight":OBSERVATION_WEIGHT,
            "observation_delay_us":OBSERVATION_DELAY_US, "marker_after_context_us":PAYLOAD_MARKER_US,
            "secondary_before_context_us":SECONDARY_LEAD_US, "candidates_per_delay":1,
            "probe_relay_at_us":PROBE_RELAY_AT, "probe_jitters_us":JITTERS,
            "lesion":"remove_only_prefix_to_relay_of_context_a",
            "live_mixture_repetitions":LIVE_MIXTURES,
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
            return Err(error("unknown learned relay intervention"));
        }
        let Fitted {
            mut tissue,
            pools,
            families,
            anatomy,
            order,
            first_native_relay,
        } = fit(*inputs, seed, policy(arm))?;
        let layers = tissue.layers;
        let relays = tissue.relays.clone();
        let network = tissue.simulation.network();
        let reader = Reader {
            network,
            pools: &pools,
            layers,
            relays: relays.clone(),
            at: tissue.frame,
        };
        let routes = families
            .iter()
            .map(|&family| [0, 1].map(|context| established_route(network, family, context)))
            .collect::<Vec<_>>();
        let route_contacts = relays
            .clone()
            .flat_map(|cell| network.incoming_synapse_ids(NeuronId(cell)).iter())
            .filter_map(|&id| network.synapse(id))
            .filter(|edge| edge.is_plastic())
            .count();
        let mut prototypes = Vec::new();
        let mut ground_traces = Vec::new();
        for family in &families {
            let mut observed = [None; 4];
            for (index, episode) in family.motif.episodes().into_iter().enumerate() {
                let input = family.probes(
                    &[(index / 2, PROBE_RELAY_AT - family.delays[index / 2])],
                    &episode.payload,
                );
                let trace = reader.trace(&input)?;
                observed[index] = prototype_at(network, episode, &trace, PROBE_RELAY_AT);
                ground_traces.push(trace);
            }
            prototypes.push(observed);
        }
        let mut lesion = network.clone();
        for route in &routes {
            if let Some(route) = route[0] {
                lesion.remove_synapse(SynapseId(route.id)).map_err(fail)?;
            }
        }
        let lesioned = Reader {
            network: &lesion,
            relays: reader.relays.clone(),
            ..reader
        };
        let mut groups = Vec::new();
        let mut causal_pairs = 0;
        for (index, family) in families.iter().enumerate() {
            let [a, b] = family.delays;
            let [relay_a, relay_b, _] = family.motif.relays;
            let paths = &prototypes[index];
            let has_route = routes[index].map(|route| route.is_some());
            let mut rows = Vec::new();
            let mut reverse = family.motif.payload;
            reverse.reverse();
            for payload in [family.motif.payload, reverse] {
                for jitter in JITTERS {
                    let arrived = PROBE_RELAY_AT.saturating_add_signed(jitter);
                    for (context, delay, relay) in [(0, a, relay_a), (1, b, relay_b)] {
                        let delivered = [(arrived, relay)];
                        let expected_relay = if has_route[context] {
                            &delivered[..]
                        } else {
                            &[]
                        };
                        rows.push(observe(
                            &reader,
                            "joint",
                            family.probes(&[(context, arrived - delay)], &payload),
                            expected_relay,
                            &paths[2 * context..2 * context + 2],
                        )?);
                    }
                }
            }
            let payload = family.motif.payload;
            rows.push(observe(
                &reader,
                "no_prefix",
                family.probes(&[], &payload),
                &[],
                &[],
            )?);
            rows.push(observe(
                &reader,
                "novel_prefix",
                family.probes(&[(2, PROBE_RELAY_AT - a)], &payload),
                &[],
                &[],
            )?);
            let both = [(PROBE_RELAY_AT, relay_a), (PROBE_RELAY_AT, relay_b)];
            let present = both
                .into_iter()
                .enumerate()
                .filter_map(|(context, spike)| has_route[context].then_some(spike))
                .collect::<Vec<_>>();
            rows.push(observe(
                &reader,
                "competing",
                family.probes(
                    &[(0, PROBE_RELAY_AT - a), (1, PROBE_RELAY_AT - b)],
                    &payload,
                ),
                &present,
                &[],
            )?);
            for (context, delay, wrong, relay) in [(0, a, b, relay_a), (1, b, a, relay_b)] {
                let input = family.probes(&[(context, PROBE_RELAY_AT - wrong)], &payload);
                let expected = [(PROBE_RELAY_AT - wrong + delay, relay)];
                rows.push(observe(
                    &reader,
                    "mistimed",
                    input,
                    if has_route[context] { &expected } else { &[] },
                    &[],
                )?);
                let input = family.probes(&[(context, PROBE_RELAY_AT - delay)], &[]);
                let expected = [(PROBE_RELAY_AT, relay)];
                rows.push(observe(
                    &reader,
                    "prefix_only",
                    input,
                    if has_route[context] { &expected } else { &[] },
                    &[],
                )?);
            }
            if has_route == [true, true] {
                let blocked = observe(
                    &lesioned,
                    "lesion_a",
                    family.probes(&[(0, PROBE_RELAY_AT - a)], &payload),
                    &[],
                    &[],
                )?;
                let spared = observe(
                    &lesioned,
                    "lesion_b_spared",
                    family.probes(&[(1, PROBE_RELAY_AT - b)], &payload),
                    &[(PROBE_RELAY_AT, relay_b)],
                    &paths[2..],
                )?;
                causal_pairs += usize::from(
                    blocked.exact && blocked.timing_exact && spared.exact && spared.timing_exact,
                );
                rows.extend([blocked, spared]);
            }
            groups.push(rows);
        }
        let all = groups.iter().flatten();
        let count = |predicate: fn(&Query) -> bool| {
            all.clone().filter(|query| predicate(query)).count() as f64
        };
        let learned_atoms = prototypes
            .iter()
            .flatten()
            .filter(|path| path.is_some())
            .count();
        let mut unique_hidden = BTreeSet::new();
        let mut unique_motor = BTreeSet::new();
        for path in prototypes.iter().flatten().flatten() {
            unique_hidden.insert(path.hidden);
            unique_motor.insert(path.motor);
        }
        let training_time = tissue.frame;
        let training_growth = tissue.growth.topology_counts();
        let live = if arm.name == "learned" {
            live_mixtures(&mut tissue, &families, &pools, &prototypes)?
        } else {
            LiveMixtures::default()
        };
        Ok(TrialMetrics {
            values: BTreeMap::from([
                (
                    "learned_relays".into(),
                    routes
                        .iter()
                        .flatten()
                        .filter(|route| route.is_some())
                        .count() as f64,
                ),
                ("learned_atoms".into(), learned_atoms as f64),
                (
                    "joint_exact".into(),
                    count(|q| q.kind == "joint" && q.exact),
                ),
                (
                    "joint_silent".into(),
                    count(|q| {
                        q.kind == "joint" && q.trace.motors.is_empty() && q.trace.hidden.is_empty()
                    }),
                ),
                ("joint_probes".into(), count(|q| q.kind == "joint")),
                (
                    "negative_silent".into(),
                    count(|q| {
                        [
                            "no_prefix",
                            "novel_prefix",
                            "competing",
                            "mistimed",
                            "prefix_only",
                        ]
                        .contains(&q.kind)
                            && q.exact
                    }),
                ),
                ("negative_probes".into(), 7.0 * families.len() as f64),
                ("timing_exact".into(), count(|q| q.timing_exact)),
                ("timing_probes".into(), all.count() as f64),
                ("causal_pairs".into(), causal_pairs as f64),
                (
                    "live_cross_routes".into(),
                    live.cross_routes.iter().flatten().count() as f64,
                ),
                (
                    "recovered_after_cross_lesion".into(),
                    live.recovered
                        .iter()
                        .filter(|&&recovered| recovered)
                        .count() as f64,
                ),
            ]),
            details: json!({
                "families":families,"physical_cells":22*families.len(),"order":order,
                "training_time_us":training_time,"initial_anatomy_fingerprint":anatomy,
                "route_contacts":route_contacts,"routes":routes,"prototypes":prototypes,
                "first_native_relay":first_native_relay,"distinct_path_cells":[unique_hidden.len(),unique_motor.len()],
                "growth":training_growth,"grounding":ground_traces,"queries":groups,
                "live_mixtures":live,
            }),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, check: fn(&Value, &Value, usize) -> bool| {
            let mut rows = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            rows.peek().is_some()
                && rows.all(|row| {
                    let details = &row["details"];
                    details["families"]
                        .as_array()
                        .is_some_and(|families| check(&row["metrics"], details, families.len()))
                })
        };
        let learned = all("learned", |m, d, groups| {
            let routes = 2 * groups;
            let paths = 4 * groups;
            [
                (m["learned_relays"].as_f64(), routes),
                (m["learned_atoms"].as_f64(), paths),
                (d["route_contacts"].as_f64(), routes),
                (d["distinct_path_cells"][0].as_f64(), paths),
                (d["distinct_path_cells"][1].as_f64(), paths),
                (m["causal_pairs"].as_f64(), groups),
                (m["joint_exact"].as_f64(), 12 * groups),
            ]
            .into_iter()
            .all(|(value, target)| value == Some(target as f64))
                && m["negative_silent"] == m["negative_probes"]
                && m["timing_exact"] == m["timing_probes"]
        });
        let silent = |m: &Value, d: &Value, _| {
            m["learned_relays"].as_f64() == Some(0.0)
                && m["learned_atoms"].as_f64() == Some(0.0)
                && d["route_contacts"].as_f64() == Some(0.0)
                && m["joint_silent"] == m["joint_probes"]
                && m["negative_silent"] == m["negative_probes"]
                && m["timing_exact"] == m["timing_probes"]
        };
        let absent = all("no_growth", silent);
        let shifted = all("shifted_grid", silent);
        let matched = records
            .iter()
            .filter(|row| row["job"]["intervention"] != "learned")
            .all(|row| {
                records.iter().any(|other| {
                    other["job"]["intervention"] == "learned"
                        && other["job"]["seed"] == row["job"]["seed"]
                        && other["job"]["variant"] == row["job"]["variant"]
                        && other["details"]["initial_anatomy_fingerprint"]
                            == row["details"]["initial_anatomy_fingerprint"]
                })
            });
        Ok(json!({
            "status":self.name(),"passed":replay&&learned&&absent&&shifted&&matched,
            "learned_conduction_and_joint_recall":learned,"no_growth_control":absent,
            "shifted_grid_control":shifted,"matched_anatomy":matched,"replay_checked":replay,
        }))
    }
}

fn policy(arm: &Intervention) -> RelayPolicy {
    match arm.name.as_str() {
        "no_growth" => RelayPolicy::Off,
        "shifted_grid" => RelayPolicy::Shifted,
        _ => RelayPolicy::Open,
    }
}
