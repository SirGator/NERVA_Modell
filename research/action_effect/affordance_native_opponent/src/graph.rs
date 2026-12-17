use crate::{Pulse, Result, outcome, recency};
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PlasticityRule,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};

pub const ADDRESSES: usize = 384;
pub const FRAME_US: u64 = 64_000;
pub const READ_US: u64 = 43_000;
pub const COPY_US: u64 = 46_000;
pub const FEEDBACK_US: u64 = 49_000;
const BASE: f32 = 0.125;
const STEP: f32 = 0.015625;
pub type Tissue = Simulation<PairEffect>;

#[derive(Clone, Copy)]
pub struct Layout {
    pub ports: usize,
    pub trace_copy: usize,
    pub prep: usize,
    pub copy: usize,
    pub tonic: usize,
    pub effect: usize,
    pub trace: usize,
    pub trace_flag: usize,
    trace_negative: usize,
    gate: usize,
    mirror: usize,
    predict: usize,
    pub forecast: usize,
    pub forecast_negative: usize,
    pub match_sign: usize,
    pub opponent: usize,
    pub vote: usize,
    pub ready: usize,
    pub(crate) early: usize,
    pub end: usize,
}

impl Layout {
    pub fn new(ports: usize) -> Self {
        let trace_copy = 1;
        let prep = trace_copy + ports;
        let copy = prep + ports;
        let tonic = copy + ports;
        let effect = tonic + ADDRESSES;
        let trace = effect + ADDRESSES;
        let trace_flag = trace + ADDRESSES;
        let trace_negative = trace_flag + ADDRESSES;
        let gate = trace_negative + ADDRESSES;
        let size = ports * ADDRESSES;
        let mirror = gate + size;
        let predict = mirror + size;
        let forecast = predict + size;
        let forecast_negative = forecast + size;
        let match_sign = forecast_negative + size;
        let opponent = match_sign + size;
        let vote = opponent + ports;
        let ready = vote + ports;
        let early = ready + ports;
        Self {
            ports,
            trace_copy,
            prep,
            copy,
            tonic,
            effect,
            trace,
            trace_flag,
            trace_negative,
            gate,
            mirror,
            predict,
            forecast,
            forecast_negative,
            match_sign,
            opponent,
            vote,
            ready,
            early,
            end: early + ports,
        }
    }

    fn target(self, id: NeuronId) -> Option<usize> {
        let id = id.0 as usize;
        (self.predict..self.forecast)
            .contains(&id)
            .then(|| id - self.predict)
    }
}

#[derive(Clone, Copy, Default)]
struct Inputs {
    opened: Option<SimTime>,
    observed: bool,
    closes: Option<SimTime>,
}

#[derive(Clone)]
pub struct PairEffect {
    layout: Layout,
    inputs: Vec<Inputs>,
    outcome: Option<outcome::Rule>,
    recency: Option<recency::Rule>,
}

impl PlasticityRule for PairEffect {
    fn accepts(&self, edge: &Synapse, polarity: Polarity) -> bool {
        edge.is_enabled()
            && ((polarity == Polarity::Excitatory
                && (self.layout.target(edge.post()).is_some()
                    || self.outcome.as_ref().is_some_and(|rule| {
                        rule.path
                            .memory_port(edge.post().0 as usize, self.layout)
                            .is_some()
                    })))
                || self
                    .recency
                    .as_ref()
                    .is_some_and(|rule| rule.accepts(edge, self.layout, polarity)))
    }

    fn on_pre_arrival(&mut self, edge: &mut Synapse, _: &Neuron, time: SimTime) {
        let Some(index) = self.layout.target(edge.post()) else {
            if let Some(rule) = self.outcome.as_mut()
                && let Some(port) = rule.path.memory_port(edge.post().0 as usize, self.layout)
            {
                rule.arrive(port, edge, self.layout, time);
            }
            if let Some(rule) = self.recency.as_mut()
                && let Some(port) = rule.path.site_port(self.layout, edge.post().0 as usize)
            {
                rule.arrive(port, edge, time);
            }
            return;
        };
        let channel = index % ADDRESSES;
        let port = index / ADDRESSES;
        let source = edge.pre().0 as usize;
        let local = &mut self.inputs[index];
        if edge.is_plastic() {
            edge.record_pre_arrival(time, 48_000.)
                .expect("monotone native arrival");
        } else if source == self.layout.effect + channel {
            if local
                .opened
                .and_then(|opened| time.duration_since(opened))
                .is_some_and(|age| (2_500..=6_300).contains(&age))
            {
                local.observed = true;
            }
        } else if source == self.layout.copy + port {
            match local.opened.and_then(|opened| time.duration_since(opened)) {
                Some(9_990) => local.closes = Some(time),
                _ => {
                    *local = Inputs {
                        opened: Some(time),
                        ..Default::default()
                    }
                }
            }
        }
    }

    fn on_post_spike(&mut self, cell: &Neuron, incoming: &mut [Synapse], time: SimTime) {
        let Some(index) = self.layout.target(cell.id()) else {
            if let Some(rule) = self.outcome.as_mut()
                && let Some(port) = rule.path.memory_port(cell.id().0 as usize, self.layout)
            {
                rule.spike(port, incoming, time);
            }
            if let Some(rule) = self.recency.as_mut()
                && let Some(port) = rule.path.site_port(self.layout, cell.id().0 as usize)
            {
                rule.spike(port, incoming, time);
            }
            return;
        };
        let local = &mut self.inputs[index];
        if local.closes != Some(time) {
            return;
        }
        let opened = local.opened.expect("the close follows its local copy");
        let adjustment = if local.observed { STEP } else { -STEP };
        *local = Inputs::default();
        for edge in incoming.iter_mut().filter(|edge| edge.is_plastic()) {
            let eligible = edge
                .pre_trace_updated_at()
                .and_then(|arrival| opened.duration_since(arrival))
                .is_some_and(|age| (30_250..=30_600).contains(&age));
            if eligible {
                let updated = (edge.weight().get() + adjustment).clamp(0., 2. * BASE);
                edge.set_weight(Weight::new(updated).expect("bounded weight"))
                    .expect("bounded local contact");
            }
        }
    }

    fn on_learning_disabled(&mut self) {
        self.inputs.fill(Inputs::default());
        if let Some(rule) = &mut self.outcome {
            rule.clear();
        }
        if let Some(rule) = &mut self.recency {
            rule.clear();
        }
    }
}

pub(crate) fn draw(seed: &mut u64) -> u64 {
    *seed = seed.wrapping_add(0x9e3779b97f4a7c15);
    let z = (*seed ^ (*seed >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    let z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}

fn position(seed: &mut u64) -> Position3D {
    let mut coordinate = || ((draw(seed) >> 40) as f32) * (0.02 / 16_777_216.);
    Position3D::new(coordinate(), coordinate(), coordinate())
}

pub struct Native {
    pub tissue: Tissue,
    pub layout: Layout,
    pub prep_delays: Vec<u64>,
    brake_edges: Vec<SynapseId>,
    pub outcome: Option<outcome::Pathway>,
    pub recency: Option<recency::Pathway>,
}

impl Native {
    pub fn build(
        mut seed: u64,
        layout: Layout,
        learning: bool,
        relay: bool,
        early_vote_requires_forecast: bool,
        outcome_mode: Option<outcome::Mode>,
        recency_mode: Option<recency::Mode>,
        recency_release: bool,
        recency_credit: recency::Credit,
    ) -> Result<Self> {
        let mut prep_delays: Vec<_> = (0..layout.ports).map(|p| 15_000 + 80 * p as u64).collect();
        for index in (1..layout.ports).rev() {
            prep_delays.swap(index, draw(&mut seed) as usize % (index + 1));
        }
        let mut net = Network::new();
        let slot_count = layout.ports * ADDRESSES;
        for cell in 0..layout.end {
            let place = if (layout.mirror..layout.predict).contains(&cell) {
                net.neuron(NeuronId((cell - slot_count) as u64))
                    .expect("paired gate exists")
                    .position()
            } else {
                position(&mut seed)
            };
            let inhibitory = (layout.mirror..layout.predict).contains(&cell)
                || (layout.trace_negative..layout.gate).contains(&cell)
                || (layout.forecast_negative..layout.match_sign).contains(&cell)
                || (layout.opponent..layout.vote).contains(&cell);
            let polarity = if inhibitory {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            };
            let (tau, refractory) = if (layout.tonic..layout.trace_flag).contains(&cell) {
                (500., 3_300)
            } else if (layout.trace_flag..layout.gate).contains(&cell) {
                (8_000., 4_000)
            } else if (layout.gate..layout.predict).contains(&cell) {
                (5_000., 4_000)
            } else if (layout.predict..layout.forecast).contains(&cell) {
                (250., 200)
            } else if (layout.match_sign..layout.opponent).contains(&cell) {
                (6_000., 4_000)
            } else if (layout.opponent..layout.vote).contains(&cell) {
                (8_000., 4_000)
            } else if (layout.vote..layout.ready).contains(&cell) {
                (8_000., 20_000)
            } else if (layout.ready..layout.early).contains(&cell) {
                (500., 4_000)
            } else {
                (500., 200)
            };
            net.add_neuron(Neuron::new(
                NeuronId(cell as u64),
                place,
                polarity,
                None,
                NeuronConfig {
                    threshold: 1.,
                    resting_potential: 0.,
                    reset_potential: 0.,
                    membrane_tau_us: tau,
                    refractory_period_us: refractory,
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)?;
        }
        let mut outcome = outcome_mode
            .map(|_| outcome::Pathway::append(&mut net, layout))
            .transpose()?;
        let mut recency = recency_mode
            .map(|_| recency::Pathway::append(&mut net, layout, recency_release))
            .transpose()?;
        let mut next = 0;
        let mut add = |from: usize, to: usize, weight, delay, plastic| -> Result<SynapseId> {
            let id = SynapseId(next);
            net.add_synapse(Synapse::new(
                id,
                NeuronId(from as u64),
                NeuronId(to as u64),
                Weight::new(weight)?,
                delay,
                plastic,
            )?)?;
            next += 1;
            Ok(id)
        };
        let mut brake_edges = Vec::new();
        let mut inactive_early_edges = Vec::new();
        for (port, &delay) in prep_delays.iter().enumerate() {
            let prepared = layout.prep + port;
            let vote = layout.vote + port;
            let opponent = layout.opponent + port;
            add(0, prepared, 1.2, delay, false)?;
            let ready = layout.ready + port;
            let early = layout.early + port;
            let direct = add(prepared, vote, 1.15, 4_000, false)?;
            let gated = add(early, vote, 1.15, 3_000, false)?;
            if recency_release {
                inactive_early_edges.extend([direct, gated]);
            } else {
                inactive_early_edges.push(if early_vote_requires_forecast {
                    direct
                } else {
                    gated
                });
            }
            add(prepared, early, 0.68, 1_000, false)?;
            add(ready, early, 0.68, 330, false)?;
            add(prepared, vote, 1.15, 20_000, false)?;
            brake_edges.push(add(opponent, vote, 1.25, 200, false)?);
            for address in 0..ADDRESSES {
                let index = port * ADDRESSES + address;
                let gate = layout.gate + index;
                let mirror = layout.mirror + index;
                let predictor = layout.predict + index;
                let forecast = layout.forecast + index;
                let negative = layout.forecast_negative + index;
                let matched = layout.match_sign + index;
                for latch in [layout.trace_flag + address, layout.trace_negative + address] {
                    add(layout.trace_copy + port, latch, 0.74, 3_499, false)?;
                }
                for cell in [gate, mirror] {
                    add(layout.tonic + address, cell, 0.74, 12_000, false)?;
                    add(prepared, cell, 0.73, 200, false)?;
                }
                let targets =
                    layout.predict + port * ADDRESSES..layout.predict + (port + 1) * ADDRESSES;
                for target in targets {
                    add(gate, target, BASE, 250, true)?;
                    add(mirror, target, BASE, 250, false)?;
                }
                add(layout.effect + address, predictor, 0.001, 200, false)?;
                add(layout.copy + port, predictor, 0.001, 10, false)?;
                add(layout.copy + port, predictor, 1.25, 10_000, false)?;
                add(predictor, forecast, 0.68, 120, false)?;
                add(prepared, forecast, 0.68, 570, false)?;
                add(forecast, ready, 1.15, 100, false)?;
                add(forecast, negative, 1.15, 100, false)?;
                add(negative, opponent, 0.064, 450, false)?;
                add(forecast, matched, 0.68, 200, false)?;
                add(
                    layout.trace_flag + (address ^ 1),
                    matched,
                    0.75,
                    11_900,
                    false,
                )?;
                add(
                    layout.trace_negative + address,
                    opponent,
                    0.064,
                    12_500,
                    false,
                )?;
                add(matched, opponent, 0.16, 500, false)?;
            }
        }
        for address in 0..ADDRESSES {
            for latch in [layout.trace_flag + address, layout.trace_negative + address] {
                add(layout.trace + address, latch, 0.72, 100, false)?;
            }
        }
        let mut disabled = Vec::new();
        if let Some(path) = &mut outcome {
            path.connect(layout, &mut add)?;
            let muted = match outcome_mode {
                Some(outcome::Mode::Cut) => &path.outputs[..],
                Some(outcome::Mode::Blind) => &path.observations[..],
                _ => &[],
            };
            disabled.extend_from_slice(muted);
        }
        if let (Some(path), Some(mode)) = (&mut recency, recency_mode) {
            disabled.extend(path.connect(layout, mode, &mut add)?);
        }
        for id in inactive_early_edges.into_iter().chain(disabled) {
            net.synapse_mut(id)
                .expect("defined early route")
                .set_enabled(false);
        }
        let mut tissue = GraphBuilder::new(
            net,
            PairEffect {
                layout,
                inputs: vec![Inputs::default(); slot_count],
                outcome: outcome
                    .clone()
                    .map(|path| outcome::Rule::new(path, layout.ports)),
                recency: recency
                    .clone()
                    .map(|path| recency::Rule::new(path, layout.ports, recency_credit)),
            },
            RuntimeConfig::default(),
            5.,
        )
        .build()?;
        tissue.set_learning_enabled(learning);
        let mut native = Self {
            tissue,
            layout,
            prep_delays,
            brake_edges,
            outcome,
            recency,
        };
        if !relay {
            native.set_relay(false)?;
        }
        Ok(native)
    }

    pub fn fork(&self) -> Result<Self> {
        let mut tissue = self.tissue.diagnostic_fork()?;
        tissue.freeze_learning();
        Ok(Self {
            tissue,
            layout: self.layout,
            prep_delays: self.prep_delays.clone(),
            brake_edges: self.brake_edges.clone(),
            outcome: self.outcome.clone(),
            recency: self.recency.clone(),
        })
    }

    pub fn set_relay(&mut self, enabled: bool) -> Result<()> {
        if enabled {
            for &id in &self.brake_edges {
                self.tissue.update_synapse(id, |edge| {
                    edge.set_enabled(true);
                    Ok(())
                })?;
            }
        } else {
            self.tissue
                .disable_synapses_and_cancel_arrivals(&self.brake_edges)?;
        }
        Ok(())
    }

    pub fn cut_outcome_relay(&mut self) -> Result<()> {
        let path = self
            .outcome
            .as_ref()
            .ok_or("motor outcome pathway is unavailable")?;
        self.tissue
            .disable_synapses_and_cancel_arrivals(&path.outputs)?;
        Ok(())
    }

    pub fn cut_recency(&mut self) -> Result<()> {
        let path = self
            .recency
            .as_ref()
            .ok_or("recency contacts are unavailable")?;
        self.tissue
            .disable_synapses_and_cancel_arrivals(path.output_edges())?;
        Ok(())
    }

    pub fn inject(&mut self, time: u64, cell: usize) -> Result<()> {
        self.tissue
            .schedule_external_input(SimTime(time), NeuronId(cell as u64), 1.2)?;
        Ok(())
    }

    pub fn pulses(&mut self, time: u64, offset: usize, pulses: &[Pulse]) -> Result<()> {
        for &(relative, address) in pulses {
            self.inject(time + relative, offset + address)?;
        }
        Ok(())
    }
}
