//! Nested sparse projections from action-copy cells. No key layout or trial data.
use super::*;

pub const CAP: usize = 32768;

// SplitMix64 followed by rejection of the incomplete residue class.
fn sample(seed: &mut u64, n: usize) -> usize {
    let n = n as u64;
    loop {
        *seed = seed.wrapping_add(0x9e3779b97f4a7c15);
        let mut x = *seed;
        x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        x ^= x >> 31;
        if x >= n.wrapping_neg() % n {
            return (x % n) as usize;
        }
    }
}

pub fn connect(net: &mut Network, ports: usize, count: usize, mut seed: u64) -> Result<()> {
    for cell in 0..count {
        let mut inputs = [usize::MAX; 3];
        for i in 0..inputs.len() {
            loop {
                let p = sample(&mut seed, ports);
                if !inputs[..i].contains(&p) {
                    inputs[i] = p;
                    break;
                }
            }
            net.add_synapse(Synapse::new(
                SynapseId((ports + 3 * cell + i) as u64),
                id(COPY + inputs[i]),
                id(COPY + 2 * ports + cell),
                Weight::new(0.92)?,
                10,
                false,
            )?)?;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn make(count: usize) -> Result<Circuit> {
        Circuit::with_width(
            Settings {
                ports: 5,
                arm: Arm::Plastic,
                depression: 0.0004,
                noise_seed: None,
                noise_steps: 0,
            },
            count,
            91,
            300.,
        )
    }

    #[test]
    fn nested_wiring_distinct_inputs_and_no_motor_shortcut() -> Result<()> {
        let graph = |n| -> Result<Vec<_>> {
            let net = make(n)?;
            Ok(net
                .sim
                .network()
                .synapses()
                .skip(5)
                .map(|s| (s.pre(), s.post()))
                .collect())
        };
        let expanded = graph(64)?;
        assert_eq!(&expanded[..48], graph(16)?);
        for (i, chunk) in expanded.chunks_exact(3).enumerate() {
            assert_eq!(
                chunk
                    .iter()
                    .map(|p| p.0.0)
                    .collect::<std::collections::BTreeSet<_>>()
                    .len(),
                3
            );
            assert!(chunk.iter().all(
                |&(a, b)| (COPY..COPY + 5).contains(&(a.0 as usize)) && b == id(COPY + 10 + i)
            ));
        }
        Ok(())
    }

    #[test]
    fn close_copies_recruit_selective_cells() -> Result<()> {
        for lag in [600, 1200] {
            let mut net = make(256)?;
            let first = net.timed(&[], Some(2), lag, true)?;
            let second = net.timed(&[], Some(3), WINDOW - lag, true)?;
            assert_eq!(first["spikes"].as_array().unwrap().len(), 1);
            let active = second["spikes"].as_array().unwrap().len() - 1;
            assert_eq!(active > 0, lag == 600);
        }
        Ok(())
    }
}
