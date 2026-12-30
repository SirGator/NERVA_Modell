//! A parallel test of the nine relative translations within a one-pixel radius.
//! No offset, mismatch count or choice is supplied by the experimenter.
use super::{Field, RESIDUAL, Result, connect, graph::cell};
use nerva::core::Network;
use serde::{Deserialize, Serialize};

const DIRECTIONS: usize = 9;
const CENTER: usize = 4;
const COPIES: usize = 3;

/// Disinhibition by the aligned prediction. The shams keep the same
/// number of cells, locations and contacts as the two signed variants.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Focus {
    Disconnected,
    Global,
    Same,
    Opposite,
}

impl Focus {
    pub(super) fn wire(
        self,
        net: &mut Network,
        field: &Field,
        guards: usize,
        last: usize,
    ) -> Result<()> {
        let n = field.pixels.len();
        let relay = relays(field).start;
        let blocks = relay + DIRECTIONS + 1;
        if guards != blocks + n * DIRECTIONS * 2 * COPIES {
            return Err("focus requires the aligned prediction field".into());
        }
        let pulse = if matches!(self, Self::Disconnected) {
            0.
        } else {
            1.3
        };
        let local = if matches!(self, Self::Same | Self::Opposite) {
            1.3
        } else {
            0.
        };
        for i in 0..n {
            for sign in 0..2 {
                let j = 2 * i + sign;
                let channel = sign ^ usize::from(matches!(self, Self::Opposite));
                for k in 0..DIRECTIONS {
                    // The common pulse (261 us) and local inhibitory copy
                    // (281 us) meet at 301. A later prediction cannot open
                    // the path retrospectively. No accepted shift leaves
                    // the original two layers working on their own.
                    let copy = blocks + (2 * (i * DIRECTIONS + k) + channel) * COPIES + 2;
                    connect(net, relay + k, guards + j, pulse, 40, false)?;
                    connect(net, copy, guards + j, local, 20, false)?;
                }
                connect(net, guards + j, last + j, 1.2, 40, false)?;
            }
        }
        Ok(())
    }
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Settings {
    /// Each observed sign that lacks a matching prediction inhibits that path.
    pub(super) veto: f32,
    /// Disconnect the eight lateral onset projections, keeping all contacts.
    center_only: bool,
    /// Cross only the final projection to the opposite displacement.
    reverse: bool,
}

pub(super) fn sensor(field: &Field, i: usize, sign: usize) -> usize {
    field.signed_inputs() + 2 + field.regions.as_ref().map_or(0, |r| r.cells()) + 2 * i + sign
}

pub(super) fn relays(field: &Field) -> std::ops::Range<usize> {
    let start = sensor(field, field.pixels.len(), 0) + DIRECTIONS;
    start..start + DIRECTIONS
}

fn shifted(field: &Field, p: usize, k: usize) -> Option<usize> {
    let x = (p % field.width).checked_add_signed((k % 3) as isize - 1)?;
    let y = (p / field.width).checked_add_signed((k / 3) as isize - 1)?;
    if x >= field.width || y >= field.height {
        return None;
    }
    field.offsets.get(&(y * field.width + x)).copied()
}

pub(super) fn wire(
    net: &mut Network,
    field: &Field,
    params: &Settings,
    feedback: f32,
    reverse_sign: usize,
) -> Result<()> {
    for &p in &field.pixels {
        for _ in 0..2 {
            cell(net, field, p, 1., false)?;
        }
    }
    let choice = net.neuron_count();
    let relay = choice + DIRECTIONS;
    let conflict = relay + DIRECTIONS;
    for _ in choice..conflict {
        cell(net, field, 0, 1., false)?;
    }
    cell(net, field, 0, 1.5, true)?;
    for k in 0..DIRECTIONS {
        // At 241 us, at most one unrejected projection can pass. On a
        // tie, the common inhibitory cell at 251 suppresses all relays.
        let pulse = if params.center_only && k != CENTER {
            0.
        } else {
            1.25
        };
        connect(net, 0, choice + k, pulse, 220, false)?;
        connect(net, choice + k, conflict, 1., 10, false)?;
        connect(net, choice + k, relay + k, 1.25, 20, false)?;
        connect(net, conflict, relay + k, 1., 10, false)?;
    }
    for (i, (&p, &dst)) in field.offsets.iter().enumerate() {
        for k in 0..DIRECTIONS {
            let from = shifted(field, p, k);
            let route = if params.reverse {
                DIRECTIONS - 1 - k
            } else {
                k
            };
            for sign in 0..2 {
                let v = net.neuron_count();
                // One inhibitory mismatch cell and two output polarities.
                for j in 0..COPIES {
                    cell(net, field, p, 1., j != 1)?;
                }
                // Compare the actual sign (1 us) with the inhibitory
                // prediction (201 us) at a single arrival time of 221 us.
                connect(net, sensor(field, i, sign), v, 1.3, 220, false)?;
                connect(net, v, choice + k, params.veto, 20, false)?;
                if let Some(base) = from {
                    let predicted = base + 2 + sign * 2;
                    connect(net, predicted + 1, v, 1.3, 20, false)?;
                    for z in [v + 1, v + 2] {
                        connect(net, predicted, z, 0.65, 80, false)?;
                    }
                }
                for z in [v + 1, v + 2] {
                    connect(net, relay + route, z, 0.65, 20, false)?;
                }
                let own = sign ^ reverse_sign;
                connect(net, v + 1, dst + RESIDUAL + 1 - own, feedback, 20, false)?;
                connect(net, v + 2, dst + RESIDUAL + own, feedback, 20, false)?;
            }
        }
    }
    Ok(())
}
