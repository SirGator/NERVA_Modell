//! A task-specific control. The same position comparator sees successive
//! cursors during exploration and the two visible marks during a probe.
use super::{WINDOW_US, fail};
use crate::{
    Result, error,
    scenarios::motor_binding::{MOTOR_DELAY, bind_motor, cell, link},
};
use nerva::{
    core::{Network, NeuronId, NeuronRole, SimTime},
    learning::PairStdp,
    runtime::{ObservationEvent, Simulation},
};
use nerva_qemu::{capture::Frame, keyboard::Key, test_world::POSITIONS};

const COLUMNS: u64 = POSITIONS as u64;
const FLOW: u64 = 2 * COLUMNS;
const COPY: u64 = FLOW + 2;
const MOTOR: u64 = COPY + 2;
const KEYS: [Key; 2] = [Key::A, Key::D];
const GATE_DELAY: u64 = 20;
const FLOW_DELAY: u64 = 30;
const COPY_AT: u64 = 10_000;
// Arrival 440 µs after the displacement signal from the following image.
const COPY_DELAY: u64 = WINDOW_US - COPY_AT + GATE_DELAY + FLOW_DELAY + MOTOR_DELAY + 440;
type Row = [bool; POSITIONS as usize];

pub struct Effect {
    pub(super) sim: Simulation<PairStdp>,
    at: u64,
    previous: Option<Row>,
}

/// MiniWorld has a hollow outline (top edge) and a solid cursor (middle).
/// Read their visible scanlines, including when both occupy the same cell.
fn row(frame: &Frame, y: usize) -> Result<Row> {
    if (frame.width(), frame.height()) != (64, 64) {
        return Err(error("expected a 64x64 MiniWorld frame"));
    }
    let scan: Row = std::array::from_fn(|i| frame.rgb()[3 * (y * 64 + 8 + i * 8)] > 128);
    if scan.iter().filter(|&&lit| lit).count() != 1 {
        return Err(error("expected one visible marker per scanline"));
    }
    Ok(scan)
}

impl Effect {
    pub fn new(frozen: bool) -> Result<Self> {
        let mut network = Network::new();
        for id in 0..FLOW {
            cell(&mut network, id, NeuronRole::Sensory, 1.0, 1000)?;
        }
        let mut anchors = Vec::new();
        for i in 0..2 {
            cell(&mut network, FLOW + i, NeuronRole::Processing, 1.0, 1000)?;
            cell(&mut network, COPY + i, NeuronRole::Processing, 1.0, 1000)?;
            cell(&mut network, MOTOR + i, NeuronRole::Motor, 1.0, 1000)?;
            anchors.push(link(&mut network, COPY + i, MOTOR + i, 0.1, COPY_DELAY)?);
        }
        // Two coincident inputs activate one displacement cell. There are
        // initially no synapses between the two directions and either key.
        let mut gate = MOTOR + 2;
        for from in 0..COLUMNS {
            for to in 0..COLUMNS {
                if from == to {
                    continue;
                }
                cell(&mut network, gate, NeuronRole::Processing, 1.8, 1000)?;
                link(&mut network, from, gate, 1.1, GATE_DELAY)?;
                link(&mut network, COLUMNS + to, gate, 1.1, GATE_DELAY)?;
                link(
                    &mut network,
                    gate,
                    FLOW + u64::from(to > from),
                    1.2,
                    FLOW_DELAY,
                )?;
                gate += 1;
            }
        }
        Ok(Self {
            sim: bind_motor(network, FLOW, COPY, anchors, 800, frozen)?,
            at: 1,
            previous: None,
        })
    }

    pub fn frozen_fork(&self) -> Result<Self> {
        let mut sim = self.sim.diagnostic_fork().map_err(fail)?;
        sim.freeze_learning();
        Ok(Self {
            sim,
            at: self.at,
            previous: None,
        })
    }

    fn compare(&mut self, from: Row, to: Row) -> Result<()> {
        for (id, lit) in from.into_iter().chain(to).enumerate() {
            if lit {
                self.sim
                    .schedule_external_input(SimTime(self.at), NeuronId(id as u64), 1.2)
                    .map_err(fail)?;
            }
        }
        Ok(())
    }

    pub fn explore(&mut self, frame: &Frame, executed: Option<Key>) -> Result<usize> {
        let cursor = row(frame, 28)?;
        if let Some(previous) = self.previous.take() {
            self.compare(previous, cursor)?;
        }
        if let Some(key) = executed {
            let port = KEYS
                .iter()
                .position(|&k| k == key)
                .ok_or_else(|| error("expected A/D"))?;
            self.sim
                .schedule_external_input(
                    SimTime(self.at + COPY_AT),
                    NeuronId(COPY + port as u64),
                    1.2,
                )
                .map_err(fail)?;
            self.previous = Some(cursor);
        }
        Ok(self.advance()?.1)
    }

    pub fn probe(&mut self, frame: &Frame) -> Result<Option<Key>> {
        self.compare(row(frame, 28)?, row(frame, 22)?)?;
        let (key, changes) = self.advance()?;
        if changes != 0 {
            return Err(error("weight update during frozen probe"));
        }
        Ok(key)
    }

    fn advance(&mut self) -> Result<(Option<Key>, usize)> {
        self.at += WINDOW_US;
        self.sim.run_until(SimTime(self.at - 1)).map_err(fail)?;
        let mut fired = [false; 2];
        let mut updates = 0;
        for event in self.sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(spike)
                    if (MOTOR..MOTOR + 2).contains(&spike.neuron_id.0) =>
                {
                    fired[(spike.neuron_id.0 - MOTOR) as usize] = true
                }
                ObservationEvent::WeightChanged { .. } => updates += 1,
                _ => {}
            }
        }
        let action = match fired {
            [true, false] => Some(Key::A),
            [false, true] => Some(Key::D),
            _ => None,
        };
        Ok((action, updates))
    }
}
