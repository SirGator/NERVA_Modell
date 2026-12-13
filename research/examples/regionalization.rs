//! Development without task metadata. One 64-bit history per cell and window.
//! Every volley is separated by 50 ms, so the isolated LIF response must
//! equal the thresholded sum. This identity is checked again by the lab.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity, SimTime},
    development::regionalization::{Growth, Tissue},
    math::Position3D,
};
use serde::Deserialize;
use serde_json::json;
use std::io;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Run {
    #[serde(default)]
    protection: bool,
    seed: u64,
    width: usize,
    learning: usize,
    windows: Vec<Vec<u64>>,
}

fn cells(n: usize) -> Result<Vec<Neuron>> {
    (0..n)
        .map(|i| {
            Ok(Neuron::new(
                NeuronId::new(i as u64),
                Position3D::ORIGIN,
                Polarity::Excitatory,
                None,
                NeuronConfig {
                    resting_potential: 0.,
                    reset_potential: 0.,
                    threshold: 3.5,
                    membrane_tau_us: 300.,
                    refractory_period_us: 100,
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)
        })
        .collect()
}

fn respond(g: &Tissue, net: &mut [Neuron], pre: &[u64], block: usize) -> Result<Vec<u64>> {
    let mut replies = vec![0u64; pre.len()];
    for (i, (cell, sources)) in net.iter_mut().zip(g.incoming()).enumerate() {
        let t = g.thresholds()[i];
        cell.set_threshold(f32::from(t) - 0.5)?;
        let mut current = [0u8; 64];
        for &j in sources {
            let mut active = pre[j];
            while active != 0 {
                current[active.trailing_zeros() as usize] += 1;
                active &= active - 1;
            }
        }
        for (k, amount) in current.iter().enumerate() {
            let time = 50_000 * (1 + 2 * (block as u64 * 64 + k as u64));
            if pre[i] & (1 << k) != 0 && cell.integrate_input(SimTime(time), 9.)?.is_none() {
                return Err("failed input spike".into());
            }
            if *amount == 0 {
                continue;
            }
            let spike = cell
                .integrate_input(SimTime(time + 50_000), f32::from(*amount))?
                .is_some();
            if spike != (*amount >= t) {
                return Err("unexpected voltage carry".into());
            }
            if spike {
                replies[i] |= 1 << k;
            }
        }
    }
    Ok(replies)
}

fn main() -> Result<()> {
    let job: Run = serde_json::from_reader(io::stdin().lock())?;
    let Some(first) = job.windows.first() else {
        return Err("no windows".into());
    };
    let n = first.len();
    if job.learning == 0
        || job.learning >= job.windows.len()
        || job.windows.len() > 256
        || job.windows.iter().any(|a| a.len() != n)
    {
        return Err("invalid histories".into());
    }
    let mut out = io::stdout().lock();
    let standard = [
        ("A", Growth::Fixed),
        ("B", Growth::Coactive),
        ("C", Growth::Competitive),
        ("D", Growth::Regulated),
    ];
    let protection = [
        ("D", Growth::Regulated),
        ("E", Growth::Consolidating),
        ("F", Growth::Rotated),
    ];
    let modes: &[_] = if job.protection {
        &protection
    } else {
        &standard
    };
    for &(tag, mode) in modes {
        let mut g = Tissue::new(n, job.width, job.seed, mode)?;
        let mut net = cells(n)?;
        let mut history = Vec::new();
        let mut replies = Vec::new();
        for (i, input) in job.windows.iter().enumerate() {
            let response = respond(&g, &mut net, input, i)?;
            if i < job.learning {
                let changes = g.develop(input, &response)?;
                let count = response.iter().map(|v| v.count_ones() as u64).sum::<u64>();
                history.push([changes.replaced as u64, changes.thresholds as u64, count]);
            } else {
                replies.push(response);
            }
        }
        let src = g.incoming().collect::<Vec<_>>();
        let row = json!({"name":tag,"seed":job.seed,"inputs":src,"thresholds":g.thresholds(),
                       "field":g.field(),"history":history,"replies":replies});
        serde_json::to_writer(&mut out, &row)?;
        std::io::Write::write_all(&mut out, b"\n")?;
    }
    Ok(())
}
