use std::collections::{BTreeMap, BTreeSet};

use crate::evidence;
use crate::feature_graph::{AFTER_LATCH, CHANNELS, Feature, Native, WIDTH};
use crate::graph::{Tissue, address, blind_episode, neuron, wire};
use crate::motion_context;
use crate::pools::{self, DIRECTIONS, Regional};
use crate::{Cut, Field, Pathway, Result, Trace, Triple};
use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, SynapseId},
    framework::GraphBuilder,
    learning::{ArrivalConfirmationConfig, ArrivalConfirmationSite, PairStdp, PlasticityRule},
    math::Position3D,
    runtime::{ObservationEvent, Simulation},
};
use serde::Serialize;

pub const PORTS: usize = 4;
const OFFSETS: [i32; 4] = [-1, 1, -2, 2];
const CLASSES: usize = OFFSETS.len();
const RECEIPT_CLOCK_US: u64 = 36_700;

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
    teacher_end: usize,
    carrier: usize,
    banks: usize,
    context: Option<motion_context::Layout>,
}

impl Layout {
    fn new(copy: usize, features: usize, tiles: usize, mode: Option<motion_context::Mode>) -> Self {
        let banks = if mode.is_some() {
            motion_context::STATES
        } else {
            1
        };
        let clock = copy + PORTS;
        let anchor = clock + 1;
        let group = anchor + features;
        let action = group + tiles * CLASSES;
        let route = action + tiles * CLASSES * PORTS * banks;
        let sign = route + tiles * CLASSES * CLASSES * banks;
        let size = sign + tiles * DIRECTIONS;
        let teacher = size + tiles * CLASSES;
        let teacher_end = teacher + tiles * CLASSES;
        let context =
            mode.map(|mode| motion_context::Layout::new(teacher_end, features, tiles, mode));
        let carrier = context.as_ref().map_or(teacher_end, |context| context.end);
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
            teacher_end,
            carrier,
            banks,
            context,
        }
    }

    fn route(&self, group: usize, bank: usize, next: usize) -> usize {
        self.route + (group * self.banks + bank) * CLASSES + next
    }

    fn action(&self, group: usize, bank: usize, port: usize) -> usize {
        self.action + (group * self.banks + bank) * PORTS + port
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
}

impl Graph {
    pub(crate) fn build(permuted: bool) -> Result<(Self, Tissue)> {
        let (graph, net, sites) = Self::parts(permuted, None)?;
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
        context: Option<motion_context::Mode>,
    ) -> Result<(Self, Simulation<evidence::Rule>)> {
        let (mut graph, mut net, sites) = Self::parts(permuted, context)?;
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
        let rule = evidence::Rule::new(policy, observed_sites)?;
        Ok((
            graph,
            GraphBuilder::new(net, rule, RuntimeConfig::default(), 5.).build()?,
        ))
    }

    fn parts(
        permuted: bool,
        context: Option<motion_context::Mode>,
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
        let layout = Layout::new(net.neuron_count(), features.len(), centres.len(), context);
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
            (CLASSES * PORTS * l.banks, 1.),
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
        if let Some(context) = &l.context {
            let anchors = self
                .features
                .iter()
                .map(|f| site((f.x as i32 + f.dx) as usize, f.y));
            let fields = self.centres.iter().map(|&(x, y)| site(x, y));
            context.add_cells(net, anchors, fields)?;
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
            if let Some(context) = &l.context {
                context.wire_anchor(net, l.anchor + prior, prior)?;
            }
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
                            l.route(tile * CLASSES + class(f.dx), bank, bin),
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
                    if let Some(context) = &l.context {
                        context.wire_comparator(
                            net,
                            l.anchor + prior,
                            prior,
                            tile,
                            f.dx.unsigned_abs() == 2,
                        )?;
                    }
                }
            }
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
                let drive = if l.context.is_some() { 0.40 } else { 0.62 };
                for bank in 0..l.banks {
                    for p in 0..PORTS {
                        let action = l.action(group, bank, p);
                        wire(net, l.group + group, action, drive, 2_000, false)?;
                        self.cuts
                            .copy
                            .push(wire(net, l.copy + p, action, drive, 100, false)?);
                    }
                    for next in 0..CLASSES {
                        let target = l.route(group, bank, next);
                        let observation = wire(
                            net,
                            l.teacher + observation_tile * CLASSES + next,
                            target,
                            0.02,
                            100,
                            false,
                        )?;
                        let candidates = (0..PORTS)
                            .map(|p| wire(net, l.action(group, bank, p), target, 0.005, 100, true))
                            .collect::<Result<_>>()?;
                        sites.push(ArrivalConfirmationSite {
                            target: NeuronId(target as u64),
                            observation,
                            candidates,
                        });
                    }
                }
                if let Some(context) = &l.context {
                    for p in 0..PORTS {
                        context.wire_action(
                            net,
                            tile,
                            l.action(group, 0, p),
                            l.action(group, 1, p),
                        )?;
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
        let mut context_fields =
            (l.context.is_some() && trace.context_audit.is_none()).then(|| {
                self.centres
                    .iter()
                    .copied()
                    .map(motion_context::Field::at)
                    .collect::<Vec<_>>()
            });
        let mut route_per_carrier = BTreeMap::new();
        let mut destination = BTreeSet::new();
        let mut predictions = BTreeSet::new();
        for event in tissue.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(spike) => {
                    let id = spike.neuron_id.0 as usize;
                    let at = spike.time.0 - base;
                    if let (Some(layout), Some(fields)) = (&l.context, &mut context_fields) {
                        layout.audit_spike(fields, id, at)?;
                    }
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
                    } else if (l.teacher..l.teacher_end).contains(&id) {
                        if at != RECEIPT_CLOCK_US + 100 {
                            return Err("receipt gate outside the observed interval".into());
                        }
                        audit.active_teacher_fields += 1;
                    } else if id >= l.carrier {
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
                    }
                }
                ObservationEvent::SynapticArrival {
                    time,
                    source,
                    target,
                    amplitude,
                    ..
                } => {
                    if let (Some(layout), Some(fields)) = (&l.context, &mut context_fields) {
                        layout.audit_input(fields, target.0 as usize, time.0 - base, amplitude);
                    }
                    if !(l.teacher..l.teacher_end).contains(&(source.0 as usize)) {
                        continue;
                    }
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
        if context_fields.is_some() {
            trace.context_audit = context_fields;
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
