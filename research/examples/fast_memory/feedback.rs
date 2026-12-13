//! A single late volley can overturn the first intent. The two gaps are
//! quantized readout potentials, not truth labels. A tie keeps the first.
use super::{GAP, LIMIT, Polarity, Result, SimTime, cell};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Request {
    gain: u8,
    hold: u16,
    gaps: Vec<(u16, i32)>,
}

pub(super) fn run(r: Request) -> Result<Value> {
    if r.gain > 32 || r.gaps.is_empty() || r.gaps.len() > LIMIT {
        return Err("invalid return path".into());
    }
    let mut relay = cell(0, Polarity::Excitatory, 0.5)?;
    let mut changes = Vec::with_capacity(r.gaps.len());
    for (i, (early, late)) in r.gaps.into_iter().enumerate() {
        if !(-65535..=65535).contains(&late) {
            return Err("invalid feedback gap".into());
        }
        // Every magnitude is below 2^22, so these integer totals remain
        // exactly representable in f32. Integrate both signs at one time.
        let effect = i32::from(r.gain) * late;
        let plus = effect.max(0);
        let minus = 8 * i32::from(early) + i32::from(r.hold) + (-effect).max(0);
        let change = relay
            .integrate_input_with_components(
                SimTime((i as u64 + 1) * GAP),
                (plus - minus) as f32,
                (plus + minus) as f32,
                minus as f32,
            )?
            .is_some();
        if change != (plus > minus) {
            return Err("feedback neuron mismatch".into());
        }
        changes.push(change);
    }
    Ok(json!(changes))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_crossing_and_reset() -> Result<()> {
        let job = |gain| Request {
            gain,
            hold: 3,
            gaps: vec![(0, 2), (1, 5), (1, 6), (0, -65535), (0, 1), (65535, 65535)],
        };
        assert_eq!(
            run(job(2))?,
            json!([true, false, true, false, false, false])
        );
        assert_eq!(run(job(0))?, json!(vec![false; 6]));
        let edges = Request {
            gain: 32,
            hold: 65535,
            gaps: vec![(65535, -65535), (65535, 65535)],
        };
        assert_eq!(run(edges)?, json!([false, true]));
        Ok(())
    }
    #[test]
    fn reject_invalid_gaps() {
        for (gain, late) in [(33, 0), (1, 65536), (0, i32::MIN)] {
            assert!(
                run(Request {
                    gain,
                    hold: 0,
                    gaps: vec![(0, late)]
                })
                .is_err()
            );
        }
    }
}
