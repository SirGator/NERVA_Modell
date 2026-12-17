#[allow(dead_code)]
#[path = "../../../../sensor_adaptation/receptors.rs"]
mod receptors;

use receptors::{Grid, Receptors};
use serde::Serialize;
use std::io::Read;
use std::path::Path;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const W: usize = 1280;
const H: usize = 800;
const BYTES: usize = W * H * 3;
const ONSET: f32 = 0.013;
const SECOND: f32 = 0.045;

#[derive(Serialize)]
struct Pixels {
    changed: usize,
    positive: u64,
    negative: u64,
    absolute: u64,
}

#[derive(Serialize)]
struct Field {
    stationary_nonzero: usize,
    difference: Vec<(usize, f32)>,
    standard_1: Vec<(u64, usize)>,
    standard_8: Vec<(u64, usize)>,
    adjusted_8: Option<Vec<(u64, usize)>>,
}

#[derive(Serialize)]
struct Audit {
    pixels: Pixels,
    coarse: Field,
    fine: Field,
}

fn read_rgb(path: &Path) -> Result<Vec<u8>> {
    let mut data = Vec::with_capacity(BYTES);
    std::fs::File::open(path)?
        .take(BYTES as u64 + 1)
        .read_to_end(&mut data)?;
    if data.len() != BYTES {
        return Err("expected one complete RGB frame".into());
    }
    Ok(data)
}

fn pixels(before: &[u8], after: &[u8]) -> Pixels {
    let mut changed = 0;
    let mut positive = 0;
    let mut negative = 0;
    for (before, after) in before.chunks_exact(3).zip(after.chunks_exact(3)) {
        changed += usize::from(before != after);
        for (&a, &b) in before.iter().zip(after) {
            let delta = i16::from(b) - i16::from(a);
            positive += u64::from(delta.max(0) as u16);
            negative += u64::from((-delta).max(0) as u16);
        }
    }
    Pixels {
        changed,
        positive,
        negative,
        absolute: positive + negative,
    }
}

fn quantize(values: &[f32], gain: f32, onset: f32, second: f32) -> Vec<(u64, usize)> {
    let mut pulses = Vec::new();
    for (address, &value) in values.iter().enumerate() {
        let v = gain * value;
        if v.abs() >= onset {
            let address = 2 * address + usize::from(v < 0.);
            let t = 250 + ((1. - (v.abs() / 0.20).min(1.)) * 1_150.) as u64;
            pulses.push((t, address));
            if v.abs() >= second {
                pulses.push((t + 1_200, address));
            }
        }
    }
    pulses.sort_unstable();
    pulses
}

fn field(before: &[u8], after: &[u8], grid: Grid, threshold: Option<f32>) -> Result<Field> {
    let mut sensor = Receptors::new(grid);
    let initial = sensor.pool(before, W, H)?;
    let final_image = sensor.pool(after, W, H)?;
    sensor.tick(&initial, false);
    let stationary = sensor
        .tick(&initial, true)
        .ok_or("missing first difference")?
        .difference;
    let effect = sensor
        .tick(&final_image, true)
        .ok_or("missing final difference")?
        .difference;
    let original_1 = quantize(&effect, 1., ONSET, SECOND);
    let original_8 = quantize(&effect, 8., ONSET, SECOND);
    let adjusted_8 = threshold.map(|value| quantize(&effect, 8., value, value * (SECOND / ONSET)));
    Ok(Field {
        stationary_nonzero: stationary.into_iter().filter(|x| *x != 0.).count(),
        difference: effect
            .into_iter()
            .enumerate()
            .filter(|(_, x)| *x != 0.)
            .collect(),
        standard_1: original_1,
        standard_8: original_8,
        adjusted_8,
    })
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if !(2..=3).contains(&args.len()) {
        return Err("expected BEFORE.rgb AFTER.rgb [threshold]".into());
    }
    let before = read_rgb(Path::new(&args[0]))?;
    let after = read_rgb(Path::new(&args[1]))?;
    let threshold = args
        .get(2)
        .map(|s| -> Result<f32> {
            let value: f32 = s.to_str().ok_or("invalid threshold text")?.parse()?;
            if !value.is_finite() || !(0. ..=ONSET).contains(&value) || value == 0. {
                return Err("invalid positive threshold".into());
            }
            Ok(value)
        })
        .transpose()?;
    serde_json::to_writer(
        std::io::stdout().lock(),
        &Audit {
            pixels: pixels(&before, &after),
            coarse: field(&before, &after, Grid::new(8, 8)?, threshold)?,
            fine: field(&before, &after, Grid::new(32, 20)?, None)?,
        },
    )?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quantizer_threshold_changes_do_not_erase_sign_or_zero() {
        let values = [0., -0.0001, 0.0001];
        assert!(quantize(&values, 8., ONSET, SECOND).is_empty());
        assert_eq!(
            quantize(&values, 8., 0.0005, 0.001),
            vec![(1395, 3), (1395, 4)]
        );
    }
}
