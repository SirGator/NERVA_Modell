//! Selective relearning under a saturated local forecast footprint.

use std::{collections::BTreeMap, num::NonZeroUsize};

use super::{
    CURRENT_ONSET_US, ESTABLISHED_ARM, Layers, MOTOR_LATENCY_US, Network, OLD_PROBE_ONSETS_US,
    Probe, ProbeTiming, Probes, RecruitedContextGrowth, SEQUENCES, SETTLE_US, STIMULUS_INTERVAL_US,
    TRANSITION_DELAY_US, TrainingClock, WINDOW_US, forecast_cell, grounded, growth_config, install,
    probe, shuffled_cues, sites, start_configured,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::core::SimTime;
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 3] = ["three_observations", "first_observation", "fixed_quota"];
const ORIGINAL: [usize; 4] = [4, 5, 6, 7];
const SWITCHED: [usize; 4] = [6, 5, 4, 7];
const SWITCH_SWEEPS: usize = 12;
const CHECKPOINTS: [usize; 5] = [1, 2, 3, 8, SWITCH_SWEEPS];
const QUIET_US: u64 = 2_000_000;
const METRICS: [&str; 17] = [
    "grounded_cues",
    "retained_cues",
    "initial_hits",
    "outlier_hits",
    "quiet_hits",
    "switch_hits",
    "return_hits",
    "outlier_contact_changes",
    "premature_contact_changes",
    "switch_contact_changes",
    "return_contact_changes",
    "switch_final_support",
    "return_final_support",
    "unchanged_hits_minimum",
    "retained_path_ids",
    "largest_delay_footprint",
    "native_controls",
];

pub struct RecruitedContextReplacement;

#[derive(Clone, Copy, PartialEq, Serialize)]
struct Path {
    id: u64,
    source: u64,
    weight: f32,
}

#[derive(Default, Serialize)]
struct Contacts {
    short: Option<Path>,
    long: Option<Path>,
}

struct Reference<'a> {
    layers: Layers,
    cues: &'a [[u64; 2]],
    motors: &'a [Option<u64>],
    timing: &'a ProbeTiming<'a>,
}

impl Reference<'_> {
    fn target(&self, cue: usize) -> Option<u64> {
        self.motors[cue].map(|id| forecast_cell(self.layers, id))
    }
}

#[derive(Serialize)]
struct Checkpoint {
    stage: &'static str,
    sweep: usize,
    at_us: u64,
    responses: Vec<Probe>,
    targets: [Contacts; 4],
    hits: usize,
    unchanged_hits: usize,
    stale_hits: usize,
    controls_match: bool,
    largest_slot: usize,
}

impl Checkpoint {
    fn changed_long(&self, earlier: &Self) -> usize {
        self.targets
            .iter()
            .zip(&earlier.targets)
            .filter(|(now, old)| now.long.map(|x| x.id) != old.long.map(|x| x.id))
            .count()
    }

    fn retained_paths(&self, earlier: &Self) -> usize {
        let short = self
            .targets
            .iter()
            .zip(&earlier.targets)
            .filter(|(now, old)| now.short.map(|x| x.id) == old.short.map(|x| x.id))
            .count();
        let unaffected_long = [1, 3]
            .into_iter()
            .filter(|&i| {
                self.targets[i].long.map(|x| x.id) == earlier.targets[i].long.map(|x| x.id)
            })
            .count();
        short + unaffected_long
    }

    fn verified_long(&self, expected: &[usize; 4], reference: &Reference<'_>) -> usize {
        expected
            .iter()
            .enumerate()
            .filter(|&(row, &target)| {
                self.targets[target - 4].long.is_some_and(|path| {
                    Some(path.source) == reference.motors[row / 2] && path.weight > 0.0
                })
            })
            .count()
    }
}

fn checkpoint(
    network: &Network,
    reference: &Reference<'_>,
    at_us: u64,
    stage: &'static str,
    sweep: usize,
    expected: [usize; 4],
) -> Result<Checkpoint> {
    let mut row = Checkpoint {
        stage,
        sweep,
        at_us,
        responses: Vec::new(),
        targets: std::array::from_fn(|_| Contacts::default()),
        hits: 0,
        unchanged_hits: 0,
        stale_hits: 0,
        controls_match: true,
        largest_slot: 0,
    };
    for edge in network.synapses().filter(|edge| edge.is_plastic()) {
        let delay = edge.delay_us();
        if [
            TRANSITION_DELAY_US,
            TRANSITION_DELAY_US + STIMULUS_INTERVAL_US,
        ]
        .contains(&delay)
            && (4 * reference.layers.inputs..5 * reference.layers.inputs).contains(&edge.post().0)
        {
            let footprint = network
                .incoming_synapse_ids(edge.post())
                .iter()
                .filter_map(|&id| network.synapse(id))
                .filter(|edge| edge.is_plastic() && edge.delay_us() == delay)
                .count();
            row.largest_slot = row.largest_slot.max(footprint);
            if let Some(position) = ORIGINAL
                .iter()
                .position(|&cue| reference.target(cue) == Some(edge.post().0))
            {
                let contact = Path {
                    id: edge.id().0,
                    source: edge.pre().0,
                    weight: edge.weight().get(),
                };
                if delay == TRANSITION_DELAY_US {
                    row.targets[position].short = Some(contact);
                } else {
                    row.targets[position].long = Some(contact);
                }
            }
        }
    }
    let previous = if expected == ORIGINAL {
        SWITCHED
    } else {
        ORIGINAL
    };
    for (case, successor) in expected.into_iter().enumerate() {
        let old = case / 2;
        let current = 2 + case % 2;
        for onset in OLD_PROBE_ONSETS_US {
            let observed = probe(
                network,
                reference.timing,
                reference.layers,
                at_us,
                &[
                    (onset, reference.cues[old]),
                    (CURRENT_ONSET_US, reference.cues[current]),
                ],
            )?;
            let motors =
                reference.motors[old]
                    .zip(reference.motors[current])
                    .map(|(old, current)| {
                        [
                            (onset + MOTOR_LATENCY_US, old),
                            (CURRENT_ONSET_US + MOTOR_LATENCY_US, current),
                        ]
                    });
            row.controls_match &= observed.settled
                && observed.motor_anchors(reference.layers)
                && motors
                    .as_ref()
                    .is_some_and(|motors| observed.motors == motors);
            if observed.exact(reference.layers, reference.target(successor)) {
                row.hits += 1;
                row.unchanged_hits += usize::from(case % 2 == 1);
            }
            if previous[case] != successor
                && observed.exact(reference.layers, reference.target(previous[case]))
            {
                row.stale_hits += 1;
            }
            row.responses.push(observed);
        }
    }
    Ok(row)
}

impl Scenario for RecruitedContextReplacement {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_context_replacement"
    }

    fn default_config(&self) -> u64 {
        RecruitedContextGrowth.default_config()
    }

    fn set_parameter(&self, config: &mut u64, key: &str, value: &Value) -> Result<()> {
        RecruitedContextGrowth.set_parameter(config, key, value)
    }

    fn validate(&self, config: &u64) -> Result<()> {
        RecruitedContextGrowth.validate(config)
    }

    fn snapshot(&self, config: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = RecruitedContextGrowth.snapshot(config, seed, arm);
        snapshot["protocol"] = json!("NERVA-Recruited-Context-Replacement/1");
        snapshot["formation"]["candidates_per_delay"] = json!(1);
        snapshot["formation"]["replacement_evidence"] =
            json!(replacement_threshold(&arm.name).map(NonZeroUsize::get));
        snapshot["schedule"] = json!({
            "original_successors": ORIGINAL, "switched_successors": SWITCHED,
            "original_sweeps": SEQUENCES, "outlier_sweeps": 1, "quiet_us": QUIET_US,
            "reaffirmation_sweeps": 1, "adaptation_sweeps_per_change": SWITCH_SWEEPS,
            "checkpoints": CHECKPOINTS,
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
            return Err(error("unknown context replacement intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (cues, order_seed) = shuffled_cues(layers, seed);
        let sites = sites(layers, false);
        let (mut simulation, pools, mut development) =
            start_configured(layers, seed, ESTABLISHED_ARM, |rule, _| Ok(rule))?;
        install(&mut simulation, layers, &sites, None)?;
        simulation = simulation
            .with_confirmed_growth(growth_config(layers, &sites, 1))
            .map_err(super::fail)?;
        if let Some(observations) = replacement_threshold(&arm.name) {
            simulation = simulation
                .with_confirmed_growth_replacement(observations)
                .map_err(super::fail)?;
        }
        let mut clock = TrainingClock::new(seed);
        clock.ground(&mut simulation, &mut development, &cues)?;
        let probes = Probes {
            layers,
            timing: ProbeTiming {
                pools: &pools,
                window_us: WINDOW_US,
                mixed_offset_us: 0,
            },
        };
        let learned = grounded(&probes, simulation.network(), clock.time + SETTLE_US, &cues)?;
        let reference = Reference {
            layers,
            cues: &cues,
            motors: &learned,
            timing: &probes.timing,
        };

        let mut settled = true;
        let order = if order_seed % 2 == 0 {
            [0, 2, 1, 3]
        } else {
            [2, 0, 3, 1]
        };
        let mut sweep = |clock: &mut TrainingClock,
                         simulation: &mut _,
                         development: &mut _,
                         successors: [usize; 4]|
         -> Result<()> {
            for case in order {
                let episode = [case / 2, 2 + case % 2, successors[case]];
                settled &= clock.sequence(simulation, development, &cues, &episode)?;
            }
            Ok(())
        };
        for _ in 0..SEQUENCES {
            sweep(&mut clock, &mut simulation, &mut development, ORIGINAL)?;
        }
        let initial = checkpoint(
            simulation.network(),
            &reference,
            clock.time + SETTLE_US,
            "initial",
            SEQUENCES,
            ORIGINAL,
        )?;
        sweep(&mut clock, &mut simulation, &mut development, SWITCHED)?;
        let outlier = checkpoint(
            simulation.network(),
            &reference,
            clock.time + SETTLE_US,
            "outlier",
            1,
            ORIGINAL,
        )?;
        clock.time += QUIET_US;
        development.advance(&mut simulation, SimTime(clock.time))?;
        let quiet = checkpoint(
            simulation.network(),
            &reference,
            clock.time + SETTLE_US,
            "quiet",
            0,
            ORIGINAL,
        )?;
        sweep(&mut clock, &mut simulation, &mut development, ORIGINAL)?;

        let mut transitions = Vec::new();
        for (stage, successors) in [("switch", SWITCHED), ("return", ORIGINAL)] {
            for done in 1..=SWITCH_SWEEPS {
                sweep(&mut clock, &mut simulation, &mut development, successors)?;
                if CHECKPOINTS.contains(&done) {
                    transitions.push(checkpoint(
                        simulation.network(),
                        &reference,
                        clock.time + SETTLE_US,
                        stage,
                        done,
                        successors,
                    )?);
                }
            }
        }

        let switch = &transitions[CHECKPOINTS.len() - 1];
        let returned = &transitions[2 * CHECKPOINTS.len() - 1];
        let short_and_unaffected = transitions
            .iter()
            .chain([&outlier, &quiet])
            .map(|state| state.retained_paths(&initial))
            .min()
            .unwrap_or_default();
        let unchanged = transitions
            .iter()
            .chain([&initial, &outlier, &quiet])
            .map(|state| state.unchanged_hits)
            .min()
            .unwrap_or_default();
        let max_slot = transitions
            .iter()
            .chain([&initial, &outlier, &quiet])
            .map(|state| state.largest_slot)
            .max()
            .unwrap_or_default();
        let retained = grounded(&probes, simulation.network(), clock.time + SETTLE_US, &cues)?;
        let native_controls = settled
            && transitions
                .iter()
                .chain([&initial, &outlier, &quiet])
                .all(|state| state.controls_match);
        let counts = [
            learned.iter().flatten().count(),
            super::super::super::maintained(&learned, &retained),
            initial.hits,
            outlier.hits,
            quiet.hits,
            switch.hits,
            returned.hits,
            outlier.changed_long(&initial),
            transitions[1].changed_long(&initial),
            switch.changed_long(&initial),
            returned.changed_long(switch),
            switch.verified_long(&SWITCHED, &reference),
            returned.verified_long(&ORIGINAL, &reference),
            unchanged,
            short_and_unaffected,
            max_slot,
            usize::from(native_controls),
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(counts)
                .map(|(key, value)| (key.into(), value as f64))
                .collect::<BTreeMap<_, _>>(),
            details: json!({"grounded": learned,"retained": retained,"cue_pairs": cues,
                "episode_order": order, "initial":initial,"outlier":outlier,"quiet":quiet,"transitions":transitions}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, verify: fn(&Value, &Value) -> bool| {
            let mut rows = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            rows.peek().is_some() && rows.all(|row| verify(&row["metrics"], &row["details"]))
        };
        let common = !records.is_empty()
            && records.iter().all(|row| {
                let m = &row["metrics"];
                [
                    ("initial_hits", 12.0),
                    ("grounded_cues", 8.0),
                    ("retained_cues", 8.0),
                    ("unchanged_hits_minimum", 6.0),
                    ("retained_path_ids", 6.0),
                    ("largest_delay_footprint", 1.0),
                    ("native_controls", 1.0),
                ]
                .iter()
                .all(|(k, v)| m[k].as_f64() == Some(*v))
            });
        let selective = all("three_observations", |m, d| {
            [
                ("outlier_hits", 12.0),
                ("quiet_hits", 12.0),
                ("switch_hits", 12.0),
                ("return_hits", 12.0),
                ("outlier_contact_changes", 0.0),
                ("premature_contact_changes", 0.0),
                ("switch_contact_changes", 2.0),
                ("return_contact_changes", 2.0),
                ("switch_final_support", 4.0),
                ("return_final_support", 4.0),
            ]
            .iter()
            .all(|(k, v)| m[k].as_f64() == Some(*v))
                && ["switch", "return"].into_iter().all(|stage| {
                    [(3, 6), (8, 12)].into_iter().all(|(sweep, hits)| {
                        d["transitions"].as_array().is_some_and(|checkpoints| {
                            checkpoints.iter().any(|checkpoint| {
                                checkpoint["stage"] == stage
                                    && checkpoint["sweep"] == sweep
                                    && checkpoint["hits"] == hits
                                    && checkpoint["stale_hits"] == 0
                            })
                        })
                    })
                })
        });
        let outlier_control = all("first_observation", |m, _| {
            m["outlier_contact_changes"].as_f64() == Some(2.0)
                && m["outlier_hits"].as_f64() == Some(6.0)
                && m["quiet_hits"].as_f64() == Some(6.0)
        });
        let fixed_control = all("fixed_quota", |m, _| {
            m["switch_hits"].as_f64() == Some(6.0)
                && m["switch_contact_changes"].as_f64() == Some(0.0)
                && m["switch_final_support"].as_f64() == Some(2.0)
                && m["outlier_hits"].as_f64() == Some(12.0)
        });
        Ok(
            json!({"status":self.name(),"passed":replay && common && selective && outlier_control && fixed_control,
            "replay_checked":replay,"retention_controls":common,"selective_replacement":selective,
            "first_observation_control":outlier_control,"fixed_quota_control":fixed_control}),
        )
    }
}

fn replacement_threshold(arm: &str) -> Option<NonZeroUsize> {
    match arm {
        "three_observations" => NonZeroUsize::new(3),
        "first_observation" => NonZeroUsize::new(1),
        _ => None,
    }
}
