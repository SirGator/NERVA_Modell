//! Image-only receptor measurements, without loading a motor or learning host.
#[allow(dead_code)]
#[path = "../sensor_adaptation/receptors.rs"]
mod receptors;

use receptors::{Grid, Receptors};
use serde::Serialize;
use serde_json::{Value, json};
use std::io::{BufRead, Write};
use std::path::PathBuf;

const W: usize = 1280;
const H: usize = 800;
const TOP: usize = 720;
const BOTTOM: usize = 768;
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

// Same signs, quantisation, timing and dose as baby1_native::transduce.
// The retrospective comparison checks all receptor spikes against its log.
fn code(signal: &[f32], gain: f32) -> Vec<(u64, usize)> {
    let mut pulses = Vec::new();
    for (a, x) in signal.iter().enumerate() {
        let v = gain * x;
        if v.abs() >= 0.013 {
            let address = 2 * a + usize::from(v < 0.);
            let t = 250 + ((1. - (v.abs() / 0.20).min(1.)) * 1_150.) as u64;
            pulses.push((t, address));
            if v.abs() >= 0.045 {
                pulses.push((t + 1200, address));
            }
        }
    }
    pulses.sort_unstable();
    pulses
}

fn evaluate(grid: Grid, history: &[Vec<f32>], x: &[f32]) -> Result<Value> {
    let mut sensor = Receptors::new(grid);
    for values in history {
        sensor.tick(values, false);
    }
    let y = sensor.tick(x, true).ok_or("no signal")?;
    let mut result = json!({});
    for (name, signal) in [
        ("contrast", y.contrast),
        ("difference", y.difference),
        ("residual", y.residual),
    ] {
        for gain in [1, 8] {
            result[format!("{name}_{gain}")] = json!(code(&signal, gain as f32));
        }
    }
    Ok(result)
}

#[derive(Serialize)]
struct Changes {
    pixels: usize,
    band: usize,
    pooled: usize,
}

fn step(
    grid: Grid,
    history: &mut Vec<Vec<f32>>,
    previous: Option<&[u8]>,
    current: &[u8],
    bands: bool,
) -> Result<Value> {
    let pool = grid.pool(current, W, H)?;
    let mut result = json!({"actual":evaluate(grid,history,&pool)?});
    if let Some(prior) = previous {
        let last = history.last().ok_or("missing prior")?;
        result["repeat"] = evaluate(grid, history, last)?;
        let changed = |a: &[u8], b: &[u8]| {
            a.chunks_exact(3)
                .zip(b.chunks_exact(3))
                .filter(|(p, q)| p != q)
                .count()
        };
        let range = TOP * 3 * W..BOTTOM * 3 * W;
        result["changes"] = json!(Changes {
            pixels: changed(prior, current),
            band: changed(&prior[range.clone()], &current[range.clone()]),
            pooled: pool.iter().zip(last).filter(|(a, b)| a != b).count(),
        });
        if bands {
            // External attribution controls, never written to history.
            let mut inside = prior.to_vec();
            inside[range.clone()].copy_from_slice(&current[range.clone()]);
            let mut outside = current.to_vec();
            outside[range.clone()].copy_from_slice(&prior[range]);
            result["band"] = evaluate(grid, history, &grid.pool(&inside, W, H)?)?;
            result["outside"] = evaluate(grid, history, &grid.pool(&outside, W, H)?)?;
        }
    }
    history.push(pool);
    Ok(result)
}

fn main() -> Result<()> {
    let bands = std::env::args().nth(1).as_deref() == Some("--diagnose-bands");
    let grid = Grid::new(8, 8)?;
    let mut history = Vec::new();
    let mut previous: Option<Vec<u8>> = None;
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        if history.len() >= 49 {
            return Err("unexpected trajectory length".into());
        }
        let path: PathBuf = serde_json::from_str(&line?)?;
        let current = std::fs::read(path)?;
        let result = step(grid, &mut history, previous.as_deref(), &current, bands)?;
        previous = Some(current);
        writeln!(out, "{result}")?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn signs_and_delays() {
        assert_eq!(
            code(&[0., -0.2, 0.02], 1.),
            vec![(250, 3), (1285, 4), (1450, 3)]
        );
    }

    #[test]
    fn shared_prefix_and_repetition() -> Result<()> {
        let grid = Grid::new(8, 8)?;
        let first = vec![0.; 192];
        let mut next = first.clone();
        next[3] = 0.05;
        let p = evaluate(grid, std::slice::from_ref(&first), &next)?;
        assert_eq!(p["difference_8"], p["residual_8"]);
        let r = evaluate(grid, &[first, next.clone()], &next)?;
        assert_eq!(r["difference_8"], json!([]));
        assert_ne!(r["residual_8"], json!([]));
        Ok(())
    }
}
