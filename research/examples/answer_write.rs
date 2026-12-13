//! Output trace bank. Input is a batch of selected motor addresses.
//! There is no access to tokens, examples or answers in this process.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity},
    math::Position3D,
    primitives::SimTime,
};
use std::io::{self, Read, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const REST: u16 = u16::MAX;
const MAX_BATCH: usize = 256;
const MAX_ACTIONS: usize = 512;
const LIMIT: usize = 64;
const PERIOD: u64 = 1000;

struct Bank {
    cells: Vec<Neuron>,
    width: usize,
    step: usize,
}

impl Bank {
    fn new(batch: usize, width: usize) -> Result<Self> {
        if !(1..=MAX_BATCH).contains(&batch) || !(1..=MAX_ACTIONS).contains(&width) {
            return Err("invalid size".into());
        }
        let mut config = NeuronConfig {
            resting_potential: 0.,
            threshold: 1.,
            reset_potential: 0.,
            refractory_period_us: 0,
            activity_trace_tau_us: PERIOD as f32 / 4f32.ln(),
            ..Default::default()
        };
        config.intrinsic.threshold_adaptation_gain = 1.;
        config.intrinsic.threshold_adaptation_tau_us = PERIOD as f32 * 16.;
        let cells = (0..batch * width)
            .map(|i| {
                Neuron::new(
                    NeuronId(i as u64),
                    Position3D::ORIGIN,
                    Polarity::Excitatory,
                    None,
                    config,
                    SimTime::ZERO,
                )
            })
            .collect::<std::result::Result<Vec<_>, _>>()?;
        Ok(Self {
            cells,
            width,
            step: 0,
        })
    }

    fn emit(&mut self, addresses: &[u16]) -> Result<Vec<[f32; 2]>> {
        if self.step >= LIMIT
            || addresses.len() != self.cells.len() / self.width
            || addresses
                .iter()
                .any(|&a| a != REST && usize::from(a) >= self.width)
        {
            return Err("invalid motor request".into());
        }
        self.step += 1;
        let time = SimTime(PERIOD * self.step as u64);
        let mut values = Vec::with_capacity(self.cells.len());
        for (row, &address) in self.cells.chunks_exact_mut(self.width).zip(addresses) {
            for (j, cell) in row.iter_mut().enumerate() {
                cell.advance_to(time)?;
                if j == usize::from(address) {
                    // External competition has selected this address. Give this
                    // one cell the compensating pulse needed to cross threshold.
                    let pulse = cell.threshold();
                    if cell.integrate_input(time, pulse)?.is_none() {
                        return Err("missing motor spike".into());
                    }
                }
                let traces = [
                    cell.activity_trace(),
                    cell.intrinsic_state().threshold_adaptation,
                ];
                if !traces.iter().all(|v| v.is_finite() && *v >= 0.) {
                    return Err("invalid trace".into());
                }
                values.push(traces);
            }
        }
        Ok(values)
    }
}

fn main() -> Result<()> {
    // At every boundary the sender can start another independent batch
    // with an R record, or finish the process at clean EOF.
    let mut input = io::stdin().lock();
    let mut output = io::BufWriter::new(io::stdout().lock());
    let mut op = [0u8; 1];
    let mut bank = None;
    while input.read(&mut op)? != 0 {
        match op[0] {
            b'R' => {
                let mut header = [0u8; 4];
                input.read_exact(&mut header)?;
                let [a, b, c, d] = header;
                bank = Some(Bank::new(
                    u16::from_le_bytes([a, b]) as usize,
                    u16::from_le_bytes([c, d]) as usize,
                )?);
            }
            b'E' => {
                let b = bank.as_mut().ok_or("reset expected")?;
                let count = b.cells.len() / b.width;
                let mut words = vec![0u8; 2 * count];
                input.read_exact(&mut words)?;
                let selected: Vec<_> = words
                    .as_chunks::<2>()
                    .0
                    .iter()
                    .map(|p| u16::from_le_bytes([p[0], p[1]]))
                    .collect();
                for pair in b.emit(&selected)? {
                    for val in pair {
                        output.write_all(&val.to_le_bytes())?;
                    }
                }
                output.flush()?;
            }
            _ => return Err("unknown request".into()),
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn short_and_persistent_history() -> Result<()> {
        let mut net = Bank::new(1, 2)?;
        assert_eq!(net.emit(&[0])?, [[1., 1.], [0., 0.]]);
        let s = (-1f32 / 16.).exp();
        let second = net.emit(&[1])?;
        assert_eq!(second, [[0.25, s], [1., 1.]]);
        let third = net.emit(&[0])?;
        assert_eq!(third, [[1.0625, 1. + s * s], [0.25, s]]);
        assert_eq!(net.cells[0].spike_count(), 2);
        Ok(())
    }

    #[test]
    fn independent_histories() -> Result<()> {
        let mut net = Bank::new(2, 2)?;
        net.emit(&[0, 1])?;
        let got = net.emit(&[REST, 1])?;
        assert_eq!(got[0][0], 0.25);
        assert_eq!(got[2], [0., 0.]);
        assert_eq!(got[3][0], 1.25);
        assert_eq!(net.cells[3].spike_count(), 2);
        Ok(())
    }

    #[test]
    fn repeated_emission() -> Result<()> {
        let mut net = Bank::new(1, 1)?;
        for _ in 0..LIMIT {
            let state = net.emit(&[0])?;
            assert!(state[0][0] >= 1. && state[0][0] < 1.334);
            assert!(state[0][1] >= 1. && state[0][1] < 17.);
        }
        assert!(net.emit(&[REST]).is_err());
        Ok(())
    }

    #[test]
    fn invalid_addresses_before_mutation() -> Result<()> {
        assert!(Bank::new(1, 0).is_err());
        assert!(Bank::new(MAX_BATCH + 1, 1).is_err());
        let mut net = Bank::new(2, 3)?;
        assert!(net.emit(&[0, 3]).is_err());
        assert!(net.emit(&[0]).is_err());
        assert_eq!(net.step, 0);
        Ok(())
    }
}
