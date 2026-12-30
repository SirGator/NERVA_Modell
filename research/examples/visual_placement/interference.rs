//! Same sensory history, four assignments of weight learning to two blocks.
//! Both block orders use the same initial graph. Each test is disposable.
use super::{panel, weights};
use nerva_qemu::capture::Frame;
use nerva_vm::{
    Result,
    model::{Model, hemispheres::Hemispheres},
};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Trial {
    pub layout: Option<Hemispheres>,
    pub probes: Vec<usize>,
    #[serde(default)]
    pub swap_motor: bool,
    #[serde(default)]
    pub swap_paths: bool,
}

// Keep the motor-only comparison as the first subset for the earlier protocol.
const PATHS: [&[&str]; 7] = [
    &["motor"],
    &["visual"],
    &["inner"],
    &["visual", "inner"],
    &["visual", "motor"],
    &["inner", "motor"],
    &["visual", "inner", "motor"],
];

fn block(m: &mut Model, pictures: &[Frame], lessons: &[usize], learn: bool) -> Result<Value> {
    let mut settings = m.plasticity();
    settings.learning = learn;
    m.set_plasticity(settings)?;
    let mut history = Vec::new();
    for &index in lessons {
        let s = m.step(pictures.get(index).ok_or("missing visual exposure")?)?;
        if (!learn && s.weight_changes != 0)
            || !s.formed.is_empty()
            || !s.pruned.is_empty()
            || s.homeostasis_changes != 0
            || s.action_copy_arrivals != 0
            || s.feedback_arrivals != 0
        {
            return Err("unmatched learning or structure in visual block".into());
        }
        history.push((
            s.sensory_spikes,
            s.core_events.len(),
            s.motor_spikes,
            s.weight_changes,
        ));
    }
    Ok(json!(history))
}

fn readout(model: &mut Model, dark: &Frame, tests: &[Frame]) -> Result<Value> {
    model.freeze()?;
    let learned = weights(model);
    for _ in 2..100 {
        let step = model.step(dark)?;
        if step.sensory_spikes != 0
            || !step.core_events.is_empty()
            || step.motor_spikes != 0
            || step.weight_changes != 0
        {
            return Err("activity in the extra silent interval".into());
        }
    }
    if learned != weights(model) {
        return Err("weights drifted during the frozen pause".into());
    }
    Ok(json!({"weights":learned,"trials":panel(model,tests)?}))
}

/// Copy the specified weight groups and preserve the recipient's other state.
fn cross_paths(
    recipient: &Model,
    donor: &Model,
    tests: &[Frame],
    original: &Value,
    paths: &[&str],
) -> Result<Value> {
    let mut probe = recipient.diagnostic_fork()?;
    let mut changed = 0;
    for path in paths {
        let (next, count) = super::restore(donor, &probe, path)?;
        changed += count;
        probe = next;
    }
    let mut sham = recipient.diagnostic_fork()?;
    let mut count = 0;
    for before in recipient.network().synapses() {
        let target = recipient
            .network()
            .neuron(before.post())
            .ok_or("missing target")?;
        let group = if target.role() == Some(nerva::core::NeuronRole::Motor) {
            "motor"
        } else if before.pre().0 < recipient.sensor_config().channels() as u64 {
            "visual"
        } else {
            "inner"
        };
        let expected = if paths.contains(&group) {
            sham.diagnostic_synapse_weight(before.id(), before.weight().get())?;
            donor
                .network()
                .synapse(before.id())
                .ok_or("missing donor weight")?
        } else {
            before
        };
        let observed = probe.network().synapse(before.id()).ok_or("lost weight")?;
        if expected.weight() != observed.weight() {
            return Err("unmatched intervention on visual pathways".into());
        }
        count += usize::from(before.weight() != observed.weight());
    }
    if count != changed || !recipient.same_replay_state(&sham) {
        return Err("projection sham or count differs".into());
    }
    let trials = panel(&probe, tests)?;
    for (i, trial) in trials.iter().enumerate() {
        let previous = &original["trials"][i];
        if ["input", "start", "end"]
            .iter()
            .any(|&field| trial[field] != previous[field])
        {
            return Err("projection intervention changed stimulus or timing".into());
        }
        // There is no path from the motor cells back to the core in this experiment.
        if paths == ["motor"] && trial["core"] != previous["core"] {
            return Err("motor intervention changed the upstream trial".into());
        }
    }
    let out = json!({"changed":changed,"weights":weights(&probe),"trials":trials});
    // The reciprocal write must restore the complete recipient state
    // under the native replay comparison.
    for e in recipient.network().synapses() {
        if e.weight()
            != probe
                .network()
                .synapse(e.id())
                .ok_or("lost recipient weight")?
                .weight()
        {
            probe.diagnostic_synapse_weight(e.id(), e.weight().get())?;
        }
    }
    if !recipient.same_replay_state(&probe) {
        return Err("weight exchange altered another state variable".into());
    }
    Ok(out)
}

impl Trial {
    pub fn observe(&self, model: &Model, pictures: &[Frame], lessons: &[usize]) -> Result<Value> {
        if self.probes.is_empty()
            || self.probes.iter().any(|&i| i >= pictures.len())
            || !lessons.len().is_multiple_of(2)
            || lessons.len() < 6
        {
            return Err("expected two equal visual blocks and a nonempty test".into());
        }
        let tests = self
            .probes
            .iter()
            .map(|&i| pictures[i].clone())
            .collect::<Vec<_>>();
        let (a, b) = lessons.split_at(lessons.len() / 2);
        let dark = &pictures[b[b.len() - 1]];
        if [a, b].iter().any(|v| {
            v[v.len() - 2..]
                .iter()
                .any(|&i| pictures.get(i) != Some(dark))
        }) {
            return Err("each block must end with two dark frames".into());
        }
        let parts = match &self.layout {
            Some(plan) => plan.members(model.processing_ids(), model.config().seed)?,
            None => vec![model.processing_ids().to_vec()],
        };
        let mut out = json!({"layout":self.layout,
            "parts":parts.into_iter().map(|g|g.into_iter().map(|id|id.0).collect::<Vec<_>>()).collect::<Vec<_>>()});
        let parent = model.diagnostic_fork()?;
        for (order, x, y) in [("ab", a, b), ("ba", b, a)] {
            let mut measures = json!({});
            let mut reference = None;
            for first in [false, true] {
                let mut prefix = model.diagnostic_fork()?;
                let initial = block(&mut prefix, pictures, x, first)?;
                let start = weights(&prefix);
                for second in [false, true] {
                    let mut branch = prefix.diagnostic_fork()?;
                    let next = block(&mut branch, pictures, y, second)?;
                    let mut test = readout(&mut branch, dark, &tests)?;
                    if !second && weights(&branch) != start {
                        return Err("inactive second block changed weight".into());
                    }
                    let name = match (first, second) {
                        (false, false) => "none",
                        (true, false) => "first",
                        (false, true) => "second",
                        (true, true) => "both",
                    };
                    test["history"] = json!([initial, next]);
                    measures[name] = test;
                    if !self.swap_motor && !self.swap_paths {
                        continue;
                    }
                    if !first && !second {
                        reference = Some(branch);
                    } else if first && second {
                        let control = reference.as_ref().ok_or("missing frozen control")?;
                        let subsets = if self.swap_paths {
                            &PATHS[..]
                        } else {
                            &PATHS[..1]
                        };
                        for paths in subsets {
                            let key = paths.join("_");
                            measures[format!("{key}_to_control")] =
                                cross_paths(control, &branch, &tests, &measures["none"], paths)?;
                            measures[format!("{key}_to_trained")] =
                                cross_paths(&branch, control, &tests, &measures["both"], paths)?;
                        }
                    }
                }
            }
            out[order] = measures;
        }
        if !parent.same_replay_state(model) {
            return Err("visual lesson changed original network".into());
        }
        Ok(out)
    }
}

#[cfg(test)]
mod tests {
    use super::super::{Job, Rule, observe, tests::sample};
    use super::*;

    #[test]
    fn both_orders_present_the_same_frames_without_changing_parent_or_frozen_weights() -> Result<()>
    {
        let mut job = sample();
        job.lessons = vec![0, 0, 1, 1, 0, 1, 1, 1];
        job.interference = Some(Trial {
            layout: Some(Hemispheres::balanced(256, 4, 1)?),
            probes: vec![0, 1],
            swap_motor: false,
            swap_paths: false,
        });
        let value = observe(job)?;
        let settings = &value["interference"];
        assert_eq!(settings["parts"].as_array().unwrap().len(), 4);
        for order in ["ab", "ba"] {
            let y = &settings[order];
            assert_eq!(y["none"]["weights"], value["initial"]);
            assert_ne!(y["first"]["weights"], value["initial"]);
            assert_eq!(y["first"]["history"][0], y["both"]["history"][0]);
            assert_eq!(y["second"]["history"][0], y["none"]["history"][0]);
            assert_eq!(y["both"]["trials"][1]["input"], 0);
        }
        Ok(())
    }

    #[test]
    fn all_weight_combinations_preserve_the_other_projections() -> Result<()> {
        let job = Job {
            rule: Rule::Pair,
            neuromodulation: true,
            lessons: vec![0, 0, 1, 1, 0, 1, 1, 1],
            interference: Some(Trial {
                layout: None,
                probes: vec![0, 1],
                swap_motor: false,
                swap_paths: true,
            }),
            ..sample()
        };
        let result = observe(job)?;
        for order in ["ab", "ba"] {
            let d = &result["interference"][order];
            assert_eq!(d.as_object().unwrap().len(), 18);
            for (target, recipient, donor) in
                [("control", "none", "both"), ("trained", "both", "none")]
            {
                for paths in PATHS {
                    let a = &d[format!("{}_to_{target}", paths.join("_"))];
                    let mut changed = 0;
                    for (i, e) in result["graph"]["edges"]
                        .as_array()
                        .unwrap()
                        .iter()
                        .enumerate()
                    {
                        let group = if e[1].as_u64().unwrap() < 768 {
                            "visual"
                        } else if e[2].as_u64().unwrap() < 1024 {
                            "inner"
                        } else {
                            "motor"
                        };
                        let owner = if paths.contains(&group) {
                            donor
                        } else {
                            recipient
                        };
                        assert_eq!(a["weights"][i], d[owner]["weights"][i]);
                        changed += usize::from(a["weights"][i] != d[recipient]["weights"][i]);
                    }
                    assert_eq!(a["changed"], changed);
                    assert_eq!(a["trials"][1]["keys"], json!([]));
                }
            }
        }
        Ok(())
    }

    #[test]
    fn accumulated_and_direct_runs_share_inputs_and_the_frozen_control() -> Result<()> {
        let run = |rule| {
            observe(Job {
                rule,
                neuromodulation: true,
                lessons: vec![0, 0, 1, 1, 0, 1, 1, 1],
                interference: Some(Trial {
                    layout: None,
                    probes: vec![0, 1],
                    swap_motor: false,
                    swap_paths: false,
                }),
                ..sample()
            })
        };
        let direct = run(Rule::Three)?;
        let carry = run(Rule::ThreeAccumulated)?;
        assert_eq!(carry["rule"], "ThreeAccumulated");
        for key in ["sensor", "config", "graph", "initial"] {
            assert_eq!(direct[key], carry[key]);
        }
        for order in ["ab", "ba"] {
            let a = &direct["interference"][order];
            let b = &carry["interference"][order];
            assert_eq!(a["none"], b["none"]);
            assert_eq!(b["none"]["weights"], carry["initial"]);
            assert_eq!(b["first"]["history"][0], b["both"]["history"][0]);
            assert_eq!(b["second"]["history"][0], b["none"]["history"][0]);
        }
        Ok(())
    }

    #[test]
    fn reciprocal_motor_transfer_preserves_original_panels_and_only_swaps_motor_weights()
    -> Result<()> {
        let run = |swap_motor| {
            observe(Job {
                rule: Rule::Pair,
                neuromodulation: true,
                lessons: vec![0, 0, 1, 1, 0, 1, 1, 1],
                interference: Some(Trial {
                    layout: None,
                    probes: vec![0, 1],
                    swap_motor,
                    swap_paths: false,
                }),
                ..sample()
            })
        };
        let original = run(false)?;
        let mut crossed = run(true)?;
        for order in ["ab", "ba"] {
            let d = &mut crossed["interference"][order];
            for (key, recipient, donor) in [
                ("motor_to_control", "none", "both"),
                ("motor_to_trained", "both", "none"),
            ] {
                let extra = d.as_object_mut().unwrap().remove(key).unwrap();
                assert!(extra["changed"].as_u64().unwrap() > 0);
                for (i, e) in original["graph"]["edges"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .enumerate()
                {
                    let owner = if e[2].as_u64().unwrap() >= 1024 {
                        donor
                    } else {
                        recipient
                    };
                    assert_eq!(extra["weights"][i], d[owner]["weights"][i]);
                }
                assert_eq!(
                    extra["trials"][0]["core"],
                    d[recipient]["trials"][0]["core"]
                );
                assert_eq!(extra["trials"][1]["keys"], json!([]));
            }
        }
        assert_eq!(crossed, original);
        Ok(())
    }

    #[test]
    fn reject_empty_panel_unmatched_pause_or_mixed_experiments() {
        for (lessons, probes, reset_release) in [
            (vec![0, 1, 1, 0, 1, 1], vec![], false),
            (vec![0, 0, 1, 0, 1, 1], vec![0], false),
            (vec![0, 1, 1, 0, 1, 1], vec![0], true),
        ] {
            assert!(
                observe(Job {
                    lessons,
                    interference: Some(Trial {
                        layout: None,
                        probes,
                        swap_motor: false,
                        swap_paths: false,
                    }),
                    reset_release,
                    ..sample()
                })
                .is_err()
            );
        }
    }
}
