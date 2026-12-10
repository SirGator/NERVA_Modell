//! Native formation and pruning of afferents in the recruited network.

use super::{
    DELAY_US, FRAME_US, Layers, MINIMAL_LAYERS, MIXED, PAIR_A, PAIR_B, ProbeTiming, REPETITIONS,
    SETTLE_US, Timing, WINDOW_US, cells, fail, path_weights, pools_for_layers, probes,
    schedule_pair, select_masks, selective,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    config::{HomeostasisConfig, LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, SimTime, SynapseId},
    development::{
        CoincidentDevelopmentConfig, CoincidentGrowthPool, DevelopmentEdge, DevelopmentPlan,
        DevelopmentPruning, FormationConfig, IncomingGrowthDrive, PlannedFormation, PruningConfig,
        PruningController, local_candidates_in,
    },
    learning::{
        ExcitatoryCausalUtility, ExcitatoryRecruitmentUtility, LocalHomeostasis, PairStdp,
        UtilityDynamicsConfig, UtilityRule,
    },
    primitives::Weight,
    runtime::{RecruitmentPool, Simulation},
};
use serde::Serialize;
use serde_json::{Value, json};
use std::{collections::BTreeMap, num::NonZeroU64};

const ARMS: [&str; 7] = [
    "paired",
    "spike_only_utility",
    "grow_only",
    "frozen_topology",
    "frozen_plasticity",
    "shuffled",
    "short_utility",
];
const METRICS: [&str; 9] = [
    "native_recall",
    "native_retained",
    "mixed_pair_acquired",
    "formed",
    "pruned_silent",
    "pruned_positive",
    "peak_edges",
    "final_edges",
    "positive_final_edges",
];
pub(super) const SOURCE_AGE_US: u64 = 2_000;
const CHECKPOINT_US: u64 = 1_000;
const PRUNING_HOLD_US: u64 = 1_600_000;
pub(super) const RETENTION_GAP_US: u64 = 2_400_000;
const DEGREE_LIMITS: [usize; 2] = [4, 3];
const FAST_UTILITY_US: f32 = 300_000.0;
const UTILITY_US: f32 = 30_000_000.0;
const LONG_UTILITY_US: f32 = 180_000_000.0;
const LONG_PRUNING_HOLD_US: u64 = 16_000_000;
const REVISIT_PRUNING_HOLD_US: u64 = 32_000_000;
const PRUNING_INTERVAL_US: NonZeroU64 = NonZeroU64::new(100_000).unwrap();

pub(super) const INTERLEAVING_ARMS: [&str; 6] = [
    "one_edge_short_hold",
    "one_edge_long_hold",
    "coincident_short_hold",
    "coincident_long_hold",
    "coincident_separated",
    "coincident_frozen",
];

pub(super) const SIX_AFFERENT_ARM: &str = "spike_driven_revisited_six_afferents";
pub(super) const ESTABLISHED_ARM: &str = "spike_driven_revisited_established";
pub(super) const AUTONOMOUS_ARMS: [&str; 8] = [
    "relative_checkpoints",
    "spike_driven",
    "spike_driven_separated",
    "spike_driven_frozen",
    "spike_driven_revisited",
    "spike_driven_revisited_long_hold",
    SIX_AFFERENT_ARM,
    ESTABLISHED_ARM,
];

pub(super) fn degree_limits(arm: &str) -> [usize; 2] {
    if matches!(arm, SIX_AFFERENT_ARM | ESTABLISHED_ARM) {
        [6, DEGREE_LIMITS[1]]
    } else {
        DEGREE_LIMITS
    }
}

pub struct StructuralRecruitment;

#[derive(Debug, Serialize)]
struct Edge {
    id: u64,
    from: u64,
    to: u64,
    weight: f32,
    utility_memory: f32,
}

impl From<DevelopmentEdge> for Edge {
    fn from(edge: DevelopmentEdge) -> Self {
        Self {
            id: edge.id.0,
            from: edge.source.0,
            to: edge.target.0,
            weight: edge.weight.get(),
            utility_memory: edge.utility,
        }
    }
}

fn edge(network: &Network, id: SynapseId) -> Result<Edge> {
    let synapse = network
        .synapse(id)
        .ok_or_else(|| error("missing development edge"))?;
    Ok(DevelopmentEdge::from(synapse).into())
}

#[derive(Debug, Serialize)]
struct Change {
    time_us: u64,
    additions: Vec<Edge>,
    removals: Vec<Edge>,
}

pub(super) struct Development {
    layers: Layers,
    degree_limits: [usize; 2],
    coincident_pools: Vec<CoincidentGrowthPool>,
    grow: bool,
    prune: bool,
    next_synapse: SynapseId,
    formation: FormationConfig,
    pruning: PruningController,
    spike_driven: bool,
    log: Vec<Change>,
    current_edges: usize,
    peak_edges: usize,
}

fn formation_config() -> FormationConfig {
    FormationConfig {
        growth_threshold: 0.02,
        drive_consumption: 0.025,
        initial_weight: Weight::ZERO,
        delay_us: DELAY_US,
        ..Default::default()
    }
}

fn maintenance_config() -> HomeostasisConfig {
    HomeostasisConfig {
        enabled: true,
        target_input_rate: 4.0,
        structural_adjustment_rate: 0.5,
        max_structural_drive: 5.0,
        ..Default::default()
    }
}

fn utility_config(arm: &str) -> UtilityDynamicsConfig {
    UtilityDynamicsConfig {
        utility_tau_us: match arm {
            "short_utility" => FAST_UTILITY_US,
            "long_utility" => LONG_UTILITY_US,
            arm if INTERLEAVING_ARMS.contains(&arm) || AUTONOMOUS_ARMS.contains(&arm) => {
                LONG_UTILITY_US
            }
            _ => UTILITY_US,
        },
        eligibility_tau_us: 1_500.0,
        eta: 0.3,
    }
}

fn coincident_growth(arm: &str) -> bool {
    AUTONOMOUS_ARMS.contains(&arm)
        || matches!(
            arm,
            "coincident_short_hold"
                | "coincident_long_hold"
                | "coincident_separated"
                | "coincident_frozen"
        )
}

fn pruning_hold(arm: &str) -> u64 {
    match arm {
        "one_edge_long_hold"
        | "coincident_long_hold"
        | "coincident_separated"
        | "coincident_frozen" => LONG_PRUNING_HOLD_US,
        "spike_driven_revisited_long_hold" | SIX_AFFERENT_ARM | ESTABLISHED_ARM => {
            REVISIT_PRUNING_HOLD_US
        }
        arm if AUTONOMOUS_ARMS.contains(&arm) => LONG_PRUNING_HOLD_US,
        _ => PRUNING_HOLD_US,
    }
}

fn spike_driven(arm: &str) -> bool {
    arm != "relative_checkpoints" && AUTONOMOUS_ARMS.contains(&arm)
}

fn plasticity_enabled(arm: &str) -> bool {
    !matches!(
        arm,
        "frozen_plasticity" | "coincident_frozen" | "spike_driven_frozen"
    )
}

impl Development {
    fn new(layers: Layers, arm: &str, pools: &[RecruitmentPool]) -> Result<Self> {
        let caps = degree_limits(arm);
        Ok(Self {
            layers,
            degree_limits: caps,
            coincident_pools: if coincident_growth(arm) {
                pools
                    .iter()
                    .cloned()
                    .zip([layers.sensory(), layers.processing()])
                    .zip(caps)
                    .map(
                        |((recruitment, sources), max_incoming)| CoincidentGrowthPool {
                            recruitment,
                            sources: sources.map(NeuronId).collect(),
                            max_incoming,
                        },
                    )
                    .collect()
            } else {
                Vec::new()
            },
            grow: arm != "frozen_topology",
            prune: arm != "grow_only",
            next_synapse: SynapseId(0),
            formation: formation_config(),
            pruning: PruningController::new(PruningConfig {
                pruning_threshold: 0.02,
                min_below_duration_us: pruning_hold(arm),
                ..Default::default()
            })
            .map_err(fail)?,
            spike_driven: spike_driven(arm),
            log: Vec::new(),
            current_edges: 0,
            peak_edges: 0,
        })
    }

    pub(super) fn update(&mut self, simulation: &mut Simulation<PairStdp>) -> Result<()> {
        let mut plan = DevelopmentPlan::default();
        let now = simulation.current_time();
        let network = simulation.network();
        if self.grow && !self.coincident_pools.is_empty() {
            for pool in &self.coincident_pools {
                pool.append_formations(
                    &mut plan,
                    network,
                    now,
                    &self.formation,
                    SOURCE_AGE_US,
                    WINDOW_US,
                )
                .map_err(fail)?;
            }
        } else if self.grow {
            // The possible source layer and incoming degree limit are shared
            // by every cell of a layer. No source is designated for a cue.
            for (targets, sources, cap) in [
                (
                    self.layers.processing(),
                    self.layers.sensory(),
                    self.degree_limits[0],
                ),
                (
                    self.layers.motor(),
                    self.layers.processing(),
                    self.degree_limits[1],
                ),
            ] {
                let active: Vec<_> = sources
                    .map(NeuronId)
                    .filter(|&id| {
                        network
                            .neuron(id)
                            .and_then(|cell| cell.last_spike())
                            .and_then(|spike| now.duration_since(spike))
                            .is_some_and(|age| age <= SOURCE_AGE_US)
                    })
                    .collect();
                for id in targets.map(NeuronId) {
                    let cell = network
                        .neuron(id)
                        .ok_or_else(|| error("missing development target"))?;
                    let demand = IncomingGrowthDrive::from_neuron(cell).map_err(fail)?.demand;
                    if demand <= self.formation.growth_threshold
                        || network.incoming_synapse_ids(id).len() >= cap
                    {
                        continue;
                    }
                    if let Some(candidate) = local_candidates_in(
                        network,
                        id,
                        now,
                        &self.formation.candidate_search,
                        &active,
                    )
                    .map_err(fail)?
                    .into_iter()
                    .next()
                    {
                        plan.formations.push(PlannedFormation {
                            target: id,
                            source: candidate.source,
                            score: candidate.score,
                        });
                    }
                }
            }
        }
        if self.prune {
            self.pruning.observe(simulation).map_err(fail)?;
            self.pruning
                .populate_plan(&mut plan, simulation)
                .map_err(fail)?;
        }
        if plan.is_empty() {
            return Ok(());
        }
        let removals = plan
            .prunings
            .iter()
            .map(|pruning| edge(simulation.network(), pruning.synapse_id))
            .collect::<Result<_>>()?;
        let created = plan
            .commit(simulation, &self.formation, self.next_synapse)
            .map_err(fail)?;
        self.pruning.forget_plan(&plan);
        if let Some(last) = created.last() {
            self.next_synapse = SynapseId(
                last.synapse_id
                    .0
                    .checked_add(1)
                    .ok_or_else(|| error("exhausted development IDs"))?,
            );
        }
        let additions = created
            .iter()
            .map(|formation| edge(simulation.network(), formation.synapse_id))
            .collect::<Result<_>>()?;
        self.record(Change {
            time_us: now.0,
            additions,
            removals,
        });
        Ok(())
    }

    fn record(&mut self, change: Change) {
        self.current_edges = self.current_edges + change.additions.len() - change.removals.len();
        self.peak_edges = self.peak_edges.max(self.current_edges);
        self.log.push(change);
    }

    /// Advance the runtime and collect structural observations for evaluation.
    pub(super) fn advance(
        &mut self,
        simulation: &mut Simulation<PairStdp>,
        deadline: SimTime,
    ) -> Result<()> {
        simulation.run_until(deadline).map_err(fail)?;
        for change in simulation.drain_development_changes() {
            self.record(Change {
                time_us: change.time.0,
                additions: change.additions.into_iter().map(Edge::from).collect(),
                removals: change.removals.into_iter().map(Edge::from).collect(),
            });
        }
        Ok(())
    }

    pub(super) fn assess_pause(&mut self, simulation: &mut Simulation<PairStdp>) -> Result<()> {
        if !self.spike_driven {
            self.update(simulation)?;
        }
        Ok(())
    }

    fn train(
        &mut self,
        simulation: &mut Simulation<PairStdp>,
        start: u64,
        pair: [u64; 2],
        timing: Timing,
        rng: &mut u64,
    ) -> Result<u64> {
        for step in 0..REPETITIONS {
            let frame = start + step * FRAME_US;
            self.present(simulation, frame, pair, timing, step, rng)?;
        }
        let end = start + REPETITIONS * FRAME_US;
        simulation.run_until(SimTime(end)).map_err(fail)?;
        Ok(end)
    }

    pub(super) fn present(
        &mut self,
        simulation: &mut Simulation<PairStdp>,
        frame: u64,
        pair: [u64; 2],
        timing: Timing,
        step: u64,
        rng: &mut u64,
    ) -> Result<()> {
        schedule_pair(simulation, frame, pair, timing, step, rng)?;
        if self.spike_driven {
            return self.advance(simulation, SimTime(frame + SETTLE_US + CHECKPOINT_US));
        }
        for deadline in [frame + CHECKPOINT_US, frame + SETTLE_US + CHECKPOINT_US] {
            simulation.run_until(SimTime(deadline)).map_err(fail)?;
            self.update(simulation)?;
        }
        Ok(())
    }

    pub(super) fn topology_counts(&self) -> [usize; 4] {
        let mut counts = [0, 0, 0, self.peak_edges];
        for change in &self.log {
            counts[0] += change.additions.len();
            for removed in &change.removals {
                counts[if removed.weight == 0.0 { 1 } else { 2 }] += 1;
            }
        }
        counts
    }

    pub(super) fn topology_fingerprint(&self) -> String {
        crate::fingerprint_debug(&self.log)
    }
}

pub(super) fn start(
    layers: Layers,
    seed: u64,
    control: &str,
) -> Result<(Simulation<PairStdp>, Vec<RecruitmentPool>, Development)> {
    start_configured(layers, seed, control, |rule, _| Ok(rule))
}

pub(super) fn start_configured(
    layers: Layers,
    seed: u64,
    control: &str,
    configure: impl FnOnce(PairStdp, &mut [RecruitmentPool]) -> Result<PairStdp>,
) -> Result<(Simulation<PairStdp>, Vec<RecruitmentPool>, Development)> {
    start_tissue(layers, seed, control, cells(layers)?, &[], configure)
}

pub(super) fn start_tissue(
    layers: Layers,
    seed: u64,
    control: &str,
    network: Network,
    additional_sources: &[NeuronId],
    configure: impl FnOnce(PairStdp, &mut [RecruitmentPool]) -> Result<PairStdp>,
) -> Result<(Simulation<PairStdp>, Vec<RecruitmentPool>, Development)> {
    let rule = PairStdp::try_from_config(&LearningConfig {
        a_plus: 1.0,
        a_minus: 0.0,
        stdp_window_us: 4 * WINDOW_US,
        min_weight: 0.0,
        max_weight: 2.0,
        ..Default::default()
    })
    .map_err(fail)?;
    let mut pools = pools_for_layers(layers, seed, control);
    let rule = configure(rule, &mut pools)?;
    let utility_rule: Box<dyn UtilityRule> = if control == "spike_only_utility" {
        Box::new(ExcitatoryCausalUtility::new())
    } else {
        Box::new(ExcitatoryRecruitmentUtility)
    };
    let mut simulation =
        Simulation::with_utility_rule(network, rule, utility_rule, RuntimeConfig::default(), 1.0)
            .map_err(fail)?;
    simulation
        .set_homeostasis_population(Some(
            layers
                .processing()
                .chain(layers.motor())
                .map(NeuronId)
                .collect(),
        ))
        .map_err(fail)?;
    simulation = simulation
        .with_utility_dynamics(utility_config(control))
        .map_err(fail)?
        .with_recruitment_window(pools.clone(), WINDOW_US)
        .map_err(fail)?
        .with_homeostasis(LocalHomeostasis::new(&maintenance_config()))
        .map_err(fail)?;
    simulation.set_learning_enabled(plasticity_enabled(control));
    let mut development = Development::new(layers, control, &pools)?;
    if development.spike_driven {
        development.coincident_pools[0]
            .sources
            .extend_from_slice(additional_sources);
        simulation = simulation
            .with_coincident_development(CoincidentDevelopmentConfig {
                pools: development.coincident_pools.clone(),
                formation: development.formation,
                source_age_us: SOURCE_AGE_US,
                coincidence_window_us: WINDOW_US,
                pruning: Some(DevelopmentPruning {
                    criterion: *development.pruning.config(),
                    interval_us: PRUNING_INTERVAL_US,
                }),
            })
            .map_err(fail)?;
        simulation.set_development_auditing(true);
    }
    Ok((simulation, pools, development))
}

impl Scenario for StructuralRecruitment {
    type Config = ();

    fn name(&self) -> &'static str {
        "recruited_native_development"
    }

    fn default_config(&self) -> Self::Config {}

    fn set_parameter(&self, _: &mut Self::Config, key: &str, _: &Value) -> Result<()> {
        Err(error(format!(
            "fixed development experiment does not accept parameter {key}"
        )))
    }

    fn validate(&self, _: &Self::Config) -> Result<()> {
        Ok(())
    }

    fn snapshot(&self, cfg: &Self::Config, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = super::RecruitedScenario::Temporal.snapshot(cfg, seed, arm);
        let formation = formation_config();
        let utility = utility_config(&arm.name);
        let homeostasis = maintenance_config();
        let [hidden_cap, motor_cap] = degree_limits(&arm.name);
        snapshot["protocol"] = json!("NERVA-Recruited-Development/2");
        snapshot["initialization"] = json!("empty_synapse_table");
        snapshot["development"] = json!({"growth_enabled":arm.name != "frozen_topology", "pruning_enabled":arm.name != "grow_only",
            "growth_threshold":formation.growth_threshold, "growth_cost":formation.drive_consumption,
            "maximum_afferents":[0,hidden_cap,motor_cap], "quality_threshold":0.02, "pruning_hold_us":pruning_hold(&arm.name),
            "source_age_us":SOURCE_AGE_US, "frame_checkpoints_us":[CHECKPOINT_US,SETTLE_US+CHECKPOINT_US],
            "utility_tau_us":utility.utility_tau_us,"utility_eligibility_us":utility.eligibility_tau_us,"utility_eta":utility.eta,
            "utility_from_veto":arm.name != "spike_only_utility",
            "maintenance_interval_us":homeostasis.update_interval_us,"homeostatic_input_target":homeostasis.target_input_rate,
            "structural_adjustment_rate":homeostasis.structural_adjustment_rate, "retention_gap_us":RETENTION_GAP_US});
        if INTERLEAVING_ARMS.contains(&arm.name.as_str()) {
            snapshot["development"]["coincident_growth"] = json!(coincident_growth(&arm.name));
            snapshot["development"]["formation_window_us"] = json!(WINDOW_US);
            snapshot["plasticity_enabled"] = json!(arm.name != "coincident_frozen");
        }
        if AUTONOMOUS_ARMS.contains(&arm.name.as_str()) {
            snapshot["development"]["coincident_growth"] = json!(true);
            snapshot["development"]["formation_window_us"] = json!(WINDOW_US);
            snapshot["plasticity_enabled"] = json!(plasticity_enabled(&arm.name));
            if spike_driven(&arm.name) {
                snapshot["development"]["formation_trigger"] = json!("completed_spike_batch");
                snapshot["development"]["pruning_interval_us"] = json!(PRUNING_INTERVAL_US.get());
                snapshot["development"]["controller"] = json!("runtime");
                snapshot["development"]
                    .as_object_mut()
                    .unwrap()
                    .remove("frame_checkpoints_us");
            }
        }
        if arm.name == ESTABLISHED_ARM {
            snapshot["recruitment_priority"] =
                json!(["covered_sources", "earliest_complete_support", "fixed_rank"]);
        }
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

    fn run(&self, _: &Self::Config, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        let control = arm.name.as_str();
        if !ARMS.contains(&control) {
            return Err(error("unknown development intervention"));
        }
        let (mut simulation, pools, mut development) = start(MINIMAL_LAYERS, seed, control)?;
        let timing = if control == "shuffled" {
            Timing::Separated
        } else {
            Timing::Inside
        };
        let probe_timing = ProbeTiming {
            pools: &pools,
            window_us: WINDOW_US,
            mixed_offset_us: WINDOW_US,
        };
        let mut rng = seed ^ 0xD6E8_FEB8_6659_FD93;
        let initial_edges = simulation.network().synapse_count();
        let initial = probes(simulation.network(), &probe_timing, SETTLE_US)?;
        let end_a = development.train(&mut simulation, 1, PAIR_A, timing, &mut rng)?;
        let after_a = probes(simulation.network(), &probe_timing, end_a + SETTLE_US)?;
        let end_b = development.train(&mut simulation, end_a + 1, PAIR_B, timing, &mut rng)?;
        let after_b = probes(simulation.network(), &probe_timing, end_b + SETTLE_US)?;
        let before_mixed = simulation.network().clone();
        let end_mixed = development.train(&mut simulation, end_b + 1, MIXED, timing, &mut rng)?;
        let after_mixed = probes(simulation.network(), &probe_timing, end_mixed + SETTLE_US)?;
        let end = end_mixed + RETENTION_GAP_US;
        simulation.run_until(SimTime(end)).map_err(fail)?;
        development.update(&mut simulation)?;
        let after_gap = probes(simulation.network(), &probe_timing, end + SETTLE_US)?;
        let b_mask = select_masks(&after_b, |p| p.output);
        let acquired = selective(b_mask) && !selective(select_masks(&initial, |p| p.output));
        let retained = acquired
            && select_masks(&after_a, |p| p.output)[..2] == b_mask[..2]
            && b_mask == select_masks(&after_mixed, |p| p.output)
            && b_mask == select_masks(&after_gap, |p| p.output);
        let past = path_weights(&before_mixed, MIXED, after_gap[4]);
        let final_path = path_weights(simulation.network(), MIXED, after_gap[4]);
        let output = after_gap[4].output;
        let novel = retained
            && output.is_power_of_two()
            && output != b_mask[0]
            && output != b_mask[2]
            && past.is_none_or(|weights| weights.into_iter().any(|w| w == 0.0))
            && final_path.is_some_and(|weights| weights.into_iter().all(|w| w > 0.0));
        let [formations, silent, positive, peak] = development.topology_counts();
        let final_edges: Vec<_> = simulation
            .network()
            .synapse_ids()
            .map(|id| edge(simulation.network(), id))
            .collect::<Result<_>>()?;
        let positive_final = final_edges.iter().filter(|e| e.weight > 0.0).count();
        if initial_edges + formations != silent + positive + final_edges.len() {
            return Err(error("development ledger does not match final topology"));
        }
        if ![&initial, &after_a, &after_b, &after_mixed, &after_gap]
            .into_iter()
            .flatten()
            .all(|p| p.quiet_at_boundary)
        {
            return Err(error("unsettled probe in development experiment"));
        }
        let values = [
            usize::from(acquired),
            usize::from(retained),
            usize::from(novel),
            formations,
            silent,
            positive,
            peak,
            final_edges.len(),
            positive_final,
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"initial_edge_count":initial_edges,"final_edges":final_edges,"topology_changes":development.log,
              "initial":initial,"after_a":after_a,"after_b":after_b,"after_mixed":after_mixed,"after_gap":after_gap,
              "mixed_path_weights_before":past,"mixed_path_weights_after":final_path,
              "training_trace_fingerprint":crate::fingerprint_debug(&simulation.event_log())}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let mut groups = BTreeMap::<u64, BTreeMap<&str, &Value>>::new();
        for record in records {
            let seed = record["job"]["seed"]
                .as_u64()
                .ok_or_else(|| error("missing seed"))?;
            let name = record["job"]["intervention"]
                .as_str()
                .ok_or_else(|| error("missing intervention"))?;
            if groups
                .entry(seed)
                .or_default()
                .insert(name, &record["metrics"])
                .is_some()
            {
                return Err(error("duplicate development intervention"));
            }
        }
        let supported = groups
            .values()
            .filter(|g| {
                let (
                    Some(paired),
                    Some(spike_only),
                    Some(grow_only),
                    Some(frozen_topology),
                    Some(frozen_plasticity),
                    Some(shuffled),
                    Some(short_utility),
                ) = (
                    g.get("paired"),
                    g.get("spike_only_utility"),
                    g.get("grow_only"),
                    g.get("frozen_topology"),
                    g.get("frozen_plasticity"),
                    g.get("shuffled"),
                    g.get("short_utility"),
                )
                else {
                    return false;
                };
                let value = |m: &Value, metric: &str| m[metric].as_f64().unwrap_or(f64::NAN);
                paired["mixed_pair_acquired"] == 1.0
                    && grow_only["mixed_pair_acquired"] == 1.0
                    && spike_only["native_retained"] == 1.0
                    && spike_only["mixed_pair_acquired"] == 0.0
                    && spike_only["pruned_positive"] == 0.0
                    && value(paired, "pruned_silent") > 0.0
                    && paired["pruned_positive"] == 0.0
                    && value(paired, "final_edges") < value(grow_only, "final_edges")
                    && frozen_topology["formed"] == 0.0
                    && frozen_topology["native_recall"] == 0.0
                    && frozen_plasticity["native_recall"] == 0.0
                    && shuffled["native_recall"] == 0.0
                    && value(short_utility, "pruned_positive") > 0.0
                    && short_utility["native_retained"] == 0.0
            })
            .count();
        Ok(
            json!({"status":"native_development","passed":replay && !groups.is_empty() && supported == groups.len(),
            "replay_checked":replay,"seeds":groups.len(),"seeds_supported":supported}),
        )
    }
}
