//! Shared, many-to-many STDP memory for operation sequences.
//! A position cell fires at the observed end value. The operation cells
//! fire at their predictions. Recall has no access to either value.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use serde::Deserialize;
use std::io::{self, BufRead, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const ROWS: usize = 12;
const OPS: usize = 8;
const WIDTH: usize = OPS + 1; // sensory copy, strictly for recall timing
const EDGES: usize = ROWS * WIDTH;
const BASE: f32 = 0.01;
const GAIN: f32 = 0.005;
const GAP: u64 = 10_000_000;
const RAMP: f32 = 0.003;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Trial {
    observed: u8,
    predictions: [u8; OPS],
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    weights: Option<Vec<f32>>,
    trial: Option<Vec<Option<Trial>>>,
    frozen: bool,
    cues: Vec<Vec<usize>>,
}

fn circuit(weights: &[f32], frozen: bool) -> Result<Simulation<PairStdp>> {
    if weights.len() != EDGES || weights.iter().any(|w| !(0.0..=0.071).contains(w)) {
        return Err("invalid or saturated memory".into());
    }
    let mut network = Network::new();
    for i in 0..ROWS + WIDTH {
        network.add_neuron(Neuron::new(
            NeuronId(i as u64),
            Position3D::ORIGIN,
            Polarity::Excitatory,
            None,
            NeuronConfig {
                resting_potential: 0.0,
                reset_potential: 0.0,
                threshold: 1.0,
                membrane_tau_us: 30_000.0,
                refractory_period_us: 5_000,
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    for (i, &weight) in weights.iter().enumerate() {
        network.add_synapse(Synapse::new(
            SynapseId(i as u64),
            NeuronId((i / WIDTH) as u64),
            output(i % WIDTH),
            Weight::new(weight)?,
            1,
            true,
        )?)?;
    }
    let rule = PairStdp::new(&LearningConfig {
        enabled: !frozen,
        a_plus: GAIN,
        a_minus: 0.0,
        stdp_window_us: 30,
        ..Default::default()
    });
    Ok(Simulation::new(
        network,
        rule,
        RuntimeConfig::default(),
        1024.0,
    )?)
}

fn output(index: usize) -> NeuronId {
    NeuronId((ROWS + index) as u64)
}

fn learn(sim: &mut Simulation<PairStdp>, trial: &[Option<Trial>]) -> Result<Vec<f32>> {
    if trial.len() != ROWS {
        return Err("expected twelve positions".into());
    }
    for (i, row) in trial.iter().enumerate() {
        // A missing measurement must neither stimulate nor reinforce its row.
        let Some(row) = row else { continue };
        if row.observed > 15 || row.predictions.iter().any(|&v| v > 15) {
            return Err("measurement exceeds the four-bit sensor range".into());
        }
        let slot = |n: u8| (i as u64 + 1) * GAP + u64::from(n) * 100;
        sim.schedule_external_input(SimTime(slot(row.observed)), NeuronId(i as u64), 1.2)?;
        for (j, value) in row.predictions.iter().chain([&row.observed]).enumerate() {
            sim.schedule_external_input(SimTime(slot(*value) + 10), output(j), 1.2)?;
        }
    }
    sim.run_until(SimTime((ROWS as u64 + 1) * GAP))?;
    Ok((0..EDGES)
        .map(|i| {
            sim.network()
                .synapse(SynapseId(i as u64))
                .expect("fixed projection")
                .weight()
                .get()
        })
        .collect())
}

// Simultaneous position cues pool the incoming weights. An identical
// current ramp on every output converts the potential difference to a
// spike latency. All winners must fire together with the copy neuron.
fn recall(sim: &mut Simulation<PairStdp>, rows: &[usize]) -> Result<Vec<usize>> {
    if rows.is_empty() || rows.len() > ROWS {
        return Err("invalid cue length".into());
    }
    let start = sim.current_time().as_micros() + GAP;
    for (i, &row) in rows.iter().enumerate() {
        if row >= ROWS || rows[..i].contains(&row) {
            return Err("invalid or repeated position".into());
        }
        sim.schedule_external_input(SimTime(start), NeuronId(row as u64), 1.2)?;
    }
    // A conservative common bias reduces the ramp length without consulting
    // individual weights. At most twelve learning exposures per position.
    let ceiling = 0.072 * rows.len() as f32;
    let end = start + 3 + (ceiling / (RAMP - 0.00005)).ceil() as u64;
    for j in 0..WIDTH {
        sim.schedule_external_input(SimTime(start + 1), output(j), 1.0 - ceiling)?;
        for t in (start + 2)..=end {
            sim.schedule_external_input(SimTime(t), output(j), RAMP)?;
        }
    }
    sim.run_until(SimTime(end))?;
    sim.drain_event_log();
    let mut times = Vec::new();
    for j in 0..WIDTH {
        let fired = sim
            .network()
            .neuron(output(j))
            .expect("fixed output")
            .last_spike()
            .ok_or("no readout spike")?
            .as_micros();
        if fired <= start + 1 || fired > end {
            return Err("readout outside ramp".into());
        }
        times.push(fired);
    }
    if times[..OPS].iter().any(|&t| t < times[OPS]) {
        return Err("an operation preceded the reference".into());
    }
    Ok((0..OPS).filter(|&j| times[j] == times[OPS]).collect())
}

fn process(req: Request) -> Result<(Vec<f32>, Vec<Vec<usize>>)> {
    let mut weights = req.weights.unwrap_or_else(|| vec![BASE; EDGES]);
    if let Some(trial) = req.trial {
        weights = learn(&mut circuit(&weights, req.frozen)?, &trial)?;
    }
    let mut sim = circuit(&weights, true)?;
    let mut answers = Vec::new();
    for cue in req.cues {
        answers.push(recall(&mut sim, &cue)?);
    }
    Ok((weights, answers))
}

fn main() -> Result<()> {
    let mut output = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let answer = process(serde_json::from_str(&line?)?)?;
        serde_json::to_writer(&mut output, &answer)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn learn_round(weights: &[f32], miss: Option<usize>) -> Result<Vec<f32>> {
        let trial = (0..ROWS)
            .map(|row| {
                let mut predictions = [1; OPS];
                if miss == Some(row) {
                    predictions[0] = 0;
                    predictions[1] = 2;
                }
                Some(Trial {
                    observed: 1,
                    predictions,
                })
            })
            .collect::<Vec<_>>();
        learn(&mut circuit(weights, false)?, &trial)
    }

    #[test]
    fn one_miss_survives_pooling_at_every_exposure_and_pool_size() -> Result<()> {
        let mut perfect = vec![BASE; EDGES];
        for exposure in 1..=12 {
            let weights = learn_round(&perfect, Some(0))?;
            let mut sim = circuit(&weights, true)?;
            for n in 1..=ROWS {
                let rows = (0..n).collect::<Vec<_>>();
                assert_eq!(
                    recall(&mut sim, &rows)?,
                    (2..OPS).collect::<Vec<_>>(),
                    "exposure {exposure} with {n} cues"
                );
            }
            assert_eq!(recall(&mut sim, &[1, 2])?, (0..OPS).collect::<Vec<_>>());
            perfect = learn_round(&perfect, None)?;
        }
        Ok(())
    }

    #[test]
    fn missing_an_early_match_is_permanent() -> Result<()> {
        let mut w = learn_round(&[BASE; EDGES], Some(ROWS - 1))?;
        for _ in 1..12 {
            w = learn_round(&w, None)?;
        }
        let mut sim = circuit(&w, true)?;
        assert_eq!(
            recall(&mut sim, &(0..ROWS).collect::<Vec<_>>())?,
            (2..OPS).collect::<Vec<_>>()
        );
        assert!(recall(&mut sim, &[1, 1]).is_err());
        Ok(())
    }

    #[test]
    fn one_endpoint_only_changes_one_position() -> Result<()> {
        let trial = (0..ROWS)
            .map(|i| {
                (i == 6).then_some(Trial {
                    observed: 2,
                    predictions: [0, 1, 2, 3, 4, 5, 6, 7],
                })
            })
            .collect::<Vec<_>>();
        let mut weights = vec![BASE; EDGES];
        for _ in 0..12 {
            weights = learn(&mut circuit(&weights, false)?, &trial)?;
        }
        for (i, &weight) in weights.iter().enumerate() {
            assert_eq!(
                weight > BASE,
                i / WIDTH == 6 && [2, OPS].contains(&(i % WIDTH))
            );
        }
        let mut sim = circuit(&weights, true)?;
        assert_eq!(recall(&mut sim, &[5, 7])?, (0..OPS).collect::<Vec<_>>());
        assert_eq!(recall(&mut sim, &(0..ROWS).collect::<Vec<_>>())?, vec![2]);
        Ok(())
    }

    #[test]
    fn retrieve_phases_by_spikes_and_check_the_frozen_control() -> Result<()> {
        for frozen in [true, false] {
            let trial = (0..ROWS)
                .map(|i| {
                    let mut predictions = [0; OPS];
                    predictions[i % 3] = 1;
                    Some(Trial {
                        observed: 1,
                        predictions,
                    })
                })
                .collect();
            let cues = vec![
                vec![0, 1, 2],
                vec![0, 3, 6, 9],
                vec![1, 4, 7, 10],
                vec![2, 5, 8, 11],
            ];
            let (weights, result) = process(Request {
                weights: None,
                trial: Some(trial),
                frozen,
                cues,
            })?;
            if frozen {
                assert_eq!(weights, vec![BASE; EDGES]);
                assert_eq!(result, vec![(0..OPS).collect::<Vec<_>>(); 4]);
            } else {
                assert_eq!(result, vec![vec![], vec![0], vec![1], vec![2]]);
            }
        }
        Ok(())
    }
}
