//! Replay archived RGB contrasts on the regular visual VM model, without a guest or keyboard.
//! Input numbers index pictures only. Neither labels nor an expected action enter Model.

use nerva::{core::Polarity, learning::WeightUpdateMode};
use nerva_qemu::capture::Frame;
use nerva_vm::{
    Result,
    model::{
        Architecture, LearningRule, Model, ModelConfig, SensorConfig, SensorMode, SpikeCoding,
        sensory::placement::{Placement, Projection},
    },
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::io;

#[path = "visual_placement/cells.rs"]
mod cells;
#[path = "visual_placement/interference.rs"]
mod interference;
#[path = "visual_placement/rules.rs"]
mod rules;

#[derive(Clone, Copy, Deserialize, Serialize)]
enum Rule {
    Automatic,
    Pair,
    Three,
    ThreeAccumulated,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    architecture: Architecture,
    rule: Rule,
    neuromodulation: bool,
    #[serde(default)]
    reset_release: bool,
    #[serde(default)]
    transfer_cells: bool,
    #[serde(default)]
    rule_probes: Option<Vec<usize>>,
    #[serde(default)]
    interference: Option<interference::Trial>,
    pictures: Vec<Vec<u8>>,
    lessons: Vec<usize>,
}

fn frame(gray: &[u8]) -> Result<Frame> {
    Frame::new(32, 32, gray.iter().flat_map(|&v| [v; 3]).collect())
}

fn graph(model: &Model) -> Result<Value> {
    let net = model.network();
    let cells = model.processing_ids();
    let mut edges = Vec::new();
    for e in net.synapses() {
        let n = net.neuron(e.pre()).ok_or("missing source")?;
        edges.push((
            e.id().0,
            e.pre().0,
            e.post().0,
            e.delay_us(),
            n.polarity() == Polarity::Inhibitory,
            e.is_enabled() && e.is_plastic(),
        ));
    }
    Ok(
        json!({"processing":cells.iter().map(|n|n.0).collect::<Vec<_>>(),
        "visual":model.sensor_config().channels(),"edges":edges}),
    )
}

fn weights(model: &Model) -> Vec<u32> {
    model
        .network()
        .synapses()
        .map(|e| e.weight().get().to_bits())
        .collect()
}

fn panel(state: &Model, pictures: &[Frame]) -> Result<Vec<Value>> {
    let mut trials = Vec::new();
    for picture in pictures {
        let mut trial = state.diagnostic_fork()?;
        let step = trial.step(picture)?;
        if step.weight_changes != 0
            || !step.formed.is_empty()
            || !step.pruned.is_empty()
            || step.homeostasis_changes != 0
            || step.action_copy_arrivals != 0
        {
            return Err("unmatched learning or action feedback during observation".into());
        }
        trials.push(json!({"input":step.sensory_spikes,"core":step.core_events,
             "motor":step.motor_events.iter().map(|p|(p.channel,p.at_us)).collect::<Vec<_>>(),
             "keys":step.keys.iter().map(|key|key.channel()).collect::<Vec<_>>(),
             "start":step.start_us,"end":step.end_us}));
    }
    Ok(trials)
}

fn measure(state: &Model, pictures: &[Frame], report: Value, wait: bool) -> Result<Value> {
    let mut result =
        json!({"trials":panel(state,pictures)?,"weights":weights(state),"report":report});
    if wait {
        // The last two training frames are black. At those boundaries
        // compare early retrieval to one and five seconds of total rest.
        let dark = frame(&[0; 1024])?;
        let mut resting = state.diagnostic_fork()?;
        let mut quiet = Vec::new();
        for i in 3..=100 {
            let step = resting.step(&dark)?;
            if step.sensory_spikes != 0 || step.weight_changes != 0 || step.homeostasis_changes != 0
            {
                return Err("unmatched input or learning during the pause".into());
            }
            quiet.push((step.core_events.len(), step.motor_spikes));
            if i == 20 || i == 100 {
                if weights(&resting) != weights(state) {
                    return Err("different weights after a frozen pause".into());
                }
                result[i.to_string()] = json!(panel(&resting, pictures)?);
            }
        }
        result["rest"] = json!(quiet);
    }
    Ok(result)
}

/// Keep the entire learned neural state except for the weights of one projection.
/// Only used within the same model's fixed graph, before and after the exposures.
fn restore(initial: &Model, learned: &Model, projection: &str) -> Result<(Model, usize)> {
    let mut copy = learned.diagnostic_fork()?;
    copy.freeze()?;
    let visual = initial.sensor_config().channels() as u64;
    let mut changed = 0;
    for edge in initial.network().synapses() {
        let after = learned.network().synapse(edge.id()).ok_or("lost contact")?;
        if (edge.pre(), edge.post(), edge.delay_us())
            != (after.pre(), after.post(), after.delay_us())
        {
            return Err("different connectivity after training".into());
        }
        let target = if edge.pre().0 < visual {
            "visual"
        } else if initial.processing_ids().binary_search(&edge.post()).is_ok() {
            "inner"
        } else {
            "motor"
        };
        if (target == projection || projection == "all") && edge.weight() != after.weight() {
            copy.diagnostic_synapse_weight(edge.id(), edge.weight().get())?;
            changed += 1;
        }
    }
    Ok((copy, changed))
}

/// Start a fresh pool with each contact's own parameters on an already frozen
/// copy. Keep the trajectories of the parent and of its matched control intact.
fn fresh_copy(state: &Model) -> Result<(Model, Value)> {
    let mut copy = state.diagnostic_fork()?;
    let profiles: Vec<_> = state
        .network()
        .synapses()
        .filter_map(|s| s.short_term_config().map(|cfg| (s.id(), Some(cfg))))
        .collect();
    copy.diagnostic_contact_release(&profiles)?;
    let mut entries = Vec::new();
    let mut changed = 0;
    for edge in state.network().synapses() {
        let found = copy
            .network()
            .synapse(edge.id())
            .ok_or("lost contact on release reset")?;
        let mut expected = edge.clone();
        if let Some((cfg, old)) = edge.short_term() {
            expected.set_short_term(Some(cfg))?;
            let (_, new) = found.short_term().ok_or("lost release dynamics")?;
            entries.push((
                edge.id().0,
                [
                    cfg.utilization,
                    cfg.facilitation_increment,
                    cfg.recovery_tau_us,
                    cfg.facilitation_tau_us,
                ]
                .map(f32::to_bits),
                [old, new].map(|s| {
                    (
                        s.resources.to_bits(),
                        s.utilization.to_bits(),
                        s.updated_at.map(|t| t.0),
                    )
                }),
            ));
            changed += usize::from(old != new);
        }
        if &expected != found {
            return Err("unrelated change during release reset".into());
        }
    }
    if profiles.is_empty() && !copy.same_replay_state(state) {
        return Err("empty release reset changed the model".into());
    }
    Ok((copy, json!({"changed":changed,"contacts":entries})))
}

fn fresh_release(state: &Model, pictures: &[Frame]) -> Result<Value> {
    let (copy, report) = fresh_copy(state)?;
    measure(&copy, pictures, report, true)
}

fn run(
    model: &Model,
    pictures: &[Frame],
    lessons: &[usize],
    learn: bool,
    reset_release: bool,
) -> Result<(Value, Model)> {
    let mut current = model.diagnostic_fork()?;
    if !learn {
        current.freeze()?;
    }
    let mut history = Vec::new();
    for &idx in lessons {
        let picture = pictures.get(idx).ok_or("unavailable image")?;
        let step = current.step(picture)?;
        history.push((
            step.sensory_spikes,
            step.core_events.len(),
            step.motor_spikes,
            step.weight_changes,
        ));
    }
    let before = current.diagnostic_fork()?;
    let mut plans = serde_json::Map::new();
    let mut fresh = serde_json::Map::new();
    let rotate = Placement::Rotate(current.config().seed);
    for (name, side, mode) in [
        ("reference", Projection::Visual, Placement::Unchanged),
        ("rotate_visual", Projection::Visual, rotate),
        ("rotate_inner", Projection::Recurrent, rotate),
        ("mean_visual", Projection::Visual, Placement::Mean),
        ("mean_inner", Projection::Recurrent, Placement::Mean),
    ] {
        let (state, report) = current.diagnostic_placement_fork(side, mode)?;
        if mode == Placement::Unchanged {
            let mut reference = current.diagnostic_fork()?;
            reference.freeze()?;
            if !reference.same_replay_state(&state) {
                return Err("different frozen control".into());
            }
            if reset_release {
                fresh.insert(name.to_string(), fresh_release(&state, pictures)?);
            }
        }
        plans.insert(
            name.to_string(),
            measure(
                &state,
                pictures,
                json!(report),
                mode == Placement::Unchanged,
            )?,
        );
    }
    if learn {
        for projection in ["visual", "inner", "motor", "all"] {
            let (state, changed) = restore(model, &current, projection)?;
            if reset_release && projection == "all" {
                fresh.insert("reset_all".to_owned(), fresh_release(&state, pictures)?);
            }
            plans.insert(
                format!("reset_{projection}"),
                measure(
                    &state,
                    pictures,
                    json!({"changed":changed}),
                    projection == "all",
                )?,
            );
        }
    }
    if !before.same_replay_state(&current) {
        return Err("the probes disturbed the original model".into());
    }
    let mut result = json!({"history":history,"plans":plans});
    if reset_release {
        result["fresh"] = Value::Object(fresh);
    }
    Ok((result, current))
}

fn observe(data: Job) -> Result<Value> {
    if data.transfer_cells && (!data.reset_release || data.neuromodulation) {
        return Err(
            "cell comparisons require release controls and inactive neuromodulation".into(),
        );
    }
    let pictures = data
        .pictures
        .iter()
        .map(|p| frame(p))
        .collect::<Result<Vec<_>>>()?;
    if pictures.is_empty()
        || data.lessons.len() < 3
        || data.lessons.iter().rev().take(2).any(|&i| {
            pictures
                .get(i)
                .is_none_or(|p| p.rgb().iter().any(|&b| b != 0))
        })
    {
        return Err("need an exposure sequence followed by two black frames".into());
    }
    let rule = match data.rule {
        Rule::Automatic => LearningRule::Automatic,
        Rule::Pair => LearningRule::PairStdp,
        Rule::Three => LearningRule::ThreeFactor,
        Rule::ThreeAccumulated => LearningRule::ThreeFactorAccumulated,
    };
    let cfg = ModelConfig {
        seed: data.seed,
        architecture: data.architecture,
        neuromodulation: data.neuromodulation,
        processing_neurons: 256,
        learning: true,
        homeostasis: false,
        development: false,
        feedback: false,
        ..ModelConfig::default()
    };
    let sensor = SensorConfig {
        resolution: 16,
        mode: SensorMode::Rgb,
        coding: SpikeCoding::Deterministic,
        max_rate_hz: 120.0,
    };
    let model = match data
        .interference
        .as_ref()
        .and_then(|trial| trial.layout.as_ref())
    {
        Some(plan) => Model::with_hemispheres(cfg, sensor, rule, plan)?,
        None => Model::with_sensor_and_learning(cfg, sensor, rule)?,
    };
    let active = model.diagnostic_learning_rule();
    let expected_three = match data.rule {
        Rule::Automatic => data.architecture == Architecture::Hippocampal || data.neuromodulation,
        Rule::Pair => false,
        Rule::Three | Rule::ThreeAccumulated => true,
    };
    if active.three_factor_config().is_some() != expected_three
        || (active.weight_update_mode() == WeightUpdateMode::Accumulated)
            != matches!(data.rule, Rule::ThreeAccumulated)
    {
        return Err("wrong native learning or publication rule".into());
    }
    let mut result = json!({"seed":data.seed,"architecture":data.architecture,"graph":graph(&model)?,
              "sensor":model.sensor_config(),"config":model.config(),"rule":data.rule,"initial":weights(&model)});
    if let Some(trial) = data.interference {
        if data.reset_release || data.transfer_cells || data.rule_probes.is_some() {
            return Err("select only one study on a visual model".into());
        }
        result["interference"] = trial.observe(&model, &pictures, &data.lessons)?;
        return Ok(result);
    }
    if let Some(probes) = data.rule_probes {
        if data.reset_release || data.transfer_cells {
            return Err("select only one study on a visual model".into());
        }
        result["assay"] = rules::observe(model, &pictures, &data.lessons, &probes)?;
        return Ok(result);
    }
    let (frozen, left) = run(&model, &pictures, &data.lessons, false, data.reset_release)?;
    let (learned, right) = run(&model, &pictures, &data.lessons, true, data.reset_release)?;
    result["frozen"] = frozen;
    result["learned"] = learned;
    if data.transfer_cells {
        let (reset, _) = restore(&model, &right, "all")?;
        result["cells"] = cells::observe(&left, &reset, &pictures)?;
    }
    Ok(result)
}

fn main() -> Result<()> {
    let job: Job = serde_json::from_reader(io::stdin().lock())?;
    serde_json::to_writer(io::stdout().lock(), &observe(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    pub(super) fn sample() -> Job {
        let mut input = vec![0; 1024];
        input[256..304].fill(200);
        Job {
            seed: 31610,
            architecture: Architecture::Cortical,
            rule: Rule::Pair,
            neuromodulation: false,
            reset_release: false,
            transfer_cells: false,
            rule_probes: None,
            interference: None,
            pictures: vec![input, vec![0; 1024]],
            lessons: vec![0, 0, 1, 1],
        }
    }

    #[test]
    fn rejects_bad_indices_dimensions_and_missing_rest() {
        for sequence in [vec![1, 1], vec![0, 1, 0], vec![99, 1, 1]] {
            assert!(
                observe(Job {
                    lessons: sequence,
                    ..sample()
                })
                .is_err()
            );
        }
        let mut job = sample();
        job.pictures[0].pop();
        assert!(observe(job).is_err());
    }

    #[test]
    fn cell_probe_compares_both_histories_at_the_same_instant() -> Result<()> {
        assert!(
            observe(Job {
                transfer_cells: true,
                ..sample()
            })
            .is_err()
        );
        let mut job = sample();
        job.transfer_cells = true;
        job.reset_release = true;
        job.architecture = Architecture::Hippocampal;
        let z = observe(job)?;
        for pools in ["observed", "fresh"] {
            for (to, from) in [("frozen", "reset"), ("reset", "frozen")] {
                let tests = &z["cells"][pools][to];
                let donor = &z["cells"][pools][from]["aligned"];
                assert_eq!(tests["all"]["states"], donor["states"]);
                assert_eq!(tests["all"]["states"].as_array().unwrap().len(), 361);
                assert_eq!(
                    tests["core"]["trials"][0]["core"],
                    tests["all"]["trials"][0]["core"]
                );
                if pools == "fresh" {
                    assert_eq!(tests["all"]["trials"], donor["trials"]);
                }
            }
        }
        Ok(())
    }

    #[test]
    fn release_is_optional_and_resets_only_the_pool() -> Result<()> {
        for architecture in [Architecture::Cortical, Architecture::Hippocampal] {
            let baseline = observe(Job {
                architecture,
                ..sample()
            })?;
            let mut observed = observe(Job {
                architecture,
                reset_release: true,
                ..sample()
            })?;
            for name in ["frozen", "learned"] {
                let fresh = observed[name]
                    .as_object_mut()
                    .unwrap()
                    .remove("fresh")
                    .unwrap();
                for (plan, data) in fresh.as_object().unwrap() {
                    let original = &baseline[name]["plans"][plan];
                    assert_eq!(original["weights"], data["weights"]);
                    let entries = data["report"]["contacts"].as_array().unwrap();
                    if architecture == Architecture::Cortical {
                        assert!(entries.is_empty());
                        for k in ["trials", "20", "100", "rest"] {
                            assert_eq!(original[k], data[k]);
                        }
                    } else {
                        assert!(!entries.is_empty());
                        assert!(data["report"]["changed"].as_u64().unwrap() > 0);
                        for e in entries {
                            assert_eq!(e[2][1], json!([1.0_f32.to_bits(), e[1][0], null]));
                        }
                    }
                }
            }
            assert_eq!(baseline, observed);
        }
        Ok(())
    }

    #[test]
    fn restore_only_one_path_and_hold_weights_during_silence() -> Result<()> {
        let z = observe(sample())?;
        let learned = &z["learned"]["plans"];
        let initial = &z["initial"];
        assert_eq!(&z["frozen"]["plans"]["reference"]["weights"], initial);
        assert_eq!(&learned["reset_all"]["weights"], initial);
        let reference = &learned["reference"];
        assert_ne!(&reference["weights"], initial);
        for (i, e) in z["graph"]["edges"].as_array().unwrap().iter().enumerate() {
            let key = if e[1].as_u64().unwrap() < 768 {
                "visual"
            } else if e[2].as_u64().unwrap() < 1024 {
                "inner"
            } else {
                "motor"
            };
            for mode in ["visual", "inner", "motor"] {
                let expected = if key == mode {
                    initial
                } else {
                    &reference["weights"]
                };
                assert_eq!(learned[format!("reset_{mode}")]["weights"][i], expected[i]);
            }
        }
        for k in ["reference", "reset_all"] {
            let plan = &learned[k];
            assert_eq!(plan["rest"].as_array().unwrap().len(), 98);
            for (name, t) in [("trials", 200001), ("20", 1100001), ("100", 5100001)] {
                assert_eq!(plan[name][0]["start"], t);
                assert_eq!(plan[name][1]["input"], 0);
                assert_eq!(plan[name][0]["input"], reference["trials"][0]["input"]);
            }
        }
        Ok(())
    }
}
