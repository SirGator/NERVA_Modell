//! Both the laboratory raster and the guest pass through the same transducer.
//! Channel and polarity preferences vary by receptor. No glyph or object lookup.

use super::{BODY, Draw, OUTPUTS, Result};
use serde::{Deserialize, Serialize};

pub const SIDE: usize = 16;
pub const MAX_PIXELS: usize = 4096 * 2160;

#[derive(Clone, Serialize, Deserialize)]
pub struct Frame {
    pub width: usize,
    pub height: usize,
    pub rgb: Vec<u8>,
}

impl Frame {
    pub fn bytes(w: usize, h: usize) -> Result<usize> {
        let pixels = w.checked_mul(h).ok_or("overflow")?;
        if pixels == 0 || pixels > MAX_PIXELS {
            return Err("invalid raster".into());
        }
        Ok(3 * pixels)
    }
    pub fn validate(&self) -> Result<()> {
        if Self::bytes(self.width, self.height)? != self.rgb.len() {
            return Err("bad frame size".into());
        }
        Ok(())
    }
    pub fn blank() -> Self {
        Self {
            width: SIDE,
            height: SIDE,
            rgb: vec![0; SIDE * SIDE * 3],
        }
    }

    // Only the external laboratory owns this surface and the actuator mapping.
    pub fn toggle(&mut self, sites: &[usize]) {
        for &id in sites {
            for c in &mut self.rgb[3 * id..3 * id + 3] {
                *c = 255 - *c;
            }
        }
    }
}

pub fn ports(family: u64) -> Vec<Vec<usize>> {
    let mut draw = Draw(family ^ 0x5168);
    let mut chosen = Vec::new();
    for tile in draw.sample(12, None, OUTPUTS) {
        let start = 4 * (tile % 4) + 64 * (tile / 4);
        let mut sites = (0..16)
            .map(|p| start + (p % 4) + SIDE * (p / 4))
            .collect::<Vec<_>>();
        let perm = draw.sample(sites.len(), None, sites.len());
        sites = perm.iter().map(|&i| sites[i]).collect();
        chosen.push(sites);
    }
    chosen
}

#[derive(Serialize, Deserialize)]
pub struct Retina {
    pub previous: Option<Frame>,
    preference: Vec<[f32; 6]>,
}

impl Retina {
    pub fn new(family: u64) -> Self {
        let mut rng = Draw(family ^ 0x756fa255);
        Self {
            previous: None,
            preference: (0..BODY)
                .map(|_| std::array::from_fn(|_| 0.8 + 0.4 * rng.unit()))
                .collect(),
        }
    }
    pub fn validate(&self) -> Result<()> {
        if self.preference.len() != BODY
            || !self
                .preference
                .iter()
                .flatten()
                .all(|x| (0.79..=1.21).contains(x))
        {
            return Err("invalid receptors".into());
        }
        if let Some(frame) = &self.previous {
            frame.validate()?;
        }
        Ok(())
    }

    pub fn sense(
        &self,
        frame: &Frame,
        baseline: Option<&Frame>,
    ) -> Result<(Vec<(usize, f32)>, usize)> {
        frame.validate()?;
        if let Some(p) = baseline
            && (p.width != frame.width || p.height != frame.height)
        {
            return Err("resolution changed within stream".into());
        }
        let mut changed = 0;
        let mut drive = [0.; BODY];
        for (i, p) in frame.rgb.chunks_exact(3).enumerate() {
            let q = baseline.map_or(&[0u8; 3][..], |x| &x.rgb[3 * i..3 * i + 3]);
            if p == q {
                continue;
            }
            changed += 1;
            let x = (i % frame.width) * SIDE / frame.width;
            let y = (i / frame.width) * SIDE / frame.height;
            let id = y * SIDE + x;
            let id = if id >= BODY { id - SIDE } else { id };
            let mut input = 0.;
            for c in 0..3 {
                let delta = i32::from(p[c]) - i32::from(q[c]);
                input +=
                    delta.abs() as f32 * self.preference[id][2 * c + usize::from(delta > 0)] / 765.;
            }
            // Small shoulders on the nearest horizontal and vertical neighbours.
            drive[id] += input;
            for near in [
                id.checked_sub(SIDE),
                id.checked_add(SIDE),
                if x > 0 { id.checked_sub(1) } else { None },
                if x + 1 < SIDE {
                    id.checked_add(1)
                } else {
                    None
                },
            ]
            .into_iter()
            .flatten()
            {
                if near < BODY {
                    drive[near] += 0.025 * input;
                }
            }
        }
        // Saturating local transduction. Constant rasters are silent.
        Ok((
            drive
                .into_iter()
                .enumerate()
                .filter(|(_, x)| *x > 0.)
                .map(|(i, x)| (i, (1.8 * x).min(1.95)))
                .collect(),
            changed,
        ))
    }
}
