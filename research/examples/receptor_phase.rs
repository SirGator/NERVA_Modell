//! H130. Deterministic rate transduction and receptor cells only.
//! stdin: three little-endian u32 values (shared windows, windows per fork,
//! number of forks), then one row of 8192 little-endian f32 rates per window.
//! stdout: a JSON record per block with crossings, phases and cell traces.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity, SimTime},
    io::{ChannelId, ReceptorSignal},
    math::Position3D,
    transduction::{RateSensoryTransducer, SensoryTransducer},
};
use serde_json::json;
use std::io::{self, Read, Write};

const BASE: usize = 4096;
const WIDTH: usize = 2 * BASE;
const DT: u64 = 10_000;
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Event = (u64, u64, bool);

#[derive(Clone)]
struct Bank {
    time: u64,
    encoder: RateSensoryTransducer,
    cells: Vec<Neuron>,
}

impl Bank {
    fn new() -> Result<Self> {
        let mut cells = Vec::with_capacity(WIDTH);
        for ch in BASE..BASE + WIDTH {
            cells.push(Neuron::new(
                NeuronId((1_000_058 + ch) as u64),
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
            )?);
        }
        Ok(Self {
            time: 48 * DT,
            encoder: RateSensoryTransducer::new(),
            cells,
        })
    }

    fn window(&mut self, rates: &[f32], ticks: &mut Vec<Vec<Event>>) -> Result<()> {
        for (i, &value) in rates.iter().enumerate() {
            self.encoder.push(ReceptorSignal {
                channel: ChannelId((BASE + i) as u64),
                at: SimTime(self.time + 1),
                value,
            })?;
        }
        let mut events = Vec::new();
        for _ in 0..32 {
            self.time += DT;
            self.encoder
                .advance_until(SimTime(self.time), &mut events)?;
            let mut observed = Vec::with_capacity(events.len());
            for event in events.drain(..) {
                let channel = event.channel.0;
                let cell = &mut self.cells[channel as usize - BASE];
                let fired = cell.integrate_input(event.at, event.amplitude)?.is_some();
                observed.push((event.at.0, channel, fired));
            }
            ticks.push(observed);
        }
        Ok(())
    }

    fn block(&mut self, n: u32, input: &mut impl Read, out: &mut impl Write) -> Result<()> {
        let mut ticks = Vec::new();
        let mut bytes = vec![0; WIDTH * 4];
        for _ in 0..n {
            input.read_exact(&mut bytes)?;
            let rates: Vec<_> = bytes
                .chunks_exact(4)
                .map(|x| f32::from_le_bytes(x.try_into().unwrap()))
                .collect();
            if rates.iter().any(|&v| !(0.0..=120.0).contains(&v)) {
                return Err("invalid visual rate".into());
            }
            self.window(&rates, &mut ticks)?;
        }
        let cells: Vec<_> = self
            .cells
            .iter()
            .map(|c| {
                (
                    c.last_update(),
                    c.last_spike(),
                    c.refractory_until(),
                    c.spike_count(),
                    c.activity_trace(),
                    c.input_trace(),
                )
            })
            .collect();
        let report = json!({"ticks":ticks, "cells":cells, "phase":self.encoder});
        serde_json::to_writer(&mut *out, &report)?;
        writeln!(out)?;
        Ok(())
    }
}

fn main() -> Result<()> {
    let mut input = io::stdin().lock();
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut plan = [0; 3];
    for n in &mut plan {
        let mut bytes = [0; 4];
        input.read_exact(&mut bytes)?;
        *n = u32::from_le_bytes(bytes);
    }
    let [prefix, branch, forks] = plan;
    if !(1..=256).contains(&prefix) || branch > 256 || forks > 4 {
        return Err("invalid plan".into());
    }
    let mut bank = Bank::new()?;
    bank.block(prefix, &mut input, &mut out)?;
    for _ in 0..forks {
        bank.clone().block(branch, &mut input, &mut out)?;
    }
    if input.read(&mut [0])? != 0 {
        return Err("unexpected extra data".into());
    }
    out.flush()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn crossing_precedes_zero_and_forks_are_independent() -> Result<()> {
        let mut bank = Bank::new()?;
        let mut ticks = Vec::new();
        bank.window(&[3.125], &mut ticks)?;
        assert!(ticks.iter().all(Vec::is_empty));
        let mut other = bank.clone();
        other.window(&[0.], &mut ticks)?;
        assert_eq!(ticks[32], [(800_001, 4096, true)]);
        assert_eq!(bank.cells[0].spike_count(), 0);
        Ok(())
    }

    #[test]
    fn receptor_during_refractory_interval() -> Result<()> {
        let mut bank = Bank::new()?;
        let mut ticks = Vec::new();
        bank.window(&[2000.], &mut ticks)?;
        assert_eq!(ticks[0][0], (480_501, 4096, true));
        assert_eq!(ticks[0][1], (481_001, 4096, false));
        assert_eq!(ticks[0][2], (481_501, 4096, true));
        Ok(())
    }
}
