//! Which native rule is active, and can signed tags still affect weights
//! after the final exposure? Compare two branches from one actual model.

use super::{graph, panel, weights};
use nerva_qemu::capture::Frame;
use nerva_vm::{Result, model::Model};
use serde_json::{Value, json};

fn tags(m: &Model) -> Value {
    let labels = m
        .network()
        .synapses()
        .filter(|e| e.learning_eligibility() != 0.)
        .map(|e| {
            (
                e.id().0,
                e.learning_eligibility().to_bits(),
                e.learning_eligibility_updated_at().map(|t| t.0),
            )
        })
        .collect::<Vec<_>>();
    json!(labels)
}

fn signals(m: &Model) -> Value {
    let values = m
        .network()
        .neurons()
        .filter_map(|cell| {
            let v = cell.modulation().learning_signal;
            (v != 0.).then_some((cell.id().0, v.to_bits()))
        })
        .collect::<Vec<_>>();
    json!(values)
}

fn step(m: &mut Model, picture: &Frame) -> Result<Value> {
    let s = m.step(picture)?;
    if !s.formed.is_empty()
        || !s.pruned.is_empty()
        || s.homeostasis_changes != 0
        || s.action_copy_arrivals != 0
        || s.feedback_arrivals != 0
    {
        return Err("unmatched structure or feedback during visual practice".into());
    }
    Ok(json!({"input":s.sensory_spikes,"core":s.core_events,
        "motor":s.motor_events.iter().map(|v|(v.channel,v.at_us)).collect::<Vec<_>>(),
        "keys":s.keys.iter().map(|k|k.channel()).collect::<Vec<_>>(),
        "start":s.start_us,"end":s.end_us,"updates":s.weight_changes}))
}

fn after(state: &Model, dark: &Frame, tests: &[Frame], clear: bool) -> Result<Value> {
    let mut m = state.diagnostic_fork()?;
    m.freeze()?;
    let removed = if clear {
        m.diagnostic_clear_learning_eligibility()?
    } else {
        0
    };
    m.set_plasticity(state.plasticity())?;
    if clear {
        if tags(&m) != json!([])
            || !state.network().neurons().eq(m.network().neurons())
            || !state
                .network()
                .synapses()
                .zip(m.network().synapses())
                .all(|(orig, current)| {
                    let mut expected = orig.clone();
                    expected.clear_learning_eligibility();
                    &expected == current
                })
        {
            return Err("eligibility intervention changed unrelated state".into());
        }
    } else if !m.same_replay_state(state) {
        return Err("unmatched pause and resumption".into());
    }
    let mut windows = Vec::new();
    for _ in 0..10 {
        windows.push(step(&mut m, dark)?);
    }
    if graph(&m)? != graph(state)? {
        return Err("changed projections during dark period".into());
    }
    m.freeze()?;
    Ok(
        json!({"cleared":removed,"rest":windows,"weights":weights(&m),
        "tags":tags(&m),"signals":signals(&m),"trials":panel(&m,tests)?}),
    )
}

pub(super) fn observe(
    mut model: Model,
    pictures: &[Frame],
    lessons: &[usize],
    probes: &[usize],
) -> Result<Value> {
    if probes.is_empty() || probes.iter().any(|&i| i >= pictures.len()) {
        return Err("expected available visual probe indices".into());
    }
    let tests = probes
        .iter()
        .map(|&i| pictures[i].clone())
        .collect::<Vec<_>>();
    let dark = &pictures[*lessons.last().ok_or("missing pause")?];
    let mut history = Vec::new();
    let mut end = Vec::new();
    let original = graph(&model)?;
    let rule = if model
        .diagnostic_learning_rule()
        .three_factor_config()
        .is_some()
    {
        "Three"
    } else {
        "Pair"
    };
    for (i, &item) in lessons.iter().enumerate() {
        history.push(step(
            &mut model,
            pictures.get(item).ok_or("missing training image")?,
        )?);
        if i + 3 == lessons.len() {
            end = weights(&model);
        }
    }
    if graph(&model)? != original {
        return Err("unexpected graph changes".into());
    }
    let parent = model.diagnostic_fork()?;
    let mut out = json!({"rule":rule,"history":history,"last_frame":end,
        "weights":weights(&model),"tags":tags(&model),"signals":signals(&model)});
    out["kept"] = after(&model, dark, &tests, false)?;
    out["cleared"] = after(&model, dark, &tests, true)?;
    if !parent.same_replay_state(&model) {
        return Err("intervention modified the trained parent".into());
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::super::{Architecture, Job, Rule, observe, tests::sample};
    use nerva_vm::Result;

    #[test]
    fn disabled_field_leaves_three_factor_tags_without_weight_change() -> Result<()> {
        for architecture in [Architecture::Cortical, Architecture::Hippocampal] {
            let study = |rule| {
                observe(Job {
                    rule,
                    architecture,
                    rule_probes: Some(vec![0, 1]),
                    ..sample()
                })
            };
            let three = study(Rule::Three)?;
            let pair = study(Rule::Pair)?;
            let automatic = study(Rule::Automatic)?;
            let expected = if architecture == Architecture::Hippocampal {
                &three
            } else {
                &pair
            };
            assert_eq!(automatic["assay"], expected["assay"]);
            let a = &three["assay"];
            assert_ne!(pair["assay"]["weights"], pair["initial"]);
            assert_eq!(a["weights"], three["initial"]);
            assert!(!a["tags"].as_array().unwrap().is_empty());
            assert_eq!(
                a["cleared"]["cleared"].as_u64().unwrap() as usize,
                a["tags"].as_array().unwrap().len()
            );
            for field in ["weights", "trials", "rest"] {
                assert_eq!(a["kept"][field], a["cleared"][field]);
            }
        }
        Ok(())
    }

    #[test]
    fn incorrect_or_conflicting_probes_are_rejected() {
        for items in [vec![], vec![2]] {
            assert!(
                observe(Job {
                    rule_probes: Some(items),
                    ..sample()
                })
                .is_err()
            );
        }
        assert!(
            observe(Job {
                rule_probes: Some(vec![0]),
                reset_release: true,
                ..sample()
            })
            .is_err()
        );
    }
}
