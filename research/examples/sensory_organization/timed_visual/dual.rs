//! A second field sees the same sequence through another measurement. It
//! inherits both neural timing gates. The 4,096 motor inputs are divided
//! between the two fields without increasing the number of plastic contacts.

use super::{CODE, EYE, POOL, RELAY, Result, clock, onset, regulator};
use crate::layout::Draw;
use nerva::core::{Network, Neuron, NeuronId, SimTime};
use serde::{Deserialize, Serialize};

pub(super) const EXTRA: usize = 4 * EYE;
const BUFFER: usize = 2 * EYE;

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum Routing {
    /// Each motor cell receives all its inputs from one field.
    Segregated,
    /// Two adjacent halves in address order.
    Blocks,
    /// Alternate fields on consecutive electrodes.
    Interleaved,
    /// Shuffle the equal split independently for each neighboring pair.
    Mixed,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Settings {
    routing: Routing,
    reverse: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub(super) questions: Option<Questions>,
}

/// Divide the existing visual contacts to the selection and prediction
/// cells between both fields, optionally crossing just the latter.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Questions {
    routing: Routing,
    reverse: bool,
    opposite: bool,
}

/// Fixed ranges are also used to recognize the physical input addresses in
/// diagnostic forks, which do not carry the settings of the enclosing study.
pub(super) fn base(size: usize) -> usize {
    for n in [
        regulator::SIZE,
        clock::SIZE,
        clock::COPY_SIZE,
        onset::SIZE,
        onset::RELAY_SIZE,
    ] {
        if size == n + cells(n) {
            return n;
        }
    }
    size
}

pub(super) const fn cells(first: usize) -> usize {
    EXTRA + if first == regulator::SIZE { 0 } else { BUFFER }
}

pub(super) const fn contacts(first: usize) -> usize {
    // Each electrode travels to two gated relays (17 inputs each).
    // Both reach one code cell. A clock adds two serial and six pulse contacts.
    EYE * (36 + if first == regulator::SIZE { 0 } else { 8 })
}

pub(super) fn append(net: &mut Network) -> Result<()> {
    let n = net.neuron_count();
    // Corresponding cells share geometry, delay and intrinsic parameters.
    // They never share membrane state or learned contacts.
    for source in (0..EYE)
        .chain(RELAY..CODE + EYE)
        .chain(clock::RAW..clock::RAW + cells(n) - EXTRA)
    {
        let reference = net
            .neuron(NeuronId(source as u64))
            .ok_or("missing visual template")?;
        let cell = Neuron::new(
            NeuronId(net.neuron_count() as u64),
            reference.position(),
            reference.polarity(),
            None,
            *reference.params(),
            SimTime::ZERO,
        )?;
        net.add_neuron(cell)?;
    }
    if net.neuron_count() != n + cells(n) || base(net.neuron_count()) != n {
        return Err("unrecognized two-field layout".into());
    }
    Ok(())
}

pub(super) type Sources = [[usize; EYE]; POOL];

impl Settings {
    pub(super) fn sources(self, seed: u64, first: usize) -> Sources {
        self.routing
            .sources(seed ^ 0x5d84_fcea, self.reverse, CODE, first + 3 * EYE)
    }

    pub(super) fn inputs(self, seed: u64, first: usize, prediction: bool) -> Option<Sources> {
        self.questions.map(|q| {
            q.routing.sources(
                seed ^ 0xd843_4a61,
                q.reverse ^ (prediction && q.opposite),
                0,
                first,
            )
        })
    }
}

impl Routing {
    fn sources(self, seed: u64, reverse: bool, primary: usize, secondary: usize) -> Sources {
        let mut rng = Draw(seed);
        let mut inputs = [[0; EYE]; POOL];
        for pair in inputs.as_chunks_mut::<2>().0 {
            let mut ids: Vec<_> = (0..EYE).collect();
            if matches!(self, Routing::Mixed) {
                rng.shuffle(&mut ids);
            }
            for (j, &i) in ids.iter().enumerate() {
                let other = match self {
                    Routing::Segregated => false,
                    Routing::Blocks | Routing::Mixed => j >= EYE / 2,
                    Routing::Interleaved => j % 2 == 1,
                };
                for (offset, slot) in pair.iter_mut().enumerate() {
                    let start = if other ^ reverse ^ (offset == 1) {
                        secondary
                    } else {
                        primary
                    };
                    slot[i] = start + i;
                }
            }
        }
        inputs
    }
}
