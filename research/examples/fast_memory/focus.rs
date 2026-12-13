//! A motor choice before the environment reveals a field. No field value
//! can enter the first request. The second request contains visible values only.
#[path = "exploration.rs"]
pub(crate) mod exploration;

use super::{DIRECT, Input, PAIRS, STEP, WIDTH, network};
use crate::{Circuit, Result, id};
use nerva::{
    config::RuntimeConfig,
    core::{SimTime, SynapseId},
    learning::NoPlasticity,
    primitives::Weight,
    runtime::Simulation,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Contexts {
    weights: Vec<f32>,
    contexts: Vec<usize>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Scene {
    context: usize,
    fields: [Option<usize>; 3],
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Observed {
    weights: Vec<f32>,
    visible: Vec<Scene>,
}

fn validate(weights: &[f32], count: usize) -> Result<()> {
    if weights.len() != 2 * Input::Coincidence.count()
        || !(1..=2048).contains(&count)
        || weights.iter().any(|w| !(0.0..=1.0).contains(w))
    {
        return Err("invalid snapshot or number of observations".into());
    }
    Ok(())
}

fn paired_channel(context: usize, field: usize, value: usize) -> usize {
    for (p, (a, b)) in PAIRS.iter().copied().enumerate() {
        let pair = if (a, b) == (0, field) {
            Some((context, value))
        } else if (a, b) == (field, 0) {
            Some((value, context))
        } else {
            None
        };
        if let Some((x, y)) = pair {
            return DIRECT + (p * WIDTH + x) * WIDTH + y;
        }
    }
    unreachable!("all pairs of distinct groups exist")
}

fn look(request: Contexts) -> Result<Value> {
    validate(&request.weights, request.contexts.len())?;
    let mut net = Circuit::new(WIDTH * WIDTH, 3)?;
    let mut edits = Vec::new();
    for context in 0..WIDTH {
        for value in 0..WIDTH {
            for field in 1..=3 {
                let i = 2 * paired_channel(context, field, value);
                let strength = (request.weights[i + 1] - request.weights[i]).abs();
                let (edge, _) = net.weight(2 * (context * WIDTH + value), field - 1);
                edits.push((edge, Weight::new(strength)?));
            }
        }
    }
    net.sim.set_synapse_weights(&edits)?;
    let mut decisions = Vec::new();
    for context in request.contexts {
        if context >= WIDTH {
            return Err("unknown context".into());
        }
        let channels: Vec<_> = (context * WIDTH..(context + 1) * WIDTH).collect();
        let potentials = net.measure(&channels)?;
        let mut chosen = 0;
        for i in 1..3 {
            if potentials[i] > potentials[chosen] {
                chosen = i;
            }
        }
        decisions.push(json!({"field":chosen,"potentials":potentials}));
    }
    Ok(json!(decisions))
}

fn glimpse(request: Observed) -> Result<Value> {
    validate(&request.weights, request.visible.len())?;
    let n = Input::Coincidence.count();
    let mut sim = Simulation::new(
        network(Input::Coincidence)?,
        NoPlasticity,
        RuntimeConfig::default(),
        1024.,
    )?;
    let mut edits = Vec::new();
    for (i, w) in request.weights.into_iter().enumerate() {
        edits.push((SynapseId(i as u64), Weight::new(w)?));
    }
    sim.set_synapse_weights(&edits)?;
    sim.freeze_learning();
    let mut readings = Vec::new();
    let mut expected = 0_u64;
    for (k, scene) in request.visible.into_iter().enumerate() {
        let at = (k as u64 + 1) * STEP;
        let mut active = 0;
        for (group, x) in std::iter::once(Some(scene.context))
            .chain(scene.fields)
            .enumerate()
        {
            if let Some(value) = x {
                if value >= WIDTH {
                    return Err("unknown visible value".into());
                }
                sim.schedule_external_input(SimTime(at - 20), id(group * WIDTH + value), 1.2)?;
                active += 1;
            }
        }
        sim.run_until(SimTime(at))?;
        expected += active * (active - 1) / 2;
        let fired: u64 = (DIRECT..n)
            .map(|i| sim.network().neuron(id(i)).unwrap().spike_count())
            .sum();
        let mut out = [0.; 2];
        for (j, potential) in out.iter_mut().enumerate() {
            let cell = sim.network().neuron(id(n + j)).unwrap();
            if cell.spike_count() != 0 || fired != expected {
                return Err("unexpected activity".into());
            }
            *potential = cell.membrane_potential();
        }
        readings.push(out);
    }
    Ok(json!(readings))
}

pub(crate) fn run(choose: bool) -> Result<()> {
    let mut stdout = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let line = line?;
        let result = if choose {
            look(serde_json::from_str(&line)?)?
        } else {
            glimpse(serde_json::from_str(&line)?)?
        };
        serde_json::to_writer(&mut stdout, &result)?;
        writeln!(stdout)?;
        stdout.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn example() -> Vec<f32> {
        let mut w = vec![0.5; 2 * Input::Coincidence.count()];
        w[2 * paired_channel(1, 3, 7) + 1] = 1.;
        w
    }

    #[test]
    fn no_hidden_field_or_target_before_choice() {
        for key in ["field", "fields", "target", "answer"] {
            let mut query = json!({"weights":example(),"contexts":[1]});
            query[key] = json!(1);
            assert!(serde_json::from_value::<Contexts>(query).is_err());
        }
    }

    #[test]
    fn motor_uses_the_context_and_resolves_ties_in_order() -> Result<()> {
        let data = look(Contexts {
            weights: example(),
            contexts: vec![0, 1, 7],
        })?;
        assert_eq!(data[0]["field"], 0);
        assert_eq!(data[1]["field"], 2);
        assert_eq!(data[1]["potentials"], json!([0., 0., 0.5]));
        assert_eq!(data[2]["field"], 0);
        Ok(())
    }

    #[test]
    fn hidden_channels_stay_silent_between_presentations() -> Result<()> {
        let mut visible = Vec::new();
        for fields in [
            [None, None, Some(7)],
            [None, None, None],
            [Some(7), None, None],
            [None, None, Some(7)],
        ] {
            visible.push(Scene { context: 1, fields });
        }
        let data = glimpse(Observed {
            weights: example(),
            visible,
        })?;
        assert_eq!(data, json!([[1.5, 2.], [0.5, 0.5], [1.5, 1.5], [1.5, 2.]]));
        Ok(())
    }
}
