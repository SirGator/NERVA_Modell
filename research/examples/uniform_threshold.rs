//! Mean-matched and fixed uniform thresholds on the LR-0090-B replay.
#[allow(dead_code)]
mod circuit {
    include!("../relay_transfer/circuit.rs");
    include!("../activity_regulation/circuit.rs");

    impl Circuit {
        pub fn uniform_threshold(&mut self, base: f32) -> Result<()> {
            let time = self.sim.current_time();
            for id in (2 * BANK..3 * BANK).map(nid) {
                self.sim.update_neuron(id, |neuron| {
                    neuron.advance_to(time)?;
                    neuron.set_threshold(base)
                })?;
            }
            Ok(())
        }
    }

    #[cfg(test)]
    #[test]
    fn uniform_threshold_keeps_graph_and_covers_receiver() -> Result<()> {
        let mut circuit = Circuit::activity_probe(90111, 0, Policy::Fast)?;
        let inventory = circuit.inventory_signature()?;
        circuit.uniform_threshold(0.73)?;
        assert_eq!(inventory, circuit.inventory_signature()?);
        assert!(circuit.thresholds()?.iter().all(|&x| x == 0.73));
        Ok(())
    }
}

use circuit::{BANK, Circuit, Policy, Pulse, Result};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{BufRead, Write};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    rate: u16,
    preset: f32,
    tape: Vec<Vec<Pulse>>,
    background: Vec<usize>,
    weak: Vec<Vec<Pulse>>,
    strong: Vec<Vec<Pulse>>,
}

fn valid(job: &Job) -> bool {
    (0.55..=1.5).contains(&job.preset)
        && matches!(job.rate, 4 | 8 | 16)
        && job.tape.len() == circuit::EPOCHS
        && matches!(job.weak.len(), 8 | 12)
        && job.strong.len() == job.weak.len()
        && job.background.iter().all(|&i| i < BANK)
        && job
            .tape
            .iter()
            .flatten()
            .all(|&(at, i)| at < circuit::PERIOD && i < BANK)
        && job
            .weak
            .iter()
            .chain(&job.strong)
            .flatten()
            .all(|&(at, i)| at < circuit::WINDOW && i < BANK)
}

fn probes(c: &Circuit, job: &Job) -> Result<Vec<Value>> {
    let mut cases = Vec::new();
    for crowded in [false, true] {
        let bg = if crowded {
            job.background.as_slice()
        } else {
            &[]
        };
        let empty = c.probe(bg, &[])?;
        for (weak, inputs) in [(false, &job.strong), (true, &job.weak)] {
            let trials = inputs
                .iter()
                .map(|pulses| c.probe(bg, pulses))
                .collect::<Result<Vec<_>>>()?;
            cases.push(json!({"crowded":crowded,"weak":weak,"blank":empty,"trials":trials}));
        }
    }
    Ok(cases)
}

fn run(job: Job) -> Result<Value> {
    if !valid(&job) {
        return Err("invalid LR-0090-B replay request".into());
    }
    let mut arms = Vec::new();
    for offset in [0, 2] {
        let policy = Policy::Local(job.rate);
        let local = Circuit::activity_probe(job.seed, offset, policy)?;
        let (mut matched, local_history) = local.expose(&job.tape, policy)?;
        let local_bases = matched.thresholds()?;
        let mean = local_bases.iter().map(|&x| f64::from(x)).sum::<f64>() / BANK as f64;
        matched.uniform_threshold(mean as f32)?;

        let mut fixed = Circuit::activity_probe(job.seed, offset, Policy::Fast)?;
        fixed.uniform_threshold(job.preset)?;
        let (fixed, fixed_history) = fixed.expose(&job.tape, Policy::Fast)?;

        arms.push(json!({
            "offset": offset,
            "local_bases": local_bases,
            "local_history": local_history,
            "fixed_history": fixed_history,
            "uniform": [
                {"policy":"matched","inventory":matched.inventory_signature()?,
                 "bases":matched.thresholds()?,"conditions":probes(&matched, &job)?},
                {"policy":"preset","inventory":fixed.inventory_signature()?,
                 "bases":fixed.thresholds()?,"conditions":probes(&fixed, &job)?}
            ]
        }));
    }
    Ok(json!(arms))
}

fn main() -> Result<()> {
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let results = run(serde_json::from_str(&line?)?)?;
        serde_json::to_writer(&mut out, &results)?;
        out.write_all(b"\n")?;
        out.flush()?;
    }
    Ok(())
}
