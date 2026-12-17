use std::collections::{BTreeMap, BTreeSet};

use crate::evidence;
use crate::feature_graph::{AFTER_LATCH, CHANNELS, Feature, Native, WIDTH};
use crate::graph::{Tissue, address, blind_episode, neuron, wire};
use crate::pools::{self, DIRECTIONS, Regional};
use crate::prospective_motor;
use crate::{Cut, Field, Pathway, Result, Trace, Triple};
use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, SimTime, SynapseId},
    framework::GraphBuilder,
    learning::{ArrivalConfirmationConfig, ArrivalConfirmationSite, PairStdp, PlasticityRule},
    math::Position3D,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};

#[path = "banked_fields.rs"]
pub(crate) mod banked_fields;

pub const PORTS: usize = 4;
const OFFSETS: [i32; 4] = [-1, 1, -2, 2];
const CLASSES: usize = OFFSETS.len();
const RECEIPT_CLOCK_US: u64 = 36_700;

#[derive(Clone, Copy, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum MagnitudeRelay {
    Carry,
    Sham,
    Dual,
    DualSham,
}

fn class(dx: i32) -> usize {
    (dx.unsigned_abs() as usize - 1) * DIRECTIONS + usize::from(dx > 0)
}

fn site(x: usize, y: usize) -> Position3D {
    Position3D::new(0.01 * x as f32, 0.01 * y as f32, 0.16)
}

fn phase(midpoint: i32, tile: (usize, usize), y: usize, channel: usize) -> Option<u64> {
    let delta = midpoint - 2 * tile.0 as i32;
    if delta.abs() > 4 || tile.1.abs_diff(y) > 2 {
        return None;
    }
    let row = y + 2 - tile.1;
    let column = ((delta + 4) / 2) as usize;
    Some(600 + 40 * ((row * 5 + column) * CHANNELS + channel) as u64)
}

#[derive(Debug, Default, Eq, PartialEq, Serialize)]
pub(crate) struct Audit {
    anchored_features: usize,
    active_routes: usize,
    active_teacher_fields: usize,
    pub(super) routed_events: usize,
    pub(super) distinct_field_phases: usize,
    active_carriers: usize,
    pub(super) multi_route_carriers: usize,
    #[serde(skip_serializing_if = "Option::is_none")]
    competitor_receipts: Option<usize>,
}

struct Cuts {
    prior: Vec<SynapseId>,
    anchor: Vec<SynapseId>,
    copy: Vec<SynapseId>,
}

struct Carrier {
    tile: usize,
    prior: usize,
    output: Feature,
    phase: u64,
}

struct Parallel {
    fast: usize,
    slow: usize,
    carrier: usize,
    original_carriers: Vec<usize>,
}

#[derive(Debug, Default, Eq, PartialEq, Serialize)]
pub(crate) struct ParallelTrace {
    pub(crate) forecast: Vec<crate::Motion>,
    pub(crate) early: crate::Fields,
    pub(crate) routed_events: usize,
}

fn copy_cell(net: &mut Network, source: usize) -> Result<()> {
    let original = net
        .neuron(NeuronId(source as u64))
        .ok_or("missing parallel cell template")?;
    let neuron = Neuron::new(
        NeuronId(net.neuron_count() as u64),
        original.position(),
        original.polarity(),
        original.role(),
        *original.params(),
        SimTime::ZERO,
    )?;
    net.add_neuron(neuron)?;
    Ok(())
}

struct Layout {
    copy: usize,
    clock: usize,
    anchor: usize,
    group: usize,
    action: usize,
    route: usize,
    sign: usize,
    size: usize,
    teacher: usize,
    carrier: usize,
    banks: usize,
}

impl Layout {
    fn new(copy: usize, features: usize, tiles: usize, prospective: bool) -> Self {
        let banks = if prospective { PORTS } else { 1 };
        let clock = copy + PORTS;
        let anchor = clock + 1;
        let group = anchor + features;
        let action = group + tiles * CLASSES;
        let route = action + tiles * CLASSES * PORTS;
        let sign = route + tiles * CLASSES * CLASSES * banks;
        let size = sign + tiles * DIRECTIONS;
        let teacher = size + tiles * CLASSES;
        let carrier = teacher + tiles * CLASSES;
        Self {
            copy,
            clock,
            anchor,
            group,
            action,
            route,
            sign,
            size,
            teacher,
            carrier,
            banks,
        }
    }

    fn route(&self, tile: usize, prior_class: usize, bank: usize, next_class: usize) -> usize {
        self.route + ((tile * CLASSES + prior_class) * self.banks + bank) * CLASSES + next_class
    }
}

pub(crate) struct Graph {
    layout: Layout,
    features: Vec<Feature>,
    carriers: Vec<Carrier>,
    centres: Vec<(usize, usize)>,
    evidence: usize,
    fast: usize,
    slow: usize,
    field_end: usize,
    cuts: Cuts,
    competing_teachers: bool,
    parallel: Option<Parallel>,
    pub(crate) motor: Option<prospective_motor::Bridge>,
    pub(crate) banked: Option<banked_fields::Fields>,
}

impl Graph {
    pub(crate) fn build(permuted: bool) -> Result<(Self, Tissue)> {
        let (graph, net, sites) = Self::parts(permuted, false)?;
        let rule = PairStdp::new(&LearningConfig::default()).with_arrival_confirmation(
            ArrivalConfirmationConfig {
                window_us: 20_000,
                potentiation: 0.030,
                depression: 0.022,
                sites,
            },
        )?;
        Ok((
            graph,
            GraphBuilder::new(net, rule, RuntimeConfig::default(), 5.).build()?,
        ))
    }

    pub(crate) fn build_evidence(
        permuted: bool,
        policy: evidence::Policy,
        magnitude_relay: Option<MagnitudeRelay>,
    ) -> Result<(Self, Simulation<evidence::Rule>)> {
        Self::build_evidence_mode(permuted, policy, None, magnitude_relay)
    }

    pub(crate) fn build_prospective(
        readout: prospective_motor::Readout,
        fields: Option<([usize; 2], banked_fields::Mode)>,
    ) -> Result<(Self, Simulation<evidence::Rule>)> {
        Self::build_evidence_mode(
            false,
            evidence::Policy::ThreeState,
            Some((readout, fields)),
            None,
        )
    }

    fn build_evidence_mode(
        permuted: bool,
        policy: evidence::Policy,
        readout: Option<(
            prospective_motor::Readout,
            Option<([usize; 2], banked_fields::Mode)>,
        )>,
        magnitude_relay: Option<MagnitudeRelay>,
    ) -> Result<(Self, Simulation<evidence::Rule>)> {
        let (mut graph, mut net, sites) = Self::parts(permuted, readout.is_some())?;
        graph.competing_teachers = true;
        let mut observed_sites = Vec::with_capacity(sites.len());
        for site in sites {
            let matching = net
                .synapse(site.observation)
                .ok_or("missing matching teacher contact")?
                .pre()
                .0 as usize;
            let local = matching - graph.layout.teacher;
            let tile = local / CLASSES;
            let next_class = local % CLASSES;
            let mut teachers = [site.observation; CLASSES];
            for (offset, id) in teachers.iter_mut().enumerate().skip(1) {
                let source =
                    graph.layout.teacher + tile * CLASSES + (next_class + offset) % CLASSES;
                *id = wire(&mut net, source, site.target.0 as usize, 0., 100, false)?;
            }
            observed_sites.push(evidence::Site {
                target: site.target,
                teachers,
                candidates: site.candidates,
            });
        }
        if let Some((readout, fields)) = readout {
            graph.motor = Some(prospective_motor::Bridge::append(
                &mut net,
                graph.layout.copy,
                graph.layout.route..graph.layout.sign,
                CLASSES,
                readout,
            )?);
            if let Some((ports, mode)) = fields {
                graph.banked = Some(banked_fields::Fields::append(
                    &graph, &mut net, ports, mode,
                )?);
            }
        }
        if let Some(relay) = magnitude_relay {
            graph.add_magnitude_relay(&mut net, relay)?;
        }
        let rule = evidence::Rule::new(policy, observed_sites)?;
        Ok((
            graph,
            GraphBuilder::new(net, rule, RuntimeConfig::default(), 5.).build()?,
        ))
    }

    fn parts(
        permuted: bool,
        prospective: bool,
    ) -> Result<(Self, Network, Vec<ArrivalConfirmationSite>)> {
        let Regional {
            motion:
                Native {
                    features,
                    evidence,
                    tissue,
                    ..
                },
            centres,
            fast,
            slow,
            fast_flag,
            ..
        } = Regional::build(pools::Mode::Intact, pools::Relay::Serial)?;
        let mut net = tissue.into_parts().0;
        let layout = Layout::new(
            net.neuron_count(),
            features.len(),
            centres.len(),
            prospective,
        );
        let mut graph = Self {
            layout,
            features,
            carriers: Vec::new(),
            centres,
            evidence,
            fast,
            slow,
            field_end: fast_flag,
            competing_teachers: false,
            parallel: None,
            motor: None,
            banked: None,
            cuts: Cuts {
                prior: Vec::new(),
                anchor: Vec::new(),
                copy: Vec::new(),
            },
        };
        graph.add_base_cells(&mut net)?;
        graph.add_carriers(&mut net)?;
        let sites = graph.wire_local_routes(&mut net, permuted)?;
        Ok((graph, net, sites))
    }

    fn add_base_cells(&self, net: &mut Network) -> Result<()> {
        let l = &self.layout;
        for _ in l.copy..l.anchor {
            neuron(net, site(WIDTH / 2, 10), 1.)?;
        }
        for feature in &self.features {
            neuron(
                net,
                site((feature.x as i32 + feature.dx) as usize, feature.y),
                1.,
            )?;
        }
        for (cells_per_tile, threshold) in [
            (CLASSES, 1.),
            (CLASSES * PORTS, 1.),
            (CLASSES * CLASSES * l.banks, 0.05),
            (DIRECTIONS, 0.18),
            (CLASSES, 0.18),
            (CLASSES, 1.),
        ] {
            for &(x, y) in &self.centres {
                for _ in 0..cells_per_tile {
                    neuron(net, site(x, y), threshold)?;
                }
            }
        }
        if net.neuron_count() != l.carrier {
            return Err("cohort layout differs from its cell inventory".into());
        }
        Ok(())
    }

    fn add_carriers(&mut self, net: &mut Network) -> Result<()> {
        let l = &self.layout;
        for (prior, &f) in self.features.iter().enumerate() {
            let x = (f.x as i32 + f.dx) as usize;
            let local = address(x, f.y, f.channel);
            let observed = self.evidence + prior;
            let mirror = self.evidence + self.features.len() + prior;
            self.cuts
                .prior
                .push(wire(net, observed, l.anchor + prior, 0.62, 5_500, false)?);
            self.cuts.anchor.push(wire(
                net,
                AFTER_LATCH + local,
                l.anchor + prior,
                0.62,
                6_500,
                false,
            )?);
            for (tile, &center) in self.centres.iter().enumerate() {
                if phase(2 * f.x as i32 + f.dx, center, f.y, f.channel).is_some() {
                    let bin = class(f.dx);
                    for (positive, negative) in [
                        (
                            l.sign + tile * DIRECTIONS + bin % DIRECTIONS,
                            l.sign + tile * DIRECTIONS + (bin % DIRECTIONS ^ 1),
                        ),
                        (
                            l.size + tile * CLASSES + bin,
                            l.size + tile * CLASSES + (bin ^ 2),
                        ),
                    ] {
                        wire(net, observed, positive, 0.125, 200, false)?;
                        wire(net, mirror, negative, 0.125, 100, false)?;
                    }
                }

                let before = self.carriers.len();
                for next in OFFSETS {
                    if !(0..WIDTH as i32).contains(&(x as i32 + next)) {
                        continue;
                    }
                    let Some(delay) = phase(2 * x as i32 + next, center, f.y, f.channel) else {
                        continue;
                    };
                    let bin = class(next);
                    let carrier = l.carrier + self.carriers.len();
                    let field = if next.unsigned_abs() == 1 {
                        self.slow
                    } else {
                        self.fast
                    };
                    neuron(net, site(x, f.y), 1.)?;
                    wire(net, l.anchor + prior, carrier, 0.62, 2_300, false)?;
                    for bank in 0..l.banks {
                        wire(
                            net,
                            l.route(tile, class(f.dx), bank, bin),
                            carrier,
                            0.62,
                            100,
                            false,
                        )?;
                    }
                    wire(
                        net,
                        carrier,
                        field + tile * DIRECTIONS + bin % DIRECTIONS,
                        1.25,
                        delay,
                        false,
                    )?;
                    self.carriers.push(Carrier {
                        tile,
                        prior,
                        phase: delay,
                        output: Feature { x, dx: next, ..f },
                    });
                }
                if self.carriers.len() != before {
                    wire(
                        net,
                        l.anchor + prior,
                        l.group + tile * CLASSES + class(f.dx),
                        1.25,
                        100,
                        false,
                    )?;
                }
            }
        }
        Ok(())
    }

    fn add_magnitude_relay(&mut self, net: &mut Network, mode: MagnitudeRelay) -> Result<()> {
        let layout = &self.layout;
        let first = net.neuron_count();
        let carry = mode == MagnitudeRelay::Carry;
        let relay = |tile, prior, sign| first + (tile * CLASSES + prior) * DIRECTIONS + sign;
        for (tile, &(x, y)) in self.centres.iter().enumerate() {
            for prior in 0..CLASSES {
                for sign in 0..DIRECTIONS {
                    let output = relay(tile, prior, sign);
                    neuron(net, site(x, y), 1.)?;
                    // Sum the two learned next offsets of this sign before the carrier's
                    // B-anchor coincidence. One relay spike suffices in either case.
                    for next in [sign, sign + DIRECTIONS] {
                        wire(
                            net,
                            layout.route(tile, prior, 0, next),
                            output,
                            1.25,
                            50,
                            false,
                        )?;
                    }
                }
            }
        }
        if matches!(mode, MagnitudeRelay::Dual | MagnitudeRelay::DualSham) {
            let fast = net.neuron_count();
            for id in self.fast..self.field_end {
                copy_cell(net, id)?;
            }
            let mut parallel = Parallel {
                fast,
                slow: fast + self.slow - self.fast,
                carrier: net.neuron_count(),
                original_carriers: Vec::new(),
            };
            for (index, carrier) in self.carriers.iter().enumerate() {
                let prior = self.features[carrier.prior].dx;
                let next = carrier.output.dx;
                if prior.abs() != next.abs() {
                    continue;
                }
                let target = net.neuron_count();
                copy_cell(net, layout.carrier + index)?;
                parallel.original_carriers.push(index);
                let sign = class(next) % DIRECTIONS;
                let field = if next.abs() == 1 {
                    parallel.slow
                } else {
                    parallel.fast
                };
                wire(
                    net,
                    layout.anchor + carrier.prior,
                    target,
                    0.62,
                    2_300,
                    false,
                )?;
                let input = wire(
                    net,
                    relay(carrier.tile, class(prior), sign),
                    target,
                    0.62,
                    50,
                    false,
                )?;
                if mode == MagnitudeRelay::DualSham {
                    net.synapse_mut(input)
                        .ok_or("missing parallel carrier contact")?
                        .set_enabled(false);
                }
                wire(
                    net,
                    target,
                    field + carrier.tile * DIRECTIONS + sign,
                    1.25,
                    carrier.phase,
                    false,
                )?;
            }
            self.parallel = Some(parallel);
            return Ok(());
        }
        let mut masked_routes = Vec::new();
        for (index, carrier) in self.carriers.iter().enumerate() {
            let target = layout.carrier + index;
            if carry {
                masked_routes.extend(
                    net.incoming_synapse_ids(NeuronId(target as u64))
                        .iter()
                        .copied()
                        .filter(|&id| {
                            net.synapse(id).is_some_and(|edge| {
                                (layout.route..layout.sign).contains(&(edge.pre().0 as usize))
                            })
                        }),
                );
            }
            let prior = self.features[carrier.prior].dx;
            if prior.abs() == carrier.output.dx.abs() {
                let source = relay(
                    carrier.tile,
                    class(prior),
                    class(carrier.output.dx) % DIRECTIONS,
                );
                let edge = wire(net, source, target, 0.62, 50, false)?;
                if !carry {
                    masked_routes.push(edge);
                }
            }
        }
        for edge in masked_routes {
            net.synapse_mut(edge)
                .ok_or("missing carry-control contact")?
                .set_enabled(false);
        }
        Ok(())
    }

    fn wire_local_routes(
        &mut self,
        net: &mut Network,
        permuted: bool,
    ) -> Result<Vec<ArrivalConfirmationSite>> {
        let l = &self.layout;
        let mut sites = Vec::new();
        for tile in 0..self.centres.len() {
            for class in 0..CLASSES {
                let teacher = l.teacher + tile * CLASSES + class;
                wire(
                    net,
                    l.sign + tile * DIRECTIONS + class % DIRECTIONS,
                    teacher,
                    0.40,
                    100,
                    false,
                )?;
                wire(
                    net,
                    l.size + tile * CLASSES + class,
                    teacher,
                    0.40,
                    100,
                    false,
                )?;
                wire(net, l.clock, teacher, 0.40, 100, false)?;
            }
            let observation_tile = if permuted { tile ^ 1 } else { tile };
            for prior in 0..CLASSES {
                let group = tile * CLASSES + prior;
                for p in 0..PORTS {
                    let action = l.action + group * PORTS + p;
                    wire(net, l.group + group, action, 0.62, 2_000, false)?;
                    self.cuts
                        .copy
                        .push(wire(net, l.copy + p, action, 0.62, 100, false)?);
                }
                for bank in 0..l.banks {
                    let ports = if l.banks == 1 {
                        0..PORTS
                    } else {
                        bank..bank + 1
                    };
                    for next in 0..CLASSES {
                        let target = l.route(tile, prior, bank, next);
                        let observation = wire(
                            net,
                            l.teacher + observation_tile * CLASSES + next,
                            target,
                            0.02,
                            100,
                            false,
                        )?;
                        let candidates = ports
                            .clone()
                            .map(|p| {
                                wire(net, l.action + group * PORTS + p, target, 0.005, 100, true)
                            })
                            .collect::<Result<_>>()?;
                        sites.push(ArrivalConfirmationSite {
                            target: NeuronId(target as u64),
                            observation,
                            candidates,
                        });
                    }
                }
            }
        }
        Ok(sites)
    }

    fn audit<R: PlasticityRule>(
        &self,
        tissue: &mut Simulation<R>,
        base: u64,
        trace: &mut Trace,
    ) -> Result<()> {
        let l = &self.layout;
        let audit = trace.cohort_audit.get_or_insert_with(Audit::default);
        if self.competing_teachers {
            audit.competitor_receipts.get_or_insert(0);
        }
        let mut route_per_carrier = BTreeMap::new();
        let mut destination = BTreeSet::new();
        let mut predictions = BTreeSet::new();
        let mut parallel_predictions = BTreeSet::new();
        let mut parallel_trace = self
            .parallel
            .as_ref()
            .map(|_| trace.parallel.get_or_insert_with(ParallelTrace::default));
        for event in tissue.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(spike) => {
                    let id = spike.neuron_id.0 as usize;
                    let at = spike.time.0 - base;
                    if (l.copy..l.clock).contains(&id) {
                        trace.copies.push((at, id - l.copy));
                    } else if (l.anchor..l.group).contains(&id) && at == 18_000 {
                        audit.anchored_features += 1;
                    } else if (l.action..l.route).contains(&id) {
                        if at != 20_100 {
                            return Err("action gate outside the early interval".into());
                        }
                        trace.gate_count += 1;
                    } else if (l.route..l.sign).contains(&id) {
                        if at != 20_200 {
                            return Err("route gain outside the early interval".into());
                        }
                        audit.active_routes += 1;
                    } else if (l.teacher..l.carrier).contains(&id) {
                        if at != RECEIPT_CLOCK_US + 100 {
                            return Err("receipt gate outside the observed interval".into());
                        }
                        audit.active_teacher_fields += 1;
                    } else if (l.carrier..l.carrier + self.carriers.len()).contains(&id) {
                        if at != 20_300 {
                            return Err("carrier spike after the early prediction interval".into());
                        }
                        let Carrier {
                            tile,
                            prior,
                            output,
                            phase,
                        } = self.carriers[id - l.carrier];
                        *route_per_carrier.entry((tile, prior)).or_insert(0_u32) += 1;
                        destination.insert((tile, class(output.dx), phase));
                        predictions.insert((at, output.x, output.y, output.channel, output.dx));
                        audit.routed_events += 1;
                    } else if (self.evidence..self.evidence + self.features.len()).contains(&id) {
                        let observed = (at, self.features[id - self.evidence]).into();
                        if at < 20_000 {
                            trace.prefix.push(observed);
                        } else {
                            trace.outcome.push(observed);
                        }
                    } else if (self.fast..self.field_end).contains(&id) {
                        let fields = if (20_000..28_000).contains(&at) {
                            &mut trace.early
                        } else if at > 32_000 {
                            &mut trace.late
                        } else {
                            &mut trace.prefix_fields
                        };
                        let (output, index) = if id < self.slow {
                            (&mut fields.fast, id - self.fast)
                        } else {
                            (&mut fields.slow, id - self.slow)
                        };
                        let (x, y) = self.centres[index / DIRECTIONS];
                        output.push(Field {
                            time_us: at,
                            x,
                            y,
                            direction: 2 * (index % DIRECTIONS) as i32 - 1,
                        });
                    } else if let Some((parallel, output)) =
                        self.parallel.as_ref().zip(parallel_trace.as_deref_mut())
                    {
                        if let Some(&original) = id
                            .checked_sub(parallel.carrier)
                            .and_then(|index| parallel.original_carriers.get(index))
                        {
                            if at != 20_300 {
                                return Err("parallel carrier escaped the early forecast".into());
                            }
                            let feature = &self.carriers[original].output;
                            parallel_predictions.insert((
                                at,
                                feature.x,
                                feature.y,
                                feature.channel,
                                feature.dx,
                            ));
                            output.routed_events += 1;
                        } else if (parallel.fast..parallel.carrier).contains(&id) {
                            if !(20_000..28_000).contains(&at) {
                                return Err("parallel field escaped the early forecast".into());
                            }
                            let (field, index) = if id < parallel.slow {
                                (&mut output.early.fast, id - parallel.fast)
                            } else {
                                (&mut output.early.slow, id - parallel.slow)
                            };
                            let (x, y) = self.centres[index / DIRECTIONS];
                            field.push(Field {
                                time_us: at,
                                x,
                                y,
                                direction: 2 * (index % DIRECTIONS) as i32 - 1,
                            });
                        }
                    }
                }
                ObservationEvent::SynapticArrival {
                    time,
                    source,
                    target,
                    ..
                } if (l.teacher..l.carrier).contains(&(source.0 as usize)) => {
                    if time.0 - base != RECEIPT_CLOCK_US + 200
                        || !(l.route..l.sign).contains(&(target.0 as usize))
                    {
                        return Err("mistimed or nonlocal receipt contact".into());
                    }
                    let source_class = (source.0 as usize - l.teacher) % CLASSES;
                    let target_class = (target.0 as usize - l.route) % CLASSES;
                    if source_class == target_class {
                        trace.receipt_count += 1;
                    } else if let Some(count) = &mut audit.competitor_receipts {
                        *count += 1;
                    } else {
                        return Err(
                            "historical graph received unexpected competing evidence".into()
                        );
                    }
                }
                ObservationEvent::WeightChanged { time, .. } => {
                    if time.0 - base != 20_200 {
                        return Err("weight update outside the next candidate arrival".into());
                    }
                    trace.weight_changes += 1;
                }
                _ => {}
            }
        }
        audit.distinct_field_phases += destination.len();
        audit.active_carriers += route_per_carrier.len();
        audit.multi_route_carriers += route_per_carrier
            .values()
            .filter(|&&count| count > 1)
            .count();
        trace.forecast.extend(
            predictions
                .into_iter()
                .map(|(at, x, y, channel, dx)| (at, Feature { x, y, channel, dx }).into()),
        );
        if let Some(out) = parallel_trace {
            out.forecast.extend(
                parallel_predictions
                    .into_iter()
                    .map(|(at, x, y, channel, dx)| (at, Feature { x, y, channel, dx }).into()),
            );
        }
        Ok(())
    }
    pub(crate) fn field_count(&self) -> usize {
        self.centres.len()
    }

    pub(crate) fn episode_with<R: PlasticityRule>(
        &self,
        tissue: &mut Simulation<R>,
        base: u64,
        triple: &Triple,
        receipts: bool,
    ) -> Result<Trace> {
        let trace = blind_episode(
            tissue,
            base,
            triple,
            self.layout.copy,
            receipts.then_some((self.layout.clock, RECEIPT_CLOCK_US)),
            |tissue, trace| self.audit(tissue, base, trace),
        )?;
        let Some(audit) = &trace.cohort_audit else {
            return Err("missing cohort audit".into());
        };
        let receipts = audit.active_teacher_fields * CLASSES * self.layout.banks;
        if trace.receipt_count != receipts
            || audit
                .competitor_receipts
                .is_some_and(|count| count != receipts * (CLASSES - 1))
            || trace.early.fast.len() + trace.early.slow.len() != audit.distinct_field_phases
        {
            return Err("inconsistent native receipt or field phases".into());
        }
        Ok(trace)
    }

    pub(crate) fn probe_with<R: PlasticityRule + Clone>(
        &self,
        tissue: &Simulation<R>,
        base: u64,
        triple: &Triple,
    ) -> Result<Trace> {
        let mut fork = tissue.diagnostic_fork()?;
        let cut = match triple.cut {
            Cut::None => &[][..],
            Cut::Prior => &self.cuts.prior,
            Cut::Anchor => &self.cuts.anchor,
            Cut::Copy => &self.cuts.copy,
        };
        if !cut.is_empty() {
            fork.disable_synapses_and_cancel_arrivals(cut)?;
        }
        self.episode_with(&mut fork, base, triple, true)
    }
}

impl Pathway for Graph {
    fn regions(&self) -> usize {
        self.field_count()
    }

    fn episode(
        &self,
        tissue: &mut Tissue,
        base: u64,
        triple: &Triple,
        receipts: bool,
    ) -> Result<Trace> {
        self.episode_with(tissue, base, triple, receipts)
    }

    fn probe(&self, tissue: &Tissue, base: u64, triple: &Triple) -> Result<Trace> {
        self.probe_with(tissue, base, triple)
    }
}
