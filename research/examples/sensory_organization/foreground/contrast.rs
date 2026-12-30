//! A parallel center-surround circuit driven by the original signed intensities.
//! Every pixel has the same wiring. Only a selected motion relay can silence it.

use super::{BANK, Brain, FIRST, Field, Result, alignment, connect, graph::cell};
use nerva::core::{Network, NeuronId, SimTime};
use serde::{Deserialize, Serialize};

/// Four excitatory paths with different gaps in their inhibitory surrounds.
/// The same connections exist when a control changes only their strengths.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Edges {
    faint: u16,
    open: bool,
    weak: bool,
    solid: bool,
}

const DIRECTIONS: usize = 4;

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
    #[serde(skip_serializing_if = "Option::is_none")]
    edges: Option<Edges>,
}

impl Settings {
    pub(super) fn valid(self) -> bool {
        (1..=255).contains(&self.level)
            && (2..=9).contains(&self.minimum)
            && (0.0..=1.0).contains(&self.surround)
            && (0.0..=1.6).contains(&self.veto)
            && self
                .edges
                .is_none_or(|e| (1..self.level).contains(&e.faint))
    }

    fn layers(self) -> usize {
        if self.edges.is_some() { 10 } else { 4 }
    }

    pub(super) fn add(self, net: &mut Network, field: &Field) -> Result<()> {
        let strong = (f32::from(self.level) - 0.5) / 255.;
        let faint = self
            .edges
            .map_or(strong, |e| (f32::from(e.faint) - 0.5) / 255.);
        // The extra 0.8 from the local contact makes the center necessary
        // even in a dense surround. All arrivals at a pool are simultaneous.
        let pool = 0.8 + (f32::from(self.minimum) - 0.25) * 0.1;
        let layers = [
            (strong, false),
            (faint, true),
            (pool, false),
            (0.85, true),
            (1., false),
            (1., false),
            (1., false),
            (1., false),
            (1., false),
            (1., true),
        ];
        let basic = [(strong, false), (faint, true), (pool, false), (1., true)];
        for &(threshold, negative) in if self.edges.is_some() {
            &layers[..]
        } else {
            &basic[..]
        } {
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
        let shutter = first + 2 * self.layers() * n;
        let gates = shutter - 2 * n;
        let solid = pool + 2 * n;
        let side = solid + 2 * n;
        let merged = gates - 2 * n;
        let (source, delay) = if self.edges.is_some() {
            (merged, 240)
        } else {
            (pool, 280)
        };
        let weak = if self.edges.is_some_and(|e| e.weak) {
            0.35
        } else {
            0.
        };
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
                connect(net, source + j, gates + j, 0.08, delay, false)?;
                if let Some(e) = self.edges {
                    connect(net, first + j, solid + j, 0.1, 20, false)?;
                    // A dense pool and the separate nine-site detector reach
                    // the four cells together. Any open path can drive the union.
                    for d in 0..DIRECTIONS {
                        let dst = side + 2 * n * d + j;
                        connect(net, pool + j, dst, 1.25, 20, false)?;
                        connect(
                            net,
                            solid + j,
                            dst,
                            if e.solid { 1.25 } else { 0. },
                            20,
                            false,
                        )?;
                        connect(net, dst, merged + j, 1.2, 20, false)?;
                    }
                }
                for b in y.saturating_sub(2)..=(y + 2).min(field.height - 1) {
                    for a in x.saturating_sub(2)..=(x + 2).min(field.width - 1) {
                        let d = x.abs_diff(a).max(y.abs_diff(b));
                        let Some(&next) = field.offsets.get(&(b * field.width + a)) else {
                            continue;
                        };
                        let peer = 2 * ((next - FIRST) / BANK) + s;
                        if d == 2 {
                            if let Some(e) = self.edges {
                                let gaps = [a + 2 == x, b + 2 == y, a == x + 2, b == y + 2];
                                for (dir, gap) in gaps.into_iter().enumerate() {
                                    let weight = if e.open && gap {
                                        0.
                                    } else {
                                        0.35 * self.surround
                                    };
                                    connect(
                                        net,
                                        outer + peer,
                                        side + 2 * n * dir + j,
                                        weight,
                                        40,
                                        false,
                                    )?;
                                }
                            } else {
                                connect(
                                    net,
                                    outer + peer,
                                    pool + j,
                                    self.surround * 0.1,
                                    20,
                                    false,
                                )?;
                            }
                        } else if d == 1 {
                            // Strong neighbors excite and inhibit, net +0.1.
                            // Faint neighbors only contribute the inhibition.
                            connect(net, first + peer, pool + j, 0.1 + weak, 20, false)?;
                            if self.edges.is_some() {
                                connect(net, outer + peer, pool + j, weak, 20, false)?;
                                connect(net, first + peer, solid + j, 0.1, 20, false)?;
                            }
                            connect(net, source + peer, gates + j, 0.08, delay, false)?;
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
    /// Two signed receptor pairs precede the pools, common inhibitory cell
    /// and final pair of support layers.
    pub(super) fn stimulate(
        self,
        sim: &mut Brain,
        n: usize,
        local: usize,
        t: u64,
        value: f32,
    ) -> Result<()> {
        let first = sim.network().neuron_count() - 2 * (self.layers() + 2) * n - 1;
        for offset in [first, first + 2 * n] {
            sim.schedule_external_input(SimTime(t + 1), NeuronId((offset + local) as u64), value)?;
        }
        Ok(())
    }
}
