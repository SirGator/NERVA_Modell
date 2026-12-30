//! A parallel center-surround circuit driven by the original signed intensities.
//! Every pixel has the same wiring. Only a selected motion relay can silence it.

use super::{BANK, Brain, FIRST, Field, Result, alignment, connect, graph::cell};
use nerva::core::{Network, NeuronId, SimTime};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Settings {
    /// Contrast required by both the excitatory and the inhibitory copy.
    level: u16,
    /// Number of strong responses in the inner square, including the center.
    minimum: u8,
    /// Strength of the outer ring relative to an inner neighbor.
    surround: f32,
    /// Project the selected displacement to the inhibitory relay.
    motion: bool,
    /// Set to zero for a disconnected control with identical contact count.
    veto: f32,
}

impl Settings {
    pub(super) fn valid(self) -> bool {
        (1..=255).contains(&self.level)
            && (2..=9).contains(&self.minimum)
            && (0.0..=1.0).contains(&self.surround)
            && (0.0..=1.6).contains(&self.veto)
    }

    pub(super) fn add(self, net: &mut Network, field: &Field) -> Result<()> {
        let strong = (f32::from(self.level) - 0.5) / 255.;
        // The extra 0.8 from the local contact makes the center necessary
        // even in a dense surround. All arrivals at a pool are simultaneous.
        let pool = 0.8 + (f32::from(self.minimum) - 0.25) * 0.1;
        for (threshold, negative) in [(strong, false), (strong, true), (pool, false), (1., true)] {
            for &p in &field.pixels {
                for _ in 0..2 {
                    cell(net, field, p, threshold, negative)?;
                }
            }
        }
        cell(net, field, 0, 1., true)
    }

    pub(super) fn wire(
        self,
        net: &mut Network,
        field: &Field,
        first: usize,
        last: usize,
    ) -> Result<()> {
        let n = field.pixels.len();
        let outer = first + 2 * n;
        let pool = first + 4 * n;
        let gates = first + 6 * n;
        let shutter = first + 8 * n;
        for relay in alignment::relays(field) {
            connect(
                net,
                relay,
                shutter,
                if self.motion { 1.3 } else { 0. },
                20,
                false,
            )?;
        }
        for (i, &p) in field.pixels.iter().enumerate() {
            let (x, y) = (p % field.width, p / field.width);
            for s in 0..2 {
                let j = 2 * i + s;
                connect(net, first + j, pool + j, 0.9, 20, false)?;
                connect(net, pool + j, gates + j, 0.08, 280, false)?;
                for b in y.saturating_sub(2)..=(y + 2).min(field.height - 1) {
                    for a in x.saturating_sub(2)..=(x + 2).min(field.width - 1) {
                        let d = x.abs_diff(a).max(y.abs_diff(b));
                        let Some(&next) = field.offsets.get(&(b * field.width + a)) else {
                            continue;
                        };
                        let peer = 2 * ((next - FIRST) / BANK) + s;
                        if d == 2 {
                            connect(net, outer + peer, pool + j, self.surround * 0.1, 20, false)?;
                        } else if d == 1 {
                            connect(net, first + peer, pool + j, 0.1, 20, false)?;
                            connect(net, pool + peer, gates + j, 0.08, 280, false)?;
                        }
                    }
                }
                // A veto at 301 us requires both a local strong receptor
                // and a nearby dense pool. Even nine pools cannot drive it alone.
                connect(net, first + j, gates + j, 0.94, 300, false)?;
                connect(net, shutter, gates + j, 1.3, 20, false)?;
                connect(net, gates + j, last + j, self.veto, 40, false)?;
            }
        }
        Ok(())
    }
}

/// Four signed pairs, one common inhibitory cell, then the two support layers.
pub(super) fn stimulate(sim: &mut Brain, n: usize, local: usize, t: u64, value: f32) -> Result<()> {
    let first = sim.network().neuron_count() - 12 * n - 1;
    for offset in [first, first + 2 * n] {
        sim.schedule_external_input(SimTime(t + 1), NeuronId((offset + local) as u64), value)?;
    }
    Ok(())
}
