//! Nested sparse projections from action copies or sensors. No key layout or trial data.
use super::*;

pub const CAP: usize = 32768;
pub const FIELD_CAP: usize = 131072;

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum Projection {
    Copies,
    DirectedCopies,
    Sensory,
}

pub(super) fn field_size(count: usize) -> bool {
    matches!(
        count,
        0 | 256 | 1024 | 4096 | 16384 | 32768 | 65536 | FIELD_CAP
    )
}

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

pub(super) fn triple(seed: &mut u64, ports: usize) -> [usize; 3] {
    let mut inputs = [usize::MAX; 3];
    for i in 0..inputs.len() {
        loop {
            let p = sample(seed, ports);
            if !inputs[..i].contains(&p) {
                inputs[i] = p;
                break;
            }
        }
    }
    inputs
}

pub(super) fn connect(
    net: &mut Network,
    ports: usize,
    count: usize,
    mut seed: u64,
    projection: Projection,
) -> Result<()> {
    let (base, sources) = match projection {
        Projection::Sensory => (0, COPY),
        Projection::Copies | Projection::DirectedCopies => (COPY, ports),
    };
    for cell in 0..count {
        for (i, input) in triple(&mut seed, sources).into_iter().enumerate() {
            let weight = match projection {
                Projection::Sensory => 0.55,
                // In E6d the first random input stays strong. A weaker input
                // can precede it but cannot complete a pair at a 600 us gap.
                Projection::DirectedCopies if i > 0 => 0.84,
                _ => 0.92,
            };
            net.add_synapse(Synapse::new(
                SynapseId((ports + 3 * cell + i) as u64),
                id(base + input),
                id(COPY + 2 * ports + cell),
                Weight::new(weight)?,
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
    fn only_a_weak_then_strong_pair_recruits_the_asymmetric_cell() -> Result<()> {
        let base = make(1)?;
        let inputs: Vec<_> = base
            .sim
            .network()
            .synapses()
            .skip(5)
            .map(|s| s.pre().0 as usize - COPY)
            .collect();
        for (i, j, gap, fire) in [
            (1, 0, 600, true),
            (2, 0, 600, true),
            (0, 1, 600, false),
            (1, 2, 600, false),
            (1, 0, 1200, false),
        ] {
            let mut net = Circuit::with_inputs(make(0)?.cfg, 1, 91, 300., true)?;
            net.timed(&[], Some(inputs[i]), gap, true)?;
            let answer = net.timed(&[], Some(inputs[j]), WINDOW - gap, true)?;
            assert_eq!(
                answer["spikes"].as_array().unwrap().len(),
                if fire { 2 } else { 1 }
            );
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
