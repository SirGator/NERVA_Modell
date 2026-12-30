//! Two layers of same-polarity cells between retinal residuals and electrode measurement.
//! The first combines a local input with eight neighbors. The second can recover
//! a weak edge from nearby concurrent activity, but still needs its own residual.

use super::{BANK, FIRST, Field, IMAGE, RESIDUAL, Result, connect, graph::cell, neighbors};
use nerva::core::Network;
use serde::{Deserialize, Serialize};

pub(super) const DELAY: u64 = 20;
const LOCAL: f32 = 0.94;
const CONTEXT: f32 = 0.08;

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Settings {
    pub center: f32,
    pub lateral: f32,
    pub restore: bool,
    pub learn: bool,
}

impl Settings {
    pub(super) fn valid(&self) -> bool {
        (super::INITIAL..=1.0).contains(&self.center) && (0.0..=0.1).contains(&self.lateral)
    }

    pub(super) fn wire(&self, net: &mut Network, field: &Field, plastic: bool) -> Result<()> {
        let start = net.neuron_count();
        let size = field.pixels.len();
        let last = start + 2 * size;
        for _ in 0..2 {
            for &p in &field.pixels {
                for _ in 0..2 {
                    cell(net, field, p, 1., false)?;
                }
            }
        }
        for (i, (&p, &base)) in field.offsets.iter().enumerate() {
            for sign in 0..2 {
                let j = 2 * i + sign;
                let local = base + RESIDUAL + sign;
                connect(net, local, last + j, LOCAL, 2 * DELAY, false)?;
                connect(net, start + j, last + j, CONTEXT, DELAY, false)?;
                for q in neighbors(p, field.width, field.height) {
                    if let Some(&next) = field.offsets.get(&q) {
                        let peer = 2 * ((next - FIRST) / BANK) + sign;
                        connect(
                            net,
                            next + RESIDUAL + sign,
                            start + j,
                            self.lateral,
                            DELAY,
                            false,
                        )?;
                        // Keep the entire contact footprint in the isolated control.
                        let gain = if self.restore { CONTEXT } else { 0. };
                        connect(net, start + peer, last + j, gain, DELAY, false)?;
                    }
                }
            }
        }
        // Keep the potentially plastic central projection contiguous. A learned
        // contact belongs to an absolute pixel and sign, never to a probe index.
        for (i, &base) in field.offsets.values().enumerate() {
            for sign in 0..2 {
                connect(
                    net,
                    base + RESIDUAL + sign,
                    start + 2 * i + sign,
                    self.center,
                    DELAY,
                    self.learn && plastic,
                )?;
            }
        }
        Ok(())
    }
}

pub(super) fn readout(
    field: &Field,
    spikes: &[(usize, u64)],
    cells: usize,
    raw: &[i32],
) -> Result<Vec<i32>> {
    let first = cells - 2 * field.pixels.len();
    let mut result = Vec::new();
    for &(id, t) in spikes {
        if id < first {
            continue;
        }
        let local = id - first;
        if t != IMAGE + 2 * DELAY || local >= 2 * field.pixels.len() {
            return Err("invalid support transmission".into());
        }
        let p = field.pixels[local / 2] as i32 + 1;
        let v = if local % 2 == 0 { p } else { -p };
        if raw
            .binary_search_by_key(&p, |x| x.abs())
            .ok()
            .map(|j| raw[j])
            != Some(v)
        {
            return Err("unsupported retinal address".into());
        }
        result.push(v)
    }
    Ok(result)
}
