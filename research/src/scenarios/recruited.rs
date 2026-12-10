//! Native feed-forward 4×8×4 recruitment experiments and paired controls.
use super::continual::next;
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, NeuronRole, Polarity, SimTime, Synapse, SynapseId},
    learning::{NoPlasticity, PairStdp},
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, RecruitmentMatch, RecruitmentPool, Simulation},
};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;

pub mod development;
pub mod regulation;
pub mod scaling;

const BASELINE: [&str; 4] = ["paired", "frozen", "shuffled", "no_competition"];
const PROTECTED: [&str; 5] = ["paired", "frozen", "shuffled", "overlap", "no_lateral"];
const TEMPORAL: [&str; 7] = [
    "paired",
    "frozen",
    "shuffled",
    "overlap",
    "no_lateral",
    "no_window",
    "outside_window",
];
const METRICS: [&str; 6] = [
    "processing_specialized",
    "native_recall",
    "native_retained",
    "mixed_pair_acquired",
    "plastic_change",
    "quiet_at_probe_boundary",
];
const REPETITIONS: u64 = 12;
const FRAME_US: u64 = 400_000;
const DELAY_US: u64 = 50;
const SETTLE_US: u64 = 200_000;
const WINDOW_US: u64 = 200;
const WITHIN_WINDOW_US: [u64; 3] = [1, WINDOW_US / 2, WINDOW_US];
const PAIR_A: [u64; 2] = [0, 1];
const PAIR_B: [u64; 2] = [2, 3];
const MIXED: [u64; 2] = [0, 2];

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize)]
struct Probe {
    hidden: u8,
    output: u8,
    quiet_at_boundary: bool,
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum RecruitedScenario {
    Baseline,
    Protected,
    Temporal,
}

impl RecruitedScenario {
    fn groups(self) -> &'static [&'static str] {
        match self {
            Self::Baseline => &BASELINE,
            Self::Protected => &PROTECTED,
            Self::Temporal => &TEMPORAL,
        }
    }

    fn window_us(self, control: &str) -> u64 {
        if self == Self::Temporal && control != "no_window" {
            WINDOW_US
        } else {
            0
        }
    }

    fn timing(self, control: &str) -> Timing {
        match control {
            "shuffled" => Timing::Separated,
            "outside_window" => Timing::Outside,
            _ if self == Self::Temporal => Timing::Inside,
            _ => Timing::Synchronous,
        }
    }
}

#[derive(Clone, Copy)]
enum Timing {
    Synchronous,
    Inside,
    Outside,
    Separated,
}

fn fail(e: impl std::fmt::Display) -> crate::ExperimentError {
    error(e.to_string())
}

fn weights(network: &Network) -> Vec<f32> {
    network.synapses().map(|edge| edge.weight().get()).collect()
}

#[derive(Clone, Copy)]
struct Layers {
    inputs: u64,
}

const MINIMAL_LAYERS: Layers = Layers { inputs: 4 };

impl Layers {
    fn sensory(self) -> std::ops::Range<u64> {
        0..self.inputs
    }
    fn processing(self) -> std::ops::Range<u64> {
        self.inputs..3 * self.inputs
    }
    fn motor(self) -> std::ops::Range<u64> {
        3 * self.inputs..4 * self.inputs
    }
    fn counts(self) -> [u64; 3] {
        [self.inputs, 2 * self.inputs, self.inputs]
    }
}

fn cells(layers: Layers) -> Result<Network> {
    let mut network = Network::new();
    for (ids, role) in [
        (layers.sensory(), NeuronRole::Sensory),
        (layers.processing(), NeuronRole::Processing),
        (layers.motor(), NeuronRole::Motor),
    ] {
        for id in ids {
            network
                .add_neuron(recruited_cell(id, role)?)
                .map_err(fail)?;
        }
    }
    Ok(network)
}

fn recruited_cell(id: u64, role: NeuronRole) -> Result<Neuron> {
    Neuron::new(
        NeuronId(id),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        Some(role),
        NeuronConfig {
            resting_potential: 0.0,
            reset_potential: 0.0,
            threshold: 1.0,
            membrane_tau_us: 20_000.0,
            refractory_period_us: 1_000,
            ..Default::default()
        },
        SimTime::ZERO,
    )
    .map_err(fail)
}

fn network(seed: u64, zero_weights: bool) -> Result<Network> {
    let mut network = cells(MINIMAL_LAYERS)?;
    let mut rng = seed;
    let mut id = 0;
    for (sources, targets, center) in [(0..4, 4..12, 0.49), (4..12, 12..16, 0.30)] {
        for source in sources {
            for target in targets.clone() {
                let weight = if zero_weights {
                    Weight::ZERO
                } else {
                    let offset = ((next(&mut rng) >> 48) as f32 / 65_535.0 - 0.5) * 0.12;
                    Weight::new(center + offset).map_err(fail)?
                };
                network
                    .add_synapse(
                        Synapse::new(
                            SynapseId(id),
                            NeuronId(source),
                            NeuronId(target),
                            weight,
                            DELAY_US,
                            true,
                        )
                        .map_err(fail)?,
                    )
                    .map_err(fail)?;
                id += 1;
            }
        }
    }
    Ok(network)
}

fn pool_config(seed: u64, control: &str) -> Vec<RecruitmentPool> {
    pools_for_layers(MINIMAL_LAYERS, seed, control)
}

fn pools_for_layers(layers: Layers, seed: u64, control: &str) -> Vec<RecruitmentPool> {
    let mut rng = seed ^ 0xD54E_D432_1F37_2B8D;
    let hidden = match control {
        "overlap" => RecruitmentMatch::Overlap,
        development::ESTABLISHED_ARM => RecruitmentMatch::EstablishedCovered,
        _ => RecruitmentMatch::Covered,
    };
    let mut pools = Vec::new();
    for (ids, minimum_sources, match_rule) in [
        (layers.processing(), 2, hidden),
        (layers.motor(), 1, RecruitmentMatch::Overlap),
    ] {
        let mut members: Vec<_> = ids.map(NeuronId).collect();
        for i in (1..members.len()).rev() {
            let j = (next(&mut rng) % (i as u64 + 1)) as usize;
            members.swap(i, j);
        }
        if control == "no_lateral" {
            pools.extend(members.into_iter().map(|member| RecruitmentPool {
                members: vec![member],
                minimum_sources,
                match_rule,
            }));
        } else {
            pools.push(RecruitmentPool {
                members,
                minimum_sources,
                match_rule,
            });
        }
    }
    pools
}

fn train(
    simulation: &mut Simulation<PairStdp>,
    start: u64,
    pair: [u64; 2],
    timing: Timing,
    rng: &mut u64,
) -> Result<u64> {
    for step in 0..REPETITIONS {
        let frame = start + step * FRAME_US;
        schedule_pair(simulation, frame, pair, timing, step, rng)?;
    }
    let end = start + REPETITIONS * FRAME_US;
    simulation.run_until(SimTime(end)).map_err(fail)?;
    Ok(end)
}

fn schedule_pair(
    simulation: &mut Simulation<PairStdp>,
    frame: u64,
    pair: [u64; 2],
    timing: Timing,
    step: u64,
    rng: &mut u64,
) -> Result<()> {
    let (offset, swapped) = match timing {
        Timing::Synchronous => (0, false),
        Timing::Inside => (
            WITHIN_WINDOW_US[(step % WITHIN_WINDOW_US.len() as u64) as usize],
            step % 2 == 1,
        ),
        Timing::Outside => (WINDOW_US + 1, step % 2 == 1),
        Timing::Separated => (SETTLE_US, next(rng) % 2 == 1),
    };
    let [first, second] = if swapped { [pair[1], pair[0]] } else { pair };
    for (neuron, time) in [(first, frame), (second, frame + offset)] {
        simulation
            .schedule_external_input(SimTime(time), NeuronId(neuron), 1.1)
            .map_err(fail)?;
    }
    Ok(())
}

struct ProbeTiming<'a> {
    pools: &'a [RecruitmentPool],
    window_us: u64,
    mixed_offset_us: u64,
}

fn run_probe(
    network: &Network,
    timing: &ProbeTiming<'_>,
    at: u64,
    cue: &[u64],
) -> Result<Simulation<NoPlasticity>> {
    let arrivals = cue
        .iter()
        .enumerate()
        .map(|(index, &cell)| (index as u64 * timing.mixed_offset_us, cell));
    run_probe_inputs(network, timing, at, arrivals, SETTLE_US)
}

fn run_probe_inputs(
    network: &Network,
    timing: &ProbeTiming<'_>,
    at: u64,
    arrivals: impl IntoIterator<Item = (u64, u64)>,
    duration_us: u64,
) -> Result<Simulation<NoPlasticity>> {
    let mut simulation =
        Simulation::new(network.clone(), NoPlasticity, RuntimeConfig::default(), 1.0)
            .map_err(fail)?;
    simulation.set_learning_enabled(false);
    if !timing.pools.is_empty() {
        simulation = simulation
            .with_recruitment_window(timing.pools.to_vec(), timing.window_us)
            .map_err(fail)?;
    }
    for (offset, cell) in arrivals {
        simulation
            .schedule_external_input(SimTime(at + offset), NeuronId(cell), 1.1)
            .map_err(fail)?;
    }
    simulation
        .run_until(SimTime(at + duration_us))
        .map_err(fail)?;
    if weights(simulation.network()) != weights(network) {
        return Err(error("frozen probe altered synaptic weights"));
    }
    Ok(simulation)
}

fn probe(network: &Network, timing: &ProbeTiming<'_>, at: u64, cue: &[u64]) -> Result<Probe> {
    let simulation = run_probe(network, timing, at, cue)?;
    let mut observed = Probe {
        quiet_at_boundary: !simulation.has_pending_non_homeostasis_events(),
        ..Probe::default()
    };
    for event in simulation.event_log() {
        if let ObservationEvent::SpikeEmitted(spike) = event {
            let id = spike.neuron_id.0;
            if (4..12).contains(&id) {
                observed.hidden |= 1 << (id - 4);
            } else if (12..16).contains(&id) {
                observed.output |= 1 << (id - 12);
            }
        }
    }
    Ok(observed)
}

fn probes(network: &Network, timing: &ProbeTiming<'_>, at: u64) -> Result<[Probe; 5]> {
    let mut output = [Probe::default(); 5];
    for (index, cue) in [&[0][..], &[1], &[2], &[3], &MIXED].into_iter().enumerate() {
        output[index] = probe(network, timing, at, cue)?;
    }
    Ok(output)
}

fn selective([a, a2, b, b2]: [u8; 4]) -> bool {
    a.is_power_of_two() && b.is_power_of_two() && a == a2 && b == b2 && a != b
}

fn select_masks(observations: &[Probe; 5], mask: impl Fn(&Probe) -> u8) -> [u8; 4] {
    std::array::from_fn(|i| mask(&observations[i]))
}

fn connection(network: &Network, from: NeuronId, to: NeuronId) -> Option<&Synapse> {
    network
        .outgoing_synapses(from)
        .ok()?
        .find(|edge| edge.post() == to)
}

fn path_weights(network: &Network, stimulus: [u64; 2], observed: Probe) -> Option<[f32; 3]> {
    if !observed.hidden.is_power_of_two() || !observed.output.is_power_of_two() {
        return None;
    }
    let hidden = NeuronId(4 + u64::from(observed.hidden.trailing_zeros()));
    let output = NeuronId(12 + u64::from(observed.output.trailing_zeros()));
    let edge = |from, to| connection(network, from, to).map(|synapse| synapse.weight().get());
    Some([
        edge(NeuronId(stimulus[0]), hidden)?,
        edge(NeuronId(stimulus[1]), hidden)?,
        edge(hidden, output)?,
    ])
}

impl Scenario for RecruitedScenario {
    type Config = ();

    fn name(&self) -> &'static str {
        match *self {
            Self::Baseline => "recruited_native_baseline",
            Self::Protected => "recruited_native_protected",
            Self::Temporal => "recruited_native_temporal",
        }
    }

    fn default_config(&self) -> Self::Config {}

    fn set_parameter(&self, _: &mut Self::Config, name: &str, _: &Value) -> Result<()> {
        Err(error(format!(
            "fixed recruitment experiment does not accept parameter {name}"
        )))
    }

    fn validate(&self, _: &Self::Config) -> Result<()> {
        Ok(())
    }

    fn snapshot(&self, _: &Self::Config, seed: u64, intervention: &Intervention) -> Value {
        let mut result = json!({"protocol":"NERVA-Recruited-Baseline/1", "seed":seed,
            "intervention":intervention.name, "sizes":[4,8,4], "initialization":"seeded_without_pair_roles",
            "repetitions":REPETITIONS, "frame_us":FRAME_US, "delay_us":DELAY_US, "probe_wait_us":SETTLE_US,
            "pairs":[PAIR_A,PAIR_B,MIXED], "plasticity":"native_pair_stdp",
            "competition":"fixed_budget_input_pool", "lateral_inhibition":false, "coverage_gate":false});
        if *self != Self::Baseline {
            let control = intervention.name.as_str();
            result["protocol"] = json!("NERVA-Recruited-Protected/1");
            result["initialization"] = json!("silent_afferents_seeded_priorities");
            result["plasticity"] = json!("native_pair_stdp_coincident_ltp_only");
            result["competition"] = json!("ranked_local_recruitment");
            result["lateral_inhibition"] = json!(control != "no_lateral");
            result["coverage_gate"] = json!(control != "overlap");
            result["pool_priorities"] = json!(
                pool_config(seed, control)
                    .iter()
                    .map(|pool| { pool.members.iter().map(|id| id.0).collect::<Vec<_>>() })
                    .collect::<Vec<_>>()
            );
        }
        if *self == Self::Temporal {
            let control = intervention.name.as_str();
            result["protocol"] = json!("NERVA-Recruited-Temporal/1");
            result["plasticity"] = json!("native_pair_stdp_windowed_ltp_only");
            result["stdp_window_us"] = json!(4 * WINDOW_US);
            result["coincidence_window_us"] = json!(self.window_us(control));
            result["training_offsets_us"] = match self.timing(control) {
                Timing::Separated => json!([SETTLE_US]),
                Timing::Outside => json!([WINDOW_US + 1]),
                Timing::Inside => json!(WITHIN_WINDOW_US),
                Timing::Synchronous => json!([0]),
            };
            result["mixed_probe_offset_us"] = json!(WINDOW_US);
        }
        result
    }

    fn interventions(&self) -> Vec<Intervention> {
        self.groups()
            .iter()
            .map(|name| Intervention {
                name: (*name).into(),
            })
            .collect()
    }

    fn metric_names(&self) -> Vec<&'static str> {
        METRICS.to_vec()
    }

    fn run(
        &self,
        _: &Self::Config,
        seed: u64,
        intervention: &Intervention,
    ) -> Result<TrialMetrics> {
        let control = intervention.name.as_str();
        if !self.groups().contains(&control) {
            return Err(error("unknown recruitment control"));
        }
        let protected = *self != Self::Baseline;
        let temporal = *self == Self::Temporal;
        let window_us = self.window_us(control);
        let network = network(seed, protected)?;
        let before = weights(&network);
        let rule = PairStdp::try_from_config(&LearningConfig {
            a_plus: if protected { 1.0 } else { 0.12 },
            a_minus: if protected { 0.0 } else { 0.10 },
            stdp_window_us: if temporal {
                4 * WINDOW_US
            } else if protected {
                1
            } else {
                5_000
            },
            min_weight: 0.0,
            max_weight: 2.0,
            ..Default::default()
        })
        .map_err(fail)?;
        let mut simulation =
            Simulation::new(network, rule, RuntimeConfig::default(), 1.0).map_err(fail)?;
        let pools = if protected {
            pool_config(seed, control)
        } else {
            Vec::new()
        };
        if protected {
            simulation = simulation
                .with_recruitment_window(pools.clone(), window_us)
                .map_err(fail)?;
        } else if control != "no_competition" {
            let population: Vec<_> = (0..16).map(NeuronId).collect();
            simulation = simulation
                .with_incoming_competition(&population)
                .map_err(fail)?;
        }
        simulation.set_learning_enabled(control != "frozen");
        let timing = self.timing(control);
        let probe_timing = ProbeTiming {
            pools: &pools,
            window_us,
            mixed_offset_us: if temporal { WINDOW_US } else { 0 },
        };
        let mut rng = seed ^ 0xD6E8_FEB8_6659_FD93;
        let initial = probes(simulation.network(), &probe_timing, SETTLE_US)?;
        let end_a = train(&mut simulation, 1, PAIR_A, timing, &mut rng)?;
        let after_a = probes(simulation.network(), &probe_timing, end_a + SETTLE_US)?;
        let end_b = train(&mut simulation, end_a + 1, PAIR_B, timing, &mut rng)?;
        let after_b = probes(simulation.network(), &probe_timing, end_b + SETTLE_US)?;
        let before_mixed = protected.then(|| simulation.network().clone());
        let end_mix = train(&mut simulation, end_b + 1, MIXED, timing, &mut rng)?;
        let after_mix = probes(simulation.network(), &probe_timing, end_mix + SETTLE_US)?;
        let reverse_mixed = if temporal {
            Some(probe(
                simulation.network(),
                &probe_timing,
                end_mix + SETTLE_US,
                &[MIXED[1], MIXED[0]],
            )?)
        } else {
            None
        };
        let after = weights(simulation.network());
        let before_mask = select_masks(&initial, |p| p.output);
        let a_mask = select_masks(&after_a, |p| p.output);
        let b_mask = select_masks(&after_b, |p| p.output);
        let mixed_mask = select_masks(&after_mix, |p| p.output);
        let acquired = selective(b_mask) && !selective(before_mask);
        let retained = acquired && a_mask[..2] == b_mask[..2] && b_mask == mixed_mask;
        let mix_output = after_mix[4].output;
        let mixed_weights_before = before_mixed
            .as_ref()
            .and_then(|network| path_weights(network, MIXED, after_mix[4]));
        let mixed_weights_after = protected
            .then(|| path_weights(simulation.network(), MIXED, after_mix[4]))
            .flatten();
        // A novel full volley can already recruit a silent path during an
        // isolated, frozen probe. Acquisition needs newly positive weights.
        let novel_acquired = if protected {
            mixed_weights_before == Some([0.; 3])
                && mixed_weights_after.is_some_and(|path| path.iter().all(|&weight| weight > 0.))
        } else {
            mix_output != after_b[4].output
        };
        let value = [
            selective(select_masks(&after_b, |p| p.hidden)),
            acquired,
            retained,
            retained
                && mix_output.is_power_of_two()
                && mix_output != b_mask[0]
                && mix_output != b_mask[2]
                && novel_acquired
                && reverse_mixed.is_none_or(|probe| probe == after_mix[4]),
            before != after,
            [&initial, &after_a, &after_b, &after_mix]
                .into_iter()
                .flatten()
                .all(|p| p.quiet_at_boundary)
                && reverse_mixed.is_none_or(|probe| probe.quiet_at_boundary),
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(value.into_iter())
                .map(|(key, flag)| (key.into(), f64::from(u8::from(flag))))
                .collect(),
            details: json!({"before_training":initial, "after_a":after_a, "after_b":after_b,
                "after_mixed":after_mix, "initial_weights":before, "final_weights":after,
                "mixed_path_weights_before":mixed_weights_before, "mixed_path_weights_after":mixed_weights_after,
                "after_mixed_reversed":reverse_mixed,
                "training_trace_fingerprint":crate::fingerprint_debug(&simulation.event_log())}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let mut groups = BTreeMap::<u64, BTreeMap<&str, &Value>>::new();
        for record in records {
            let seed = record["job"]["seed"]
                .as_u64()
                .ok_or_else(|| error("missing seed"))?;
            let control = record["job"]["intervention"]
                .as_str()
                .ok_or_else(|| error("missing control"))?;
            if groups
                .entry(seed)
                .or_default()
                .insert(control, &record["metrics"])
                .is_some()
            {
                return Err(error("duplicate recruitment control"));
            }
        }
        let complete = !groups.is_empty()
            && groups
                .values()
                .all(|g| self.groups().iter().all(|i| g.contains_key(i)));
        let supported = groups
            .values()
            .filter(|g| {
                let (Some(p), Some(f), Some(s)) =
                    (g.get("paired"), g.get("frozen"), g.get("shuffled"))
                else {
                    return false;
                };
                let causal = *self == Self::Baseline
                    || (p["processing_specialized"] == 1.0
                        && g.get("overlap").is_some_and(|overlap| {
                            overlap["native_recall"] == 1.0 && overlap["native_retained"] == 0.0
                        })
                        && g.get("no_lateral")
                            .is_some_and(|no_lateral| no_lateral["native_recall"] == 0.0));
                let temporal_controls = *self != Self::Temporal
                    || ["no_window", "outside_window"].into_iter().all(|control| {
                        g.get(control).is_some_and(|metrics| {
                            metrics["native_recall"] == 0.0 && metrics["plastic_change"] == 0.0
                        })
                    });
                temporal_controls
                    && causal
                    && p["mixed_pair_acquired"] == 1.0
                    && p["quiet_at_probe_boundary"] == 1.0
                    && f["native_recall"] == 0.0
                    && s["native_recall"] == 0.0
            })
            .count();
        Ok(
            json!({"status":match self { Self::Baseline => "native_baseline", Self::Protected => "native_protected", Self::Temporal => "native_temporal" },
            "passed":replay && complete && supported == groups.len(),
            "complete_per_seed":complete, "replay_checked":replay, "seeds":groups.len(),
            "seeds_with_acquisition_and_retention":supported}),
        )
    }
}
