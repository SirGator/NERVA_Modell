use crate::feature_graph::{self, AFTER, AFTER_LATCH, BEFORE, CHANNELS, Feature, Native, WIDTH};
use crate::pools::{self, DIRECTIONS, Regional};
use crate::{Cut, Result, Trace, Triple};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::{ArrivalConfirmationConfig, ArrivalConfirmationSite, PairStdp, PlasticityRule},
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};

pub const WINDOW_US: u64 = 64_000;
const SECOND_PAIR_US: u64 = 24_000;
const COPY_US: u64 = 20_000;
const CLOSE_FORECAST_US: u64 = 28_000;
const C_BOUNDARY_US: u64 = 32_000;
const OUTCOME_US: u64 = 36_500;
const PORTS: usize = 2;

pub type Tissue = Simulation<PairStdp>;

pub struct Graph {
    features: Vec<Feature>,
    evidence: usize,
    copy: usize,
    receipt_clock: usize,
    gate: usize,
    forecast: usize,
    receipt: usize,
    fast: usize,
    slow: usize,
    field_end: usize,
    pub centres: Vec<(usize, usize)>,
    prior_edges: Vec<SynapseId>,
    anchor_edges: Vec<SynapseId>,
    copy_edges: Vec<SynapseId>,
}

pub(crate) fn address(x: usize, y: usize, channel: usize) -> usize {
    CHANNELS * (WIDTH * y + x) + channel
}

pub(crate) fn neuron(net: &mut Network, position: Position3D, threshold: f32) -> Result<()> {
    neuron_with_polarity(net, position, threshold, Polarity::Excitatory)
}

pub(crate) fn neuron_with_polarity(
    net: &mut Network,
    position: Position3D,
    threshold: f32,
    polarity: Polarity,
) -> Result<()> {
    net.add_neuron(Neuron::new(
        NeuronId(net.neuron_count() as u64),
        position,
        polarity,
        None,
        NeuronConfig {
            threshold,
            resting_potential: 0.,
            reset_potential: 0.,
            membrane_tau_us: 200.,
            refractory_period_us: 1_000,
            ..Default::default()
        },
        SimTime::ZERO,
    )?)?;
    Ok(())
}

pub(crate) fn wire(
    net: &mut Network,
    source: usize,
    target: usize,
    weight: f32,
    delay: u64,
    plastic: bool,
) -> Result<SynapseId> {
    let id = SynapseId(net.synapse_count() as u64);
    net.add_synapse(Synapse::new(
        id,
        NeuronId(source as u64),
        NeuronId(target as u64),
        Weight::new(weight)?,
        delay,
        plastic,
    )?)?;
    Ok(id)
}

impl Graph {
    pub fn build() -> Result<(Self, Tissue)> {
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
        let copy = net.neuron_count();
        let receipt_clock = copy + PORTS;
        let gate = receipt_clock + 1;
        let forecast = gate + features.len() * PORTS;
        let receipt = forecast + features.len();
        let positions = features
            .iter()
            .map(|f| Position3D::new(f.x as f32 * 0.01, f.y as f32 * 0.01, 0.14))
            .collect::<Vec<_>>();
        for _ in copy..gate {
            neuron(&mut net, Position3D::new(0.16, 0.10, 0.14), 1.)?;
        }
        for &position in &positions {
            for _ in 0..PORTS {
                neuron(&mut net, position, 1.)?;
            }
        }
        for &position in &positions {
            neuron(&mut net, position, 0.05)?;
        }
        for &position in &positions {
            neuron(&mut net, position, 1.)?;
        }

        let mut graph = Self {
            features,
            evidence,
            copy,
            receipt_clock,
            gate,
            forecast,
            receipt,
            fast,
            slow,
            field_end: fast_flag,
            centres,
            prior_edges: Vec::new(),
            anchor_edges: Vec::new(),
            copy_edges: Vec::new(),
        };
        let mut preceding = vec![Vec::new(); feature_graph::ADDRESSES];
        for (i, &f) in graph.features.iter().enumerate() {
            let endpoint = address((f.x as i32 + f.dx) as usize, f.y, f.channel);
            preceding[endpoint].push(i);
            for p in 0..PORTS {
                let target = gate + PORTS * i + p;
                graph
                    .prior_edges
                    .push(wire(&mut net, evidence + i, target, 0.38, 7_600, false)?);
                graph.anchor_edges.push(wire(
                    &mut net,
                    AFTER_LATCH + endpoint,
                    target,
                    0.38,
                    8_600,
                    false,
                )?);
                graph
                    .copy_edges
                    .push(wire(&mut net, copy + p, target, 0.38, 100, false)?);
            }
        }

        let mut sites = Vec::with_capacity(graph.features.len());
        for (i, &f) in graph.features.iter().enumerate() {
            let observed = evidence + i;
            let predicted = forecast + i;
            let routed = net
                .outgoing_synapse_ids(NeuronId(observed as u64))
                .iter()
                .map(|&id| {
                    let edge = net.synapse(id).expect("motion graph has valid contacts");
                    (edge.post().0 as usize, edge.weight().get(), edge.delay_us())
                })
                .filter(|(target, _, _)| {
                    *target >= evidence + graph.features.len() && *target < fast_flag
                })
                .collect::<Vec<_>>();
            for (target, weight, delay) in routed {
                wire(&mut net, predicted, target, weight, delay, false)?;
            }
            wire(&mut net, observed, receipt + i, 0.62, 100, false)?;
            wire(&mut net, receipt_clock, receipt + i, 0.62, 100, false)?;
            let observation = wire(&mut net, receipt + i, predicted, 0.02, 100, false)?;
            let mut candidates = Vec::new();
            for &prior in &preceding[address(f.x, f.y, f.channel)] {
                for p in 0..PORTS {
                    candidates.push(wire(
                        &mut net,
                        gate + PORTS * prior + p,
                        predicted,
                        0.005,
                        100,
                        true,
                    )?);
                }
            }
            sites.push(ArrivalConfirmationSite {
                target: NeuronId(predicted as u64),
                observation,
                candidates,
            });
        }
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

    pub fn probe(&self, tissue: &Tissue, base: u64, triple: &Triple) -> Result<Trace> {
        let mut fork = tissue.diagnostic_fork()?;
        let cut = match triple.cut {
            Cut::None => &[][..],
            Cut::Prior => &self.prior_edges,
            Cut::Anchor => &self.anchor_edges,
            Cut::Copy => &self.copy_edges,
        };
        if !cut.is_empty() {
            fork.disable_synapses_and_cancel_arrivals(cut)?;
        }
        self.episode(&mut fork, base, triple, true)
    }

    pub fn episode(
        &self,
        tissue: &mut Tissue,
        base: u64,
        triple: &Triple,
        receipts: bool,
    ) -> Result<Trace> {
        let trace = blind_episode(
            tissue,
            base,
            triple,
            self.copy,
            receipts.then_some((self.receipt_clock, OUTCOME_US)),
            |tissue, trace| self.audit(tissue, base, trace),
        )?;
        if trace.receipt_count != if receipts { trace.outcome.len() } else { 0 } {
            return Err("incomplete or unexpected native receipt".into());
        }
        Ok(trace)
    }

    fn audit(&self, tissue: &mut Tissue, base: u64, trace: &mut Trace) -> Result<()> {
        for event in tissue.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(spike) => {
                    let id = spike.neuron_id.0 as usize;
                    let at = spike.time.0 - base;
                    if (self.copy..self.receipt_clock).contains(&id) {
                        trace.copies.push((at, id - self.copy));
                    } else if (self.gate..self.forecast).contains(&id) {
                        if at != COPY_US + 100 {
                            return Err(
                                "three-way gate fired outside an acknowledged movement window"
                                    .into(),
                            );
                        }
                        trace.gate_count += 1;
                    } else if (self.forecast..self.receipt).contains(&id) {
                        if !(COPY_US..CLOSE_FORECAST_US).contains(&at) {
                            return Err("forecast cell spiked beyond the blind interval".into());
                        }
                        trace
                            .forecast
                            .push((at, self.features[id - self.forecast]).into());
                    } else if (self.evidence..self.evidence + self.features.len()).contains(&id) {
                        let response = (at, self.features[id - self.evidence]).into();
                        if at < COPY_US {
                            trace.prefix.push(response);
                        } else {
                            trace.outcome.push(response);
                        }
                    } else if (self.fast..self.field_end).contains(&id) {
                        let fields = if (COPY_US..CLOSE_FORECAST_US).contains(&at) {
                            &mut trace.early
                        } else if at > C_BOUNDARY_US {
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
                        output.push(crate::Field {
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
                    ..
                } if (self.receipt..self.receipt + self.features.len())
                    .contains(&(source.0 as usize)) =>
                {
                    if time.0 - base != OUTCOME_US + 200
                        || source.0 as usize - self.receipt != target.0 as usize - self.forecast
                    {
                        return Err("nonlocal or mistimed observation contact".into());
                    }
                    trace.receipt_count += 1;
                }
                ObservationEvent::WeightChanged { time, .. } => {
                    if time.0 - base != COPY_US + 200 {
                        return Err("plasticity changed outside the next candidate arrival".into());
                    }
                    trace.weight_changes += 1;
                }
                _ => {}
            }
        }
        Ok(())
    }
}

pub(crate) fn blind_episode<R: PlasticityRule>(
    tissue: &mut Simulation<R>,
    base: u64,
    triple: &Triple,
    copy: usize,
    receipt: Option<(usize, u64)>,
    audit: impl Fn(&mut Simulation<R>, &mut Trace) -> Result<()>,
) -> Result<Trace> {
    schedule_prefix(tissue, base, triple, copy, triple.motor.as_slice())?;
    let mut trace = Trace::default();
    tissue.run_until(SimTime(base + C_BOUNDARY_US))?;
    audit(tissue, &mut trace)?;
    if !trace.outcome.is_empty() || trace.receipt_count != 0 {
        return Err("third image reached the observation before cutoff".into());
    }
    if let Some(frame) = &triple.c {
        for &(at, address) in frame {
            tissue.schedule_external_input(
                SimTime(base + C_BOUNDARY_US + at),
                NeuronId((AFTER + address) as u64),
                1.125,
            )?;
        }
    }
    if let Some((cell, at)) = receipt {
        tissue.schedule_external_input(SimTime(base + at), NeuronId(cell as u64), 1.2)?;
    }
    tissue.run_until(SimTime(base + WINDOW_US))?;
    audit(tissue, &mut trace)?;
    if tissue.next_event_time().is_some() {
        return Err("unfinished episode".into());
    }
    Ok(trace)
}

pub(crate) fn schedule_prefix<R: PlasticityRule>(
    tissue: &mut Simulation<R>,
    base: u64,
    triple: &Triple,
    copy: usize,
    ports: &[usize],
) -> Result<()> {
    let input = |tissue: &mut Simulation<R>, at, cell, magnitude| -> Result<()> {
        tissue.schedule_external_input(SimTime(base + at), NeuronId(cell as u64), magnitude)?;
        Ok(())
    };
    for at in [1, SECOND_PAIR_US + 1] {
        input(tissue, at, 0, 1.2)?;
    }
    for (frame, origin, start) in [
        (&triple.a, BEFORE, 0),
        (&triple.b, AFTER, 8_000),
        (&triple.b, BEFORE, SECOND_PAIR_US),
    ] {
        for &(at, address) in frame {
            input(tissue, start + at, origin + address, 1.125)?;
        }
    }
    for &port in ports {
        input(tissue, COPY_US, copy + port, 1.2)?;
    }
    Ok(())
}
