//! Algorithmic stimuli, generated independently of the simulator.
use super::*;
use std::collections::BTreeMap;

pub(super) fn generate(factor: usize, scaled: bool, seed: u64) -> Result<Value> {
    if !(1..=8).contains(&factor) {
        return Err("invalid scale".into());
    }
    let mut frames = Vec::new();
    let mut rng = Noise(seed);
    let pitch = if scaled { factor } else { 1 };
    for _ in 0..6 {
        let mut points = BTreeMap::new();
        while points.len() < 32 {
            let position = rng.draw() as usize % 100;
            let hue = std::array::from_fn::<_, 3, _>(|_| (rng.draw() % 180 + 65) as i16);
            points.insert(position, hue);
        }
        for (x, y, attenuation, noise) in [
            (12, 19, 0, 0),
            (46, 36, 0, 0),
            (75, 64, 0, 0),
            (96, 49, 12, 0),
            (126, 10, 0, 1),
        ] {
            let mut changes = BTreeMap::new();
            for (&pos, hue) in &points {
                for dx in 0..pitch {
                    for dy in 0..pitch {
                        let u = x * factor + pos % 10 * pitch + dx;
                        let v = y * factor + pos / 10 * pitch + dy;
                        changes.insert(v * 160 * factor + u, hue.map(|a| a - attenuation));
                    }
                }
            }
            if noise == 1 {
                // A background component moves independently of the object.
                for k in 0..8 {
                    let addr = (88 * 160 * factor + 40 + k) * factor;
                    changes.insert(addr, [84, -93, 51]);
                }
            }
            frames.push(Packet {
                changes: changes.into_iter().collect(),
                compact: vec![],
            });
        }
    }
    Ok(json!(frames))
}
