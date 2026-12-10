//! Reversible context reassignment at full hidden and motor occupancy.

use std::{collections::BTreeSet, num::NonZeroUsize};

use super::super::{
    Episode, FRAME_US, Layers, Motif, Prototype, REPETITIONS, Reader, RecruitmentMatch,
    RecruitmentPool, Trace, arrivals, fail, prototype, recruited_cell, sensory_tissue, shuffle,
    start_tissue,
};
use super::{LiveTissue, ONLINE_FRAME_US, exact, identities};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::core::{NeuronId, NeuronRole};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 3] = ["three", "one", "fixed"];
const REQUIRED: usize = 3;
const PROTECTED: usize = 3;
const INCUMBENT: usize = 3;
const CHALLENGER: usize = 4;
const METRICS: [&str; 10] = [
    "full_slots",
    "protected_paths",
    "single_outlier_swaps",
    "premature_switches",
    "confirmed_switches",
    "confirmed_returns",
    "live_exact",
    "live_probes",
    "additions",
    "removals",
];

pub struct RecruitedSaturatedRecombination;

#[derive(Clone, Copy, Serialize)]
struct Family {
    motif: Motif,
    incumbent: u64,
    challenger: u64,
}

impl Family {
    fn episodes(self) -> [Episode; 5] {
        let [a, _, _] = self.motif.payload;
        let [a_left, a_right, b_left, _] = self.motif.episodes();
        let anchor = |source| Episode {
            prefix: self.motif.prefixes[1],
            relay: self.motif.relays[1],
            payload: [a, source],
        };
        [
            a_left,
            a_right,
            b_left,
            anchor(self.incumbent),
            anchor(self.challenger),
        ]
    }

    fn joint(self, slot: usize) -> Vec<(u64, u64)> {
        let [a, b, c] = self.motif.payload;
        let (prefix, payload) = match slot {
            INCUMBENT => (1, vec![a, b, c, self.incumbent]),
            CHALLENGER => (1, vec![a, b, c, self.challenger]),
            _ => (0, vec![a, b, c]),
        };
        arrivals(&[self.motif.prefixes[prefix]], &payload, 0)
    }
}

#[derive(Clone, PartialEq, Eq, Serialize)]
struct Path {
    hidden: u64,
    motor: u64,
    edges: Vec<(u64, u64, u64)>,
}

impl Path {
    fn cells(&self) -> Prototype {
        Prototype {
            hidden: self.hidden,
            motor: self.motor,
        }
    }
}

type Paths = [Option<Path>; 5];

#[derive(Serialize)]
struct Checkpoint {
    stage: &'static str,
    paths: Vec<Paths>,
    topology: [usize; 4],
}

fn checkpoint(
    stage: &'static str,
    tissue: &LiveTissue,
    pools: &[RecruitmentPool],
    families: &[Family],
) -> Result<Checkpoint> {
    let network = tissue.simulation.network();
    let reader = Reader {
        network,
        pools,
        layers: tissue.layers,
        relays: tissue.relays.clone(),
        at: tissue.frame,
    };
    let mut paths = Vec::new();
    for family in families {
        let mut observed = [const { None }; 5];
        for (index, episode) in family.episodes().into_iter().enumerate() {
            let input = arrivals(&[episode.prefix], &episode.payload, 0);
            let trace = reader.trace(&input)?;
            observed[index] = prototype(network, episode, &trace).map(|path| {
                let (hidden, motor, edges) = identities(network, path);
                Path {
                    hidden,
                    motor,
                    edges,
                }
            });
        }
        paths.push(observed);
    }
    Ok(Checkpoint {
        stage,
        paths,
        topology: tissue.growth.topology_counts(),
    })
}

#[derive(Serialize)]
struct Probe {
    stage: &'static str,
    family: usize,
    inputs: Vec<(u64, u64)>,
    trace: Trace,
    exact: bool,
}

fn monitor(
    stage: &'static str,
    family: usize,
    tissue: &mut LiveTissue,
    mut inputs: Vec<(u64, u64)>,
    expected: &[Option<Prototype>],
    probes: &mut Vec<Probe>,
) -> Result<()> {
    inputs.sort_unstable();
    let (trace, _) = tissue.present(&inputs, ONLINE_FRAME_US)?;
    probes.push(Probe {
        stage,
        family,
        exact: exact(&trace, expected),
        inputs,
        trace,
    });
    Ok(())
}

fn show(tissue: &mut LiveTissue, episode: Episode, reverse: bool, interval: u64) -> Result<()> {
    let mut payload = episode.payload;
    if reverse {
        payload.reverse();
    }
    tissue.present(&arrivals(&[episode.prefix], &payload, 0), interval)?;
    Ok(())
}

fn preserves_slot(original: &Option<Path>, changed: &Option<Path>) -> bool {
    original
        .as_ref()
        .zip(changed.as_ref())
        .is_some_and(|(old, new)| {
            old.hidden == new.hidden
                && old.motor == new.motor
                && old.edges.len() == 4
                && new.edges.len() == 4
                && old
                    .edges
                    .iter()
                    .filter(|edge| new.edges.contains(edge))
                    .count()
                    == 3
        })
}

fn complete(paths: &[Paths]) -> usize {
    let hidden = paths
        .iter()
        .flat_map(|row| row.iter().flatten().map(|path| path.hidden))
        .collect::<BTreeSet<_>>();
    let motors = paths
        .iter()
        .flat_map(|row| row.iter().flatten().map(|path| path.motor))
        .collect::<BTreeSet<_>>();
    hidden.len().min(motors.len())
}

impl Scenario for RecruitedSaturatedRecombination {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_saturated_recombination"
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
        snapshot["protocol"] = json!("NERVA-Recruited-Saturated-Recombination/1");
        let context = snapshot["context"].as_object_mut().unwrap();
        for key in [
            "held_out",
            "probe_match",
            "probe_remove_relay_afferents",
            "probe_learning_enabled",
            "probe_prefix_jitter_us",
            "probe_mistiming_us",
        ] {
            context.remove(key);
        }
        context.insert(
            "training_parts".into(),
            json!([[0, [0, 1]], [0, [1, 2]], [1, [1, 2]], [1, [0, 3]]]),
        );
        context.insert(
            "training_match".into(),
            json!(["continual_pool_cover", "continual_pool_cover"]),
        );
        snapshot["sizes"][0] = json!(2 * inputs);
        snapshot["saturation"] = json!({
            "processing_slots":inputs, "motor_slots":inputs, "frame_us":ONLINE_FRAME_US,
            "replacement_evidence":match arm.name.as_str() { "three"=>3, "one"=>1, _=>0 },
            "first_outlier_exposures":1, "consecutive_exposures_per_change":REQUIRED,
            "pair_exchange":[[0,3],[0,4]], "joint_probe_spacing_us":super::super::PAYLOAD_SPACING_US,
            "checkpoint_match":"complete_pool_cover", "live_learning_enabled":true,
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
            return Err(error("unknown saturation intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (mut network, motifs, relays) = sensory_tissue(layers, seed)?;
        let used = motifs
            .iter()
            .flat_map(|motif| motif.payload)
            .collect::<BTreeSet<_>>();
        let mut spare = (0..*inputs)
            .filter(|source| !used.contains(source))
            .collect::<Vec<_>>();
        shuffle(&mut spare, &mut (seed ^ 0xDDE3_0C41_6D75_B448));
        let extra = relays.end..relays.end + motifs.len() as u64;
        for id in extra.clone() {
            network
                .add_neuron(recruited_cell(id, NeuronRole::Sensory)?)
                .map_err(fail)?;
        }
        let sources = relays
            .clone()
            .chain(extra.clone())
            .map(NeuronId)
            .collect::<Vec<_>>();
        let families = motifs
            .into_iter()
            .zip(spare)
            .zip(extra)
            .map(|((motif, incumbent), challenger)| Family {
                motif,
                incumbent,
                challenger,
            })
            .collect::<Vec<_>>();
        let (mut simulation, mut pools, growth) = start_tissue(
            layers,
            seed,
            super::super::ESTABLISHED_ARM,
            network,
            &sources,
            |rule, pools| {
                pools[0].minimum_sources = 3;
                pools[0].members.truncate(*inputs as usize);
                for pool in pools {
                    pool.match_rule = RecruitmentMatch::ContinualPoolCover;
                }
                Ok(rule)
            },
        )?;
        let evidence = if arm.name == "three" { REQUIRED } else { 1 };
        if arm.name != "fixed" {
            simulation = simulation
                .with_coincident_pool_replacement(NonZeroUsize::new(evidence).unwrap())
                .map_err(fail)?;
        }
        let mut tissue = LiveTissue {
            simulation,
            growth,
            layers,
            relays,
            frame: 0,
        };
        let mut order = (0..families.len())
            .flat_map(|family| (0..4).map(move |episode| (family, episode)))
            .collect::<Vec<_>>();
        shuffle(&mut order, &mut (seed ^ 0x4524_8DAC_CEED_689F));
        for repetition in 0..REPETITIONS {
            for &(family, index) in &order {
                show(
                    &mut tissue,
                    families[family].episodes()[index],
                    repetition % 2 == 1,
                    FRAME_US,
                )?;
            }
        }
        for pool in &mut pools {
            pool.match_rule = RecruitmentMatch::CompletePoolCover;
        }
        let before = checkpoint("initial", &tissue, &pools, &families)?;
        let fingerprint = crate::fingerprint_debug(tissue.simulation.network());
        let mut probes = Vec::new();
        for (index, family) in families.iter().enumerate() {
            let paths = before.paths[index]
                .each_ref()
                .map(|path| path.as_ref().map(Path::cells));
            monitor(
                "initial_b",
                index,
                &mut tissue,
                family.joint(INCUMBENT),
                &paths[2..4],
                &mut probes,
            )?;
            show(
                &mut tissue,
                family.episodes()[CHALLENGER],
                false,
                ONLINE_FRAME_US,
            )?;
        }
        let outlier = checkpoint("after_outlier", &tissue, &pools, &families)?;
        for family in &families {
            show(
                &mut tissue,
                family.episodes()[INCUMBENT],
                false,
                ONLINE_FRAME_US,
            )?;
        }
        let recovery = checkpoint("after_incumbent", &tissue, &pools, &families)?;
        let mut stages = Vec::new();
        for (stage, slot, alternate) in [
            ("switch_1", CHALLENGER, false),
            ("switch_2", CHALLENGER, true),
            ("switch_3", CHALLENGER, false),
            ("return_1", INCUMBENT, false),
            ("return_2", INCUMBENT, true),
            ("return_3", INCUMBENT, false),
        ] {
            for (index, family) in families.iter().enumerate() {
                show(
                    &mut tissue,
                    family.episodes()[slot],
                    alternate,
                    ONLINE_FRAME_US,
                )?;
                let paths = before.paths[index]
                    .each_ref()
                    .map(|path| path.as_ref().map(Path::cells));
                monitor(
                    stage,
                    index,
                    &mut tissue,
                    family.joint(0),
                    &paths[..2],
                    &mut probes,
                )?;
                let protected = family.episodes()[2];
                monitor(
                    stage,
                    index,
                    &mut tissue,
                    arrivals(&[protected.prefix], &protected.payload, 0),
                    &paths[2..3],
                    &mut probes,
                )?;
            }
            let stage_checkpoint = checkpoint(stage, &tissue, &pools, &families)?;
            if stage.ends_with("_3") {
                let expected_slot = if arm.name == "fixed" { INCUMBENT } else { slot };
                let stale_slot = if expected_slot == INCUMBENT {
                    CHALLENGER
                } else {
                    INCUMBENT
                };
                for (index, family) in families.iter().enumerate() {
                    let paths = &stage_checkpoint.paths[index];
                    let expected = [
                        paths[2].as_ref().map(Path::cells),
                        paths[expected_slot].as_ref().map(Path::cells),
                    ];
                    monitor(
                        "current_b",
                        index,
                        &mut tissue,
                        family.joint(expected_slot),
                        &expected,
                        &mut probes,
                    )?;
                    monitor(
                        "stale_b",
                        index,
                        &mut tissue,
                        family.joint(stale_slot),
                        &[],
                        &mut probes,
                    )?;
                }
            }
            stages.push(stage_checkpoint);
        }
        let all = [&before, &outlier, &recovery]
            .into_iter()
            .chain(&stages)
            .collect::<Vec<_>>();
        let minimum_occupancy = all
            .iter()
            .map(|checkpoint| complete(&checkpoint.paths))
            .min()
            .unwrap_or(0);
        let protected = before
            .paths
            .iter()
            .enumerate()
            .map(|(index, paths)| {
                (0..PROTECTED)
                    .filter(|&part| {
                        paths[part].is_some()
                            && all
                                .iter()
                                .all(|checkpoint| checkpoint.paths[index][part] == paths[part])
                    })
                    .count()
            })
            .sum::<usize>();
        let swaps = |from: &Checkpoint, to: &Checkpoint, old: usize, new: usize| {
            from.paths
                .iter()
                .zip(&to.paths)
                .filter(|(left, right)| {
                    preserves_slot(&left[old], &right[new])
                        && right[old].is_none()
                        && left[new].is_none()
                })
                .count()
        };
        let premature = swaps(&recovery, &stages[0], INCUMBENT, CHALLENGER)
            + swaps(&recovery, &stages[1], INCUMBENT, CHALLENGER)
            + swaps(&stages[2], &stages[3], CHALLENGER, INCUMBENT)
            + swaps(&stages[2], &stages[4], CHALLENGER, INCUMBENT);
        let last = tissue.growth.topology_counts();
        Ok(TrialMetrics {
            values: [
                ("full_slots", minimum_occupancy),
                ("protected_paths", protected),
                (
                    "single_outlier_swaps",
                    swaps(&before, &outlier, INCUMBENT, CHALLENGER),
                ),
                ("premature_switches", premature),
                (
                    "confirmed_switches",
                    swaps(&recovery, &stages[2], INCUMBENT, CHALLENGER),
                ),
                (
                    "confirmed_returns",
                    swaps(&stages[2], &stages[5], CHALLENGER, INCUMBENT),
                ),
                (
                    "live_exact",
                    probes.iter().filter(|probe| probe.exact).count(),
                ),
                ("live_probes", probes.len()),
                ("additions", last[0] - before.topology[0]),
                ("removals", last[2] - before.topology[2]),
            ]
            .into_iter()
            .map(|(key, value)| (key.into(), value as f64))
            .collect(),
            details: json!({
                "families":families,"active_slots":[inputs,inputs],"physical_cells":23*families.len(),
                "boot_fingerprint":fingerprint,"training_order":order,"simulated_time_us":tissue.frame,
                "live":probes,"checkpoints":all,"final_topology":last,
            }),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let evaluate =
            |arm: &str, outlier: usize, premature: usize, swaps: usize, turnover: usize| {
                let mut rows = records
                    .iter()
                    .filter(|row| row["job"]["intervention"] == arm)
                    .peekable();
                rows.peek().is_some()
                    && rows.all(|row| {
                        let d = &row["details"];
                        let Some(families) = d["families"].as_array() else {
                            return false;
                        };
                        let motifs = families.len();
                        let m = &row["metrics"];
                        [
                            ("full_slots", 4),
                            ("protected_paths", 3),
                            ("single_outlier_swaps", outlier),
                            ("premature_switches", premature),
                            ("confirmed_switches", swaps),
                            ("confirmed_returns", swaps),
                            ("live_exact", 17),
                            ("live_probes", 17),
                            ("additions", turnover),
                            ("removals", turnover),
                        ]
                        .iter()
                        .all(|&(key, count)| m[key].as_f64() == Some((count * motifs) as f64))
                            && d["final_topology"][1].as_u64() == Some(0)
                    })
            };
        let confirmed = evaluate("three", 0, 0, 1, 2);
        let single = evaluate("one", 1, 4, 1, 4);
        let fixed = evaluate("fixed", 0, 0, 0, 0);
        let matched = records
            .iter()
            .filter(|row| row["job"]["intervention"] != "three")
            .all(|row| {
                records.iter().any(|other| {
                    other["job"]["intervention"] == "three"
                        && row["job"]["seed"] == other["job"]["seed"]
                        && row["job"]["variant"] == other["job"]["variant"]
                        && row["details"]["boot_fingerprint"]
                            == other["details"]["boot_fingerprint"]
                })
            });
        Ok(json!({
            "status":self.name(),"passed":confirmed && single && fixed && matched && replay,
            "confirmed_switch_and_return":confirmed,"one_observation_control":single,
            "fixed_capacity_control":fixed,"matched_boot":matched,"replay_checked":replay,
        }))
    }
}
