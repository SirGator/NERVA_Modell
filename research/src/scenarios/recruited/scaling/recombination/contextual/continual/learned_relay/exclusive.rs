//! Keep useful delay bindings during live retrieval and rebind on a sensory change.

use std::{collections::BTreeMap, num::NonZeroUsize};

use super::super::{LiveTissue, Prototype, RecruitmentPool, identities};
use super::{
    FRAME_US, Family, Fitted, LIVE_MIXTURES, PROBE_RELAY_AT, Reader, RecruitedLearnedRelay,
    RelayPolicy, Trace, exact, fail, fit, prototype_at,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::core::NeuronId;
use serde::Serialize;
use serde_json::{Value, json};

mod exchange;
pub use exchange::RecruitedRelayExchange;

const ARMS: [&str; 3] = ["exclusive", "first_window", "open"];
const CONFIRMATIONS: usize = 3;
const REBIND_ROUNDS: usize = 8;
const REAFFIRM_ROUNDS: usize = 5;
const METRICS: [&str; 12] = [
    "grounded_atoms",
    "stress_exact",
    "stress_probes",
    "stress_cross_routes",
    "outlier_rebindings",
    "first_switch_window_sum",
    "first_return_window_sum",
    "switched_recall",
    "returned_recall",
    "other_prefix_stable",
    "retained_atoms",
    "preserved_other_routes",
];

pub struct RecruitedExclusiveRelay;

#[derive(Clone, Copy, PartialEq, Serialize)]
struct Contact {
    id: u64,
    relay: u64,
    delay_us: u64,
    weight: f32,
}

fn contacts(tissue: &LiveTissue, family: Family, context: usize) -> Result<Vec<Contact>> {
    Ok(tissue
        .simulation
        .network()
        .outgoing_synapses(NeuronId(family.motif.prefixes[context]))
        .map_err(fail)?
        .filter(|edge| {
            edge.is_plastic() && edge.is_enabled() && family.motif.relays.contains(&edge.post().0)
        })
        .map(|edge| Contact {
            id: edge.id().0,
            relay: edge.post().0,
            delay_us: edge.delay_us(),
            weight: edge.weight().get(),
        })
        .collect())
}

fn binding(contacts: &[Contact], family: Family, prefix: usize, target: usize) -> bool {
    matches!(contacts,[contact] if contact.relay==family.motif.relays[target]
        && contact.delay_us==family.delays[prefix])
}

fn measure_atoms(
    tissue: &LiveTissue,
    pools: &[RecruitmentPool],
    families: &[Family],
) -> Result<Vec<[Option<Prototype>; 4]>> {
    let reader = Reader {
        network: tissue.simulation.network(),
        pools,
        layers: tissue.layers,
        relays: tissue.relays.clone(),
        at: tissue.frame,
    };
    families
        .iter()
        .map(|family| {
            let mut paths = [None; 4];
            for (index, episode) in family.motif.episodes().into_iter().enumerate() {
                let input = family.probes(
                    &[(index / 2, PROBE_RELAY_AT - family.delays[index / 2])],
                    &episode.payload,
                );
                let trace = reader.trace(&input)?;
                paths[index] = prototype_at(reader.network, episode, &trace, PROBE_RELAY_AT);
            }
            Ok(paths)
        })
        .collect()
}

fn contact_snapshot(tissue: &LiveTissue, families: &[Family]) -> Result<Vec<[Vec<Contact>; 2]>> {
    families
        .iter()
        .map(|&family| Ok([contacts(tissue, family, 0)?, contacts(tissue, family, 1)?]))
        .collect()
}

fn replacement_exposure(mut family: Family, target: usize) -> [(u64, u64); 3] {
    if target == 0 {
        return family.exposure(1);
    }
    family.delays[1] = family.delays[0];
    let mut episode = family.exposure(2);
    episode[0].1 = family.motif.prefixes[0];
    episode
}

fn joint(family: Family, prefix: usize) -> Vec<(u64, u64)> {
    family.probes(
        &[(prefix, PROBE_RELAY_AT - family.delays[prefix])],
        &family.motif.payload,
    )
}

fn joint_matches(
    trace: &Trace,
    family: Family,
    target: usize,
    paths: &[Option<Prototype>; 4],
) -> bool {
    trace.relays == [(PROBE_RELAY_AT, family.motif.relays[target])]
        && exact(trace, &paths[2 * target..2 * target + 2])
}

#[derive(Serialize)]
struct Transition {
    traces: Vec<Vec<Trace>>,
    route_progress: Vec<Vec<[Vec<Contact>; 2]>>,
    first_window: Vec<Option<usize>>,
    after: Vec<Trace>,
    original_b: Vec<Trace>,
    exact: usize,
    b_stable: usize,
}

fn transition(
    tissue: &mut LiveTissue,
    families: &[Family],
    target: usize,
    atoms: &[[Option<Prototype>; 4]],
) -> Result<Transition> {
    let mut traces = Vec::new();
    let mut route_progress = Vec::new();
    let mut first_window = vec![None; families.len()];
    for round in 1..=REBIND_ROUNDS {
        let mut samples = Vec::new();
        for (index, &family) in families.iter().enumerate() {
            let (trace, _) = tissue.present(&replacement_exposure(family, target), FRAME_US)?;
            if binding(&contacts(tissue, family, 0)?, family, 0, target) {
                first_window[index].get_or_insert(round);
            }
            samples.push(trace);
        }
        traces.push(samples);
        route_progress.push(contact_snapshot(tissue, families)?);
    }
    let mut after = Vec::new();
    let mut original_b = Vec::new();
    let mut exact = 0;
    let mut b_stable = 0;
    for (index, &family) in families.iter().enumerate() {
        let (relocated, _) = tissue.present(&joint(family, 0), FRAME_US)?;
        exact += usize::from(joint_matches(&relocated, family, target, &atoms[index]));
        after.push(relocated);
        let (untouched, _) = tissue.present(&joint(family, 1), FRAME_US)?;
        b_stable += usize::from(joint_matches(&untouched, family, 1, &atoms[index]));
        original_b.push(untouched);
    }
    Ok(Transition {
        traces,
        route_progress,
        first_window,
        after,
        original_b,
        exact,
        b_stable,
    })
}

impl Scenario for RecruitedExclusiveRelay {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_exclusive_relay_recombination"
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
        let mut value = RecruitedLearnedRelay.snapshot(
            inputs,
            seed,
            &Intervention {
                name: "learned".into(),
            },
        );
        value["intervention"] = json!(arm.name);
        value["protocol"] = json!("NERVA-Recruited-Exclusive-Relay-Recombination/1");
        value["exclusive_binding"] = json!({
            "rule":arm.name,"confirmation_windows":threshold(arm),"reaffirm_rounds":REAFFIRM_ROUNDS,
            "rebind_rounds":REBIND_ROUNDS,"live_mixtures":LIVE_MIXTURES,
            "key":"source_and_conduction_delay","probe_learning_enabled":true,
            "change_stimulus":"shared_bc_payload_with_the_other_sensory_order",
        });
        let config = value["relay_learning"].as_object_mut().unwrap();
        config.remove("lesion");
        config.remove("probe_jitters_us");
        value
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
            return Err(error("unknown relay binding intervention"));
        }
        let policy = threshold(arm)
            .and_then(NonZeroUsize::new)
            .map_or(RelayPolicy::Open, RelayPolicy::Exclusive);
        let Fitted {
            mut tissue,
            pools,
            families,
            anatomy,
            order,
            ..
        } = fit(*inputs, seed, policy)?;
        let atoms = measure_atoms(&tissue, &pools, &families)?;
        let original_atoms = atoms
            .iter()
            .map(|paths| {
                paths.map(|path| path.map(|path| identities(tissue.simulation.network(), path)))
            })
            .collect::<Vec<_>>();
        let boot = contact_snapshot(&tissue, &families)?;
        let mut stress = Vec::new();
        let mut stress_exact = 0;
        for _ in 0..LIVE_MIXTURES {
            let mut round = Vec::new();
            for (index, &family) in families.iter().enumerate() {
                let (trace, _) = tissue.present(&joint(family, 0), FRAME_US)?;
                stress_exact += usize::from(joint_matches(&trace, family, 0, &atoms[index]));
                round.push(trace);
            }
            stress.push(round);
        }
        let after_stress = contact_snapshot(&tissue, &families)?;
        let stress_cross_routes = after_stress
            .iter()
            .zip(&families)
            .filter(|(state, family)| {
                state[0]
                    .iter()
                    .any(|contact| contact.relay == family.motif.relays[1])
            })
            .count();
        let mut outlier = Vec::new();
        for &family in &families {
            outlier.push(
                tissue
                    .present(&replacement_exposure(family, 1), FRAME_US)?
                    .0,
            );
        }
        let after_outlier = contact_snapshot(&tissue, &families)?;
        let outlier_rebindings = after_outlier
            .iter()
            .zip(&families)
            .filter(|(state, family)| binding(&state[0], **family, 0, 1))
            .count();
        for _ in 0..REAFFIRM_ROUNDS {
            for &family in &families {
                tissue.present(&replacement_exposure(family, 0), FRAME_US)?;
            }
        }
        let restated = contact_snapshot(&tissue, &families)?;
        let switched = transition(&mut tissue, &families, 1, &atoms)?;
        let returned = transition(&mut tissue, &families, 0, &atoms)?;
        let final_routes = contact_snapshot(&tissue, &families)?;
        let final_atoms = measure_atoms(&tissue, &pools, &families)?;
        let retained = final_atoms
            .iter()
            .zip(&original_atoms)
            .map(|(new, prior)| {
                new.iter()
                    .zip(prior)
                    .filter(|(path, before)| {
                        path.map(|path| identities(tissue.simulation.network(), path))
                            .as_ref()
                            == before.as_ref()
                            && path.is_some()
                    })
                    .count()
            })
            .sum::<usize>();
        let preserved_other=boot.iter().zip(&final_routes).filter(|(initial,after)| {
            matches!((&initial[1][..],&after[1][..]),([a],[b]) if a.id==b.id && a.relay==b.relay && a.delay_us==b.delay_us)
        }).count();
        let exact_sum =
            |transition: &Transition| transition.first_window.iter().flatten().sum::<usize>();
        Ok(TrialMetrics {
            values: [
                ("grounded_atoms", atoms.iter().flatten().flatten().count()),
                ("stress_exact", stress_exact),
                ("stress_probes", LIVE_MIXTURES * families.len()),
                ("stress_cross_routes", stress_cross_routes),
                ("outlier_rebindings", outlier_rebindings),
                ("first_switch_window_sum", exact_sum(&switched)),
                ("first_return_window_sum", exact_sum(&returned)),
                ("switched_recall", switched.exact),
                ("returned_recall", returned.exact),
                ("other_prefix_stable", switched.b_stable + returned.b_stable),
                ("retained_atoms", retained),
                ("preserved_other_routes", preserved_other),
            ]
            .into_iter()
            .map(|(key, value)| (key.into(), value as f64))
            .collect::<BTreeMap<_, _>>(),
            details: json!({
                "families":families,"anatomy":anatomy,"order":order,"atoms":atoms,
                "original_path_ids":original_atoms,"boot":boot,"stress":stress,"after_stress":after_stress,
                "outlier":outlier,"after_outlier":after_outlier,"restated":restated,
                "switch":switched,"return":returned,"final_routes":final_routes,"final_atoms":final_atoms,
                "physical_cells":22*families.len(),"end_time_us":tissue.frame,
            }),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, check: fn(&Value, usize) -> bool| {
            let mut rows = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            rows.peek().is_some()
                && rows.all(|row| {
                    row["details"]["families"]
                        .as_array()
                        .is_some_and(|families| check(&row["metrics"], families.len()))
                })
        };
        fn protected(m: &Value, n: usize, windows: usize, outliers: usize) -> bool {
            [
                ("grounded_atoms", 4),
                ("stress_exact", LIVE_MIXTURES),
                ("stress_cross_routes", 0),
                ("outlier_rebindings", outliers),
                ("first_switch_window_sum", windows),
                ("first_return_window_sum", windows),
                ("switched_recall", 1),
                ("returned_recall", 1),
                ("other_prefix_stable", 2),
                ("retained_atoms", 4),
                ("preserved_other_routes", 1),
            ]
            .into_iter()
            .all(|(key, quantity)| m[key].as_f64() == Some((quantity * n) as f64))
        }
        let exclusive = all("exclusive", |m, n| protected(m, n, CONFIRMATIONS, 0));
        let fast = all("first_window", |m, n| protected(m, n, 1, 1));
        let open = all("open", |m, n| {
            m["stress_exact"].as_f64() == Some((4 * n) as f64)
                && m["stress_cross_routes"].as_f64() == Some(n as f64)
        });
        let matched = records
            .iter()
            .filter(|row| row["job"]["intervention"] != "exclusive")
            .all(|row| {
                records.iter().any(|other| {
                    other["job"]["intervention"] == "exclusive"
                        && other["job"]["seed"] == row["job"]["seed"]
                        && other["job"]["variant"] == row["job"]["variant"]
                        && other["details"]["anatomy"] == row["details"]["anatomy"]
                        && other["details"]["atoms"] == row["details"]["atoms"]
                })
            });
        Ok(json!({
            "status":self.name(),"passed":exclusive&&fast&&open&&matched&&replay,
            "stable_active_recall_and_rebinding":exclusive,"first_window_control":fast,
            "open_route_control":open,"matched_anatomy_and_boot_outputs":matched,"replay_checked":replay,
        }))
    }
}

fn threshold(arm: &Intervention) -> Option<usize> {
    match arm.name.as_str() {
        "exclusive" => Some(CONFIRMATIONS),
        "first_window" => Some(1),
        _ => None,
    }
}
