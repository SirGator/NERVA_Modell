use nerva::{
    core::{Network, Polarity},
    math::Position3D,
};
use serde::{Deserialize, Serialize};

use crate::{
    Result,
    graph::{neuron, neuron_with_polarity, wire},
};

pub(crate) const STATES: usize = 2;
const COMPARE_US: u64 = 18_200;

#[derive(Clone, Copy, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Mode {
    Local,
    Collapsed,
    Permuted,
}

pub(crate) struct Layout {
    mirror: usize,
    compare: usize,
    pub end: usize,
    mode: Mode,
}

impl Layout {
    pub(crate) fn new(start: usize, anchors: usize, tiles: usize, mode: Mode) -> Self {
        let compare = start + anchors;
        Self {
            mirror: start,
            compare,
            end: compare + STATES * tiles,
            mode,
        }
    }

    pub(crate) fn add_cells(
        &self,
        network: &mut Network,
        anchors: impl IntoIterator<Item = Position3D>,
        tiles: impl IntoIterator<Item = Position3D>,
    ) -> Result<()> {
        for position in anchors {
            neuron_with_polarity(network, position, 1., Polarity::Inhibitory)?;
        }
        for position in tiles {
            for _ in 0..STATES {
                neuron(network, position, 0.18)?;
            }
        }
        Ok(())
    }

    pub(crate) fn wire_anchor(
        &self,
        network: &mut Network,
        source: usize,
        prior: usize,
    ) -> Result<()> {
        wire(network, source, self.mirror + prior, 1.25, 100, false)?;
        Ok(())
    }

    pub(crate) fn wire_comparator(
        &self,
        network: &mut Network,
        source: usize,
        prior: usize,
        tile: usize,
        fast: bool,
    ) -> Result<()> {
        let state = usize::from(fast);
        let detector = self.compare + tile * STATES;
        wire(network, source, detector + state, 0.125, 200, false)?;
        wire(
            network,
            self.mirror + prior,
            detector + (state ^ 1),
            0.125,
            100,
            false,
        )?;
        Ok(())
    }

    pub(crate) fn wire_action(
        &self,
        network: &mut Network,
        tile: usize,
        slow_action: usize,
        fast_action: usize,
    ) -> Result<()> {
        let input_tile = if self.mode == Mode::Permuted {
            tile ^ 1
        } else {
            tile
        };
        let fast_output = if self.mode == Mode::Collapsed {
            slow_action
        } else {
            fast_action
        };
        for (state, target) in [slow_action, fast_output].into_iter().enumerate() {
            wire(
                network,
                self.compare + STATES * input_tile + state,
                target,
                0.40,
                1_900,
                false,
            )?;
        }
        Ok(())
    }

    fn cell_at(&self, cell: usize, at: u64) -> Option<(usize, usize)> {
        if at != COMPARE_US || !(self.compare..self.end).contains(&cell) {
            return None;
        }
        let index = cell - self.compare;
        Some((index / STATES, index % STATES))
    }

    pub(crate) fn audit_input(&self, audit: &mut [Field], cell: usize, at: u64, amplitude: f32) {
        if amplitude > 0.
            && let Some((tile, state)) = self.cell_at(cell, at)
        {
            audit[tile].received[state] += 1;
        }
    }

    pub(crate) fn audit_spike(&self, audit: &mut [Field], cell: usize, at: u64) -> Result<()> {
        if let Some((tile, state)) = self.cell_at(cell, at) {
            if audit[tile]
                .decision
                .replace(Decision::for_state(state))
                .is_some()
            {
                return Err("both prior motion comparators emitted in one field".into());
            }
        }
        Ok(())
    }
}

#[derive(Debug, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Decision {
    Slow,
    Fast,
}

impl Decision {
    fn for_state(state: usize) -> Self {
        if state == 0 { Self::Slow } else { Self::Fast }
    }
}

#[derive(Debug, Eq, PartialEq, Serialize)]
pub(crate) struct Field {
    pub x: usize,
    pub y: usize,
    /// Ordered slow, fast; counted only from actual positive comparator arrivals.
    pub received: [usize; STATES],
    pub decision: Option<Decision>,
}

impl Field {
    pub(crate) fn at((x, y): (usize, usize)) -> Self {
        Self {
            x,
            y,
            received: [0; STATES],
            decision: None,
        }
    }
}
