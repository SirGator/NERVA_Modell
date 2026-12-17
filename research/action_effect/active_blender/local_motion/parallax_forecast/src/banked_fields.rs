use super::{
    CLASSES, DIRECTIONS, Graph, Parallel, ParallelTrace, class, copy_cell, neuron, site, wire,
};
use crate::{Field, Result};
use nerva::core::Network;
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Mode {
    Isolated,
    Pooled,
}

pub(crate) struct Fields {
    banks: [(usize, Parallel, Parallel); 2],
}

#[derive(Debug, Eq, PartialEq, Serialize)]
pub(crate) struct BankTrace {
    pub(crate) port: usize,
    pub(crate) amount: ParallelTrace,
    pub(crate) carry: ParallelTrace,
}

impl Fields {
    pub(crate) fn append(
        graph: &Graph,
        net: &mut Network,
        ports: [usize; 2],
        mode: Mode,
    ) -> Result<Self> {
        let [a, b] = ports;
        Ok(Self {
            banks: [
                (
                    a,
                    append_path(graph, net, ports, a, false, mode)?,
                    append_path(graph, net, ports, a, true, mode)?,
                ),
                (
                    b,
                    append_path(graph, net, ports, b, false, mode)?,
                    append_path(graph, net, ports, b, true, mode)?,
                ),
            ],
        })
    }

    pub(crate) fn trace(&self) -> [BankTrace; 2] {
        self.banks.each_ref().map(|(port, _, _)| BankTrace {
            port: *port,
            amount: ParallelTrace::default(),
            carry: ParallelTrace::default(),
        })
    }

    pub(crate) fn observe(
        &self,
        graph: &Graph,
        trial: &mut [BankTrace; 2],
        id: usize,
        at: u64,
    ) -> Result<()> {
        for ((_, amount, carry), out) in self.banks.iter().zip(trial) {
            amount.observe(graph, &mut out.amount, id, at)?;
            carry.observe(graph, &mut out.carry, id, at)?;
        }
        Ok(())
    }

    pub(crate) fn finish(trial: &mut [BankTrace; 2]) {
        for trace in trial {
            for path in [&mut trace.amount, &mut trace.carry] {
                path.forecast
                    .sort_unstable_by_key(|f| (f.time_us, f.x, f.y, f.channel, f.dx));
                path.forecast.dedup();
            }
        }
    }
}

fn append_path(
    graph: &Graph,
    net: &mut Network,
    ports: [usize; 2],
    port: usize,
    carry: bool,
    mode: Mode,
) -> Result<Parallel> {
    let l = &graph.layout;
    let open = |other| mode == Mode::Pooled || other == port;
    let first_direction = net.neuron_count();
    let direction =
        |tile, prior, sign| first_direction + (tile * CLASSES + prior) * DIRECTIONS + sign;
    if carry {
        for (tile, &(x, y)) in graph.centres.iter().enumerate() {
            for prior in 0..CLASSES {
                for sign in 0..DIRECTIONS {
                    let target = direction(tile, prior, sign);
                    neuron(net, site(x, y), 1.)?;
                    for other in ports {
                        for next in [sign, sign + DIRECTIONS] {
                            let edge = wire(
                                net,
                                l.route(tile, prior, other, next),
                                target,
                                1.25,
                                50,
                                false,
                            )?;
                            if !open(other) {
                                net.synapse_mut(edge)
                                    .ok_or("missing banked sign contact")?
                                    .set_enabled(false);
                            }
                        }
                    }
                }
            }
        }
    }

    let fast = net.neuron_count();
    for cell in graph.fast..graph.field_end {
        copy_cell(net, cell)?;
    }
    let mut path = Parallel {
        fast,
        slow: fast + graph.slow - graph.fast,
        carrier: net.neuron_count(),
        original_carriers: Vec::new(),
    };
    for (index, carrier) in graph.carriers.iter().enumerate() {
        let prior = graph.features[carrier.prior].dx;
        let next = carrier.output.dx;
        if carry && prior.abs() != next.abs() {
            continue;
        }
        let target = net.neuron_count();
        copy_cell(net, l.carrier + index)?;
        path.original_carriers.push(index);
        wire(net, l.anchor + carrier.prior, target, 0.62, 2_300, false)?;
        let sign = class(next) % DIRECTIONS;
        if carry {
            wire(
                net,
                direction(carrier.tile, class(prior), sign),
                target,
                0.62,
                50,
                false,
            )?;
        } else {
            for other in ports {
                let edge = wire(
                    net,
                    l.route(carrier.tile, class(prior), other, class(next)),
                    target,
                    0.62,
                    100,
                    false,
                )?;
                if !open(other) {
                    net.synapse_mut(edge)
                        .ok_or("missing banked amount contact")?
                        .set_enabled(false);
                }
            }
        }
        let field = if next.abs() == 1 {
            path.slow
        } else {
            path.fast
        };
        wire(
            net,
            target,
            field + carrier.tile * DIRECTIONS + sign,
            1.25,
            carrier.phase,
            false,
        )?;
    }
    Ok(path)
}

impl Parallel {
    fn observe(&self, graph: &Graph, out: &mut ParallelTrace, id: usize, at: u64) -> Result<()> {
        if let Some(&original) = id
            .checked_sub(self.carrier)
            .and_then(|index| self.original_carriers.get(index))
        {
            if at != 20_300 {
                return Err("banked carrier escaped the early forecast".into());
            }
            out.forecast
                .push((at, graph.carriers[original].output).into());
            out.routed_events += 1;
        } else if (self.fast..self.carrier).contains(&id) {
            if !(20_000..28_000).contains(&at) {
                return Err("banked field escaped the early forecast".into());
            }
            let (field, index) = if id < self.slow {
                (&mut out.early.fast, id - self.fast)
            } else {
                (&mut out.early.slow, id - self.slow)
            };
            let (x, y) = graph.centres[index / DIRECTIONS];
            field.push(Field {
                time_us: at,
                x,
                y,
                direction: 2 * (index % DIRECTIONS) as i32 - 1,
            });
        }
        Ok(())
    }
}
