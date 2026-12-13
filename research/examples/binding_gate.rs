//! One binary request per trial: bit 0 is prior admission, bit 1 a new request.
//! Return spike bits for a fresh cell, a short delay and a longer delay.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity},
    math::Position3D,
    primitives::SimTime,
};
use std::io::{self, Read, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn trial(previous: bool, request: bool, delay: Option<u64>) -> Result<bool> {
    let conf = NeuronConfig {
        membrane_tau_us: 16_000.,
        threshold: 1.,
        resting_potential: 0.,
        reset_potential: 0.,
        ..Default::default()
    };
    let mut gate = Neuron::new(
        NeuronId(0),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        conf,
        SimTime::ZERO,
    )?;
    if delay.is_some() && !previous && gate.integrate_input(SimTime(1_000), -1.)?.is_some() {
        return Err("unexpected first spike".into());
    }
    let time = SimTime(1_000 + delay.unwrap_or(4_000));
    let input = if request { 1.5 } else { 0. };
    Ok(gate.integrate_input(time, input)?.is_some())
}

fn run(value: u8) -> Result<u8> {
    if value > 3 {
        return Err("unexpected input bits".into());
    }
    let mut result = 0;
    for (i, delay) in [None, Some(4_000), Some(16_000)].into_iter().enumerate() {
        if trial(value & 1 != 0, value & 2 != 0, delay)? {
            result |= 1 << i;
        }
    }
    Ok(result)
}

fn main() -> Result<()> {
    let mut stream = io::stdin().lock();
    let mut output = io::stdout().lock();
    let mut buf = [0; 4096];
    loop {
        let n = stream.read(&mut buf)?;
        if n == 0 {
            break;
        }
        for item in &mut buf[..n] {
            *item = run(*item)?;
        }
        output.write_all(&buf[..n])?;
    }
    output.flush()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn all_histories() -> Result<()> {
        assert_eq!([run(0)?, run(1)?, run(2)?, run(3)?], [0, 0, 5, 7]);
        assert!(run(4).is_err());
        Ok(())
    }

    #[test]
    fn expiry() -> Result<()> {
        // With inhibition, emission starts at the first whole microsecond
        // after 16000 * ln(2). Each trial uses a new cell.
        assert!(!trial(false, true, Some(11_090))?);
        assert!(trial(false, true, Some(11_091))?);
        assert!(trial(true, true, Some(11_090))?);
        Ok(())
    }
}
