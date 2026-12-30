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
}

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
    fn accumulated_and_direct_runs_share_inputs_and_the_frozen_control() -> Result<()> {
        let run = |rule| {
            observe(Job {
                rule,
                neuromodulation: true,
                lessons: vec![0, 0, 1, 1, 0, 1, 1, 1],
                interference: Some(Trial {
                    layout: None,
                    probes: vec![0, 1],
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
                        probes
                    }),
                    reset_release,
                    ..sample()
                })
                .is_err()
            );
        }
    }
}
