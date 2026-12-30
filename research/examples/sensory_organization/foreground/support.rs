//! Two layers of same-polarity cells between retinal residuals and electrode measurement.
//! The first combines a local input with its neighbors. The second can recover
//! a weak edge from nearby concurrent activity, but still needs its own residual.

use super::{
    BANK, FIRST, Field, IMAGE, RESIDUAL, Result, alignment, connect, contrast, graph::cell,
    neighbors,
};
use nerva::core::Network;
use serde::{Deserialize, Serialize};

pub(super) const DELAY: u64 = 20;
const LOCAL: f32 = 0.94;
const CONTEXT: f32 = 0.08;

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Span {
    /// Radius of the allocated square. Contacts outside the selected rings
    /// remain in the graph with zero gain for matched wiring comparisons.
    radius: usize,
    inner: usize,
    outer: usize,
}

impl Span {
    fn valid(self, gain: f32) -> bool {
        (1..=4).contains(&self.radius)
            && (1..=self.radius).contains(&self.outer)
            && (1..=self.outer).contains(&self.inner)
            && gain * ((self.inner..=self.outer).map(|d| 8 * d).sum::<usize>() as f32) < 1.
    }

    fn inputs(self, p: usize, w: usize, h: usize) -> impl Iterator<Item = (usize, bool)> {
        let x = p % w;
        let y = p / w;
        let rows = y.saturating_sub(self.radius)..=(y + self.radius).min(h - 1);
        rows.flat_map(move |row| {
            let cols = x.saturating_sub(self.radius)..=(x + self.radius).min(w - 1);
            cols.filter_map(move |col| {
                let d = x.abs_diff(col).max(y.abs_diff(row));
                (d != 0).then_some((row * w + col, (self.inner..=self.outer).contains(&d)))
            })
        })
    }
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Settings {
    pub center: f32,
    pub lateral: f32,
    pub restore: bool,
    pub learn: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    span: Option<Span>,
    /// Constrain supported impulses using the first successful alignment.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub(super) focus: Option<alignment::Focus>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub(super) contrast: Option<contrast::Settings>,
}

impl Settings {
    pub(super) fn valid(&self) -> bool {
        (super::INITIAL..=1.0).contains(&self.center)
            && (0.0..=0.1).contains(&self.lateral)
            && self.span.is_none_or(|s| s.valid(self.lateral))
            && self
                .contrast
                .is_none_or(|c| self.focus.is_some() && c.valid())
    }

    pub(super) fn wire(&self, net: &mut Network, field: &Field, plastic: bool) -> Result<()> {
        let guards = net.neuron_count();
        if self.focus.is_some() {
            for &p in &field.pixels {
                for _ in 0..2 {
                    cell(net, field, p, 1., true)?;
                }
            }
        }
        let contrast = net.neuron_count();
        if let Some(c) = self.contrast {
            c.add(net, field)?;
        }
        let start = net.neuron_count();
        let size = field.pixels.len();
        let last = start + 2 * size;
        let span = self.span.unwrap_or(Span {
            radius: 1,
            inner: 1,
            outer: 1,
        });
        for _ in 0..2 {
            for &p in &field.pixels {
                for _ in 0..2 {
                    cell(net, field, p, 1., false)?;
                }
            }
        }
        if let Some(focus) = self.focus {
            focus.wire(net, field, guards, last)?;
        }
        if let Some(c) = self.contrast {
            c.wire(net, field, contrast, last)?;
        }
        for (i, (&p, &base)) in field.offsets.iter().enumerate() {
            for sign in 0..2 {
                let j = 2 * i + sign;
                let local = base + RESIDUAL + sign;
                connect(net, local, last + j, LOCAL, 2 * DELAY, false)?;
                connect(net, start + j, last + j, CONTEXT, DELAY, false)?;
                for (q, active) in span.inputs(p, field.width, field.height) {
                    if let Some(&next) = field.offsets.get(&q) {
                        connect(
                            net,
                            next + RESIDUAL + sign,
                            start + j,
                            if active { self.lateral } else { 0. },
                            DELAY,
                            false,
                        )?;
                    }
                }
                for q in neighbors(p, field.width, field.height) {
                    if let Some(&next) = field.offsets.get(&q) {
                        let peer = 2 * ((next - FIRST) / BANK) + sign;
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
