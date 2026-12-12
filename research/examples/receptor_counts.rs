//! H113. Offline raw and refractory counts for unsigned rate arrays.
//! No VM, decoder, network weights, class labels or expected decisions.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity, SimTime},
    io::{ChannelId, ReceptorSignal},
    math::Position3D,
    transduction::{PoissonSensoryTransducer, SensoryTransducer},
};
use nerva_qemu::Result;
use serde::Deserialize;
use std::io::{self, BufRead, Write};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Batch {
    rates: Vec<(u64, f32)>,
    seed: u64,
    count: u64,
}

fn receptor(id: u64) -> Result<Neuron> {
    Ok(Neuron::new(
        NeuronId(id),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            threshold: 1.,
            membrane_tau_us: 20_000.,
            refractory_period_us: 1_000,
            activity_trace_tau_us: 50_000.,
            intrinsic: Default::default(),
        },
        SimTime::ZERO,
    )?)
}

fn observation(seed: u64, rates: &[(u64, f32)]) -> Result<Vec<[u32; 2]>> {
    let mut poisson = PoissonSensoryTransducer::new(seed);
    let mut cells = Vec::with_capacity(rates.len());
    for &(id, value) in rates {
        cells.push(receptor(id)?);
        poisson.push(ReceptorSignal {
            channel: ChannelId(id),
            at: SimTime(1),
            value,
        })?;
    }
    let mut counts = vec![[0, 0]; cells.len()];
    let mut raw = Vec::new();
    for tick in 1..=32 {
        raw.clear();
        poisson.advance_until(SimTime(tick * 10_000), &mut raw)?;
        for spike in &raw {
            let i = rates
                .binary_search_by_key(&spike.channel.0, |p| p.0)
                .map_err(|_| "unknown channel")?;
            counts[i][0] += 1;
            if cells[i]
                .integrate_input(spike.at, spike.amplitude)?
                .is_some()
            {
                counts[i][1] += 1;
            }
        }
    }
    if counts.iter().any(|&[r, n]| n > r || n > 320) {
        return Err("invalid refractory count".into());
    }
    Ok(counts)
}

fn main() -> Result<()> {
    let mut out = io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let b: Batch = serde_json::from_str(&line?)?;
        if b.rates.len() > 49_152
            || !b.rates.windows(2).all(|p| p[0].0 < p[1].0)
            || b.rates
                .iter()
                .any(|&(id, v)| id >= 49_152 || !(0.0..=10_000.).contains(&v))
            || b.count == 0
            || b.count > 2048
            || b.count as usize * b.rates.len() > 500_000
        {
            return Err("invalid observation budget or channel order".into());
        }
        let end = b.seed.checked_add(b.count).ok_or("seed overflow")?;
        for seed in b.seed..end {
            serde_json::to_writer(&mut out, &observation(seed, &b.rates)?)?;
            writeln!(out)?;
        }
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unrelated_channels_leave_both_counts_unchanged() -> Result<()> {
        let both = observation(17, &[(0, 0.), (1, 120.), (7, 4000.)])?;
        assert_eq!(both[0], [0, 0]);
        assert!(both[2][0] > both[2][1]);
        assert_eq!(both[2], observation(17, &[(7, 4000.)])?[0]);
        assert_eq!(both[1], observation(17, &[(1, 120.)])?[0]);
        Ok(())
    }
}
