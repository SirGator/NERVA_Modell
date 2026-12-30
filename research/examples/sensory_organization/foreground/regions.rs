//! A retinotopic relay for the common onset. Early sensory spikes recruit
//! nearby groups. Neither the locations nor the number of learned pictures
//! are provided to this circuit.

use super::{Field, Result, alignment, connect, graph::cell};
use nerva::core::Network;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum Mode {
    /// A time-matched copy of the original shared onset.
    Global,
    /// Both a common onset and local activity are required.
    Local,
    /// Disconnect the regional input without strengthening the global one.
    Blocked,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Settings {
    width: usize,
    radius: usize,
    minimum: u16,
    mode: Mode,
}

type Tile = (usize, usize);

impl Settings {
    pub(super) fn valid(self) -> bool {
        (1..=64).contains(&self.width) && self.radius <= 2 && self.minimum > 0
    }

    fn tile(self, p: usize, width: usize) -> Tile {
        (p / width / self.width, p % width / self.width)
    }

    pub(super) fn map(self, pixels: &[usize], width: usize) -> Map {
        let keys: BTreeSet<_> = pixels.iter().map(|&p| self.tile(p, width)).collect();
        let indices = keys.into_iter().enumerate().map(|(i, k)| (k, i)).collect();
        Map {
            settings: self,
            indices,
        }
    }
}

pub(super) struct Map {
    settings: Settings,
    indices: BTreeMap<Tile, usize>,
}

fn first(field: &Field) -> usize {
    field.signed_inputs() + 2
}

impl Map {
    pub(super) fn cells(&self) -> usize {
        self.indices.len() * 2
    }

    pub(super) fn add(&self, net: &mut Network, field: &Field) -> Result<()> {
        if net.neuron_count() != first(field) {
            return Err("regional relay must follow the two onset sensors".into());
        }
        let cfg = self.settings;
        for &(y, x) in self.indices.keys() {
            cell(
                net,
                field,
                (y * field.width + x) * cfg.width,
                f32::from(cfg.minimum) - 0.5,
                false,
            )?;
            // Keep the distance and delay from the start of the plastic
            // projection to every predictor identical to the shared path.
            cell(net, field, 0, 1., false)?;
        }
        Ok(())
    }

    pub(super) fn relay(&self, field: &Field, p: usize) -> usize {
        first(field) + 2 * self.indices[&self.settings.tile(p, field.width)] + 1
    }

    pub(super) fn wire(&self, net: &mut Network, field: &Field) -> Result<()> {
        let start = first(field);
        let cfg = self.settings;
        let (shared, local) = match cfg.mode {
            Mode::Global => (1.3, 0.),
            Mode::Local => (0.65, 0.65),
            Mode::Blocked => (0.65, 0.),
        };
        // At 31 us the two relay inputs arrive together. Plastic arrivals
        // still occur at 101 us, including in the disconnected control.
        for i in 0..self.indices.len() {
            let evidence = start + 2 * i;
            connect(net, 0, evidence + 1, shared, 10, false)?;
            connect(net, evidence, evidence + 1, local, 20, false)?;
        }
        for (i, &p) in field.pixels.iter().enumerate() {
            let (y, x) = cfg.tile(p, field.width);
            for row in y.saturating_sub(cfg.radius)..=y + cfg.radius {
                for col in x.saturating_sub(cfg.radius)..=x + cfg.radius {
                    let Some(&j) = self.indices.get(&(row, col)) else {
                        continue;
                    };
                    for sign in 0..2 {
                        connect(
                            net,
                            alignment::sensor(field, i, sign),
                            start + 2 * j,
                            1.,
                            10,
                            false,
                        )?;
                    }
                }
            }
        }
        Ok(())
    }
}
