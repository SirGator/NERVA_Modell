//! A single graph and a single event queue for all parts of the circuit.
use crate::{Result, layout::*};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};

pub type Brain = Simulation<PairStdp>;
pub const WINDOW: u64 = 64000;

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields, default)]
pub struct Settings {
    pub eye: f32,
    pub horizontal: f32,
    /// Optional magnitude of bridges leaving parts 0/1 and 2/3 respectively.
    pub outward: Option<f32>,
    pub inward: Option<f32>,
    pub motor: f32,
    pub rate: f32,
    pub depression: f32,
    /// Time constant of the existing pair rule for either sign of the time difference.
    pub pair_tau: f32,
    pub tau: f32,
    pub tau_motor: f32,
    pub interval: u64,
    /// Common pulse to all motor cells this many microseconds before a teaching cue.
    pub prime: u64,
    /// Only sensory neurons may be driven twice by two full visual frames.
    pub eye_refractory: u64,
    pub motor_refractory: u64,
    pub eye_plastic: bool,
    pub inner_plastic: bool,
    pub motor_plastic: bool,
}

impl Default for Settings {
    fn default() -> Self {
        Self {
            eye: 0.36,
            horizontal: 0.14,
            outward: None,
            inward: None,
            motor: 0.025,
            rate: 0.006,
            depression: 0.007,
            pair_tau: 3000.,
            tau: 1700.,
            tau_motor: 4000.,
            interval: 2600,
            prime: 0,
            eye_refractory: 32000,
            motor_refractory: 32000,
            eye_plastic: true,
            inner_plastic: true,
            motor_plastic: true,
        }
    }
}

pub(super) fn connect(
    net: &mut Network,
    src: usize,
    dst: usize,
    weight: f32,
    delay: u64,
    plastic: bool,
) -> Result<()> {
    net.add_synapse(Synapse::new(
        SynapseId(net.synapse_count() as u64),
        NeuronId(src as u64),
        NeuronId(dst as u64),
        Weight::new(weight)?,
        delay,
        plastic,
    )?)?;
    Ok(())
}

pub(super) fn network(seed: u64, rows: &[Row], cfg: &Settings, layout: &Layout) -> Result<Network> {
    if rows.len() != INNER
        || ((cfg.outward.is_some() || cfg.inward.is_some())
            && (layout.parts != 4 || layout.bridges == 0))
        || [cfg.outward, cfg.inward]
            .into_iter()
            .flatten()
            .any(|v| !(0.0..=1.0).contains(&v))
        || cfg.interval > 12000
        || cfg.prime > 12000
        || !(100..=32000).contains(&cfg.eye_refractory)
        || !(1000..=32000).contains(&cfg.motor_refractory)
        || (cfg.prime > 0 && cfg.motor_refractory >= cfg.prime + cfg.interval)
        || [cfg.eye, cfg.horizontal, cfg.motor]
            .iter()
            .any(|&v| !(0.0..=1.0).contains(&v))
    {
        return Err("invalid size, timing or weight".into());
    }
    let mut net = Network::new();
    for i in 0..CELLS {
        let polarity = if (EYE..EYE + INNER).contains(&i) && inhibitory(i - EYE) {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        let tau = if i >= EYE + INNER {
            cfg.tau_motor
        } else {
            cfg.tau
        };
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            Position3D::new(
                (i % 10) as f32 * 0.1,
                ((i / 10) % 8) as f32 * 0.1,
                (i / 80) as f32 * 0.1,
            ),
            polarity,
            None,
            NeuronConfig {
                threshold: 1.,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: tau,
                refractory_period_us: if i < EYE {
                    cfg.eye_refractory
                } else if i >= EYE + INNER {
                    cfg.motor_refractory
                } else {
                    32000
                },
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    // Local contact index is always target * K + slot.
    for (t, row) in rows.iter().enumerate() {
        for (j, &s) in row.iter().enumerate() {
            let weight = if j < K - layout.bridges {
                cfg.horizontal
            } else if s < INNER / 2 {
                cfg.outward.unwrap_or(cfg.horizontal)
            } else {
                cfg.inward.unwrap_or(cfg.horizontal)
            };
            connect(
                &mut net,
                EYE + s,
                EYE + t,
                weight,
                layout.delay(t, j),
                cfg.inner_plastic && layout.plastic(s, t),
            )?;
        }
    }
    let visual = eyes(seed, layout.ports);
    let delays = layout.sensory_delays(&visual);
    for (t, row) in visual.iter().enumerate() {
        for (j, &s) in row.iter().enumerate() {
            connect(&mut net, s, EYE + t, cfg.eye, delays[t][j], cfg.eye_plastic)?;
        }
    }
    for (t, row) in layout.motor_inputs(seed).iter().enumerate() {
        for &s in row {
            connect(
                &mut net,
                EYE + s,
                EYE + INNER + t,
                cfg.motor,
                440,
                cfg.motor_plastic,
            )?;
        }
    }
    if net.synapse_count() != CONTACTS {
        return Err("unexpected graph budget".into());
    }
    Ok(net)
}

pub fn build(seed: u64, rows: &[Row], cfg: &Settings, layout: &Layout) -> Result<Brain> {
    let net = network(seed, rows, cfg, layout)?;
    let learning = LearningConfig {
        enabled: true,
        a_plus: cfg.rate,
        a_minus: cfg.depression,
        tau_plus_us: cfg.pair_tau,
        tau_minus_us: cfg.pair_tau,
        stdp_window_us: 12000,
        ..Default::default()
    };
    Ok(GraphBuilder::new(
        net,
        PairStdp::try_from_config(&learning)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?)
}

#[derive(Debug, PartialEq, Serialize)]
pub struct Response {
    pub motor: [u32; OUTPUT],
    pub spikes: Vec<usize>,
    pub late: Vec<usize>,
    pub inhibitory: Vec<usize>,
    pub extra: usize,
    /// Inner index and first firing time since visual onset, in microseconds.
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub trace: Vec<(u16, u16)>,
}

/// Additional visual onsets use the same sensory cells. Their timestamps are
/// offsets from onset, without any information about the role of a frame.
#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Frame {
    pub at: u64,
    pub cue: Vec<usize>,
}

pub struct Stimulus<'a> {
    pub cue: &'a [usize],
    pub second: &'a [usize],
    pub frames: &'a [Frame],
    pub after: u64,
    pub stagger: u64,
}

impl Stimulus<'_> {
    pub fn events(&self) -> Result<Vec<(u64, usize)>> {
        self.events_with_width(EYE)
    }

    pub(super) fn events_with_width(&self, width: usize) -> Result<Vec<(u64, usize)>> {
        if self.stagger > 2400
            || self.after > 10000
            || (!self.second.is_empty() && self.stagger != 0)
            || (self.second.is_empty() && self.after != 0)
            || (!self.frames.is_empty() && self.stagger != 0)
            || self
                .frames
                .iter()
                .any(|f| f.cue.is_empty() || f.at <= self.after || f.at > 10000)
            || self.frames.windows(2).any(|p| p[0].at >= p[1].at)
        {
            return Err("invalid visual timing".into());
        }
        let mut events = Vec::new();
        for (frame, delay) in [(self.cue, 0), (self.second, self.after)]
            .into_iter()
            .chain(self.frames.iter().map(|f| (f.cue.as_slice(), f.at)))
        {
            if frame.windows(2).any(|p| p[0] >= p[1]) {
                return Err("expected sorted electrodes".into());
            }
            for &i in frame {
                if i >= width {
                    return Err("invalid electrode".into());
                }
                events.push((delay + self.stagger * (i as u64 % 4), i));
            }
        }
        // A collapsed sequence must not retain an order cue through event insertion.
        events.sort_unstable();
        if events.windows(2).any(|p| p[0] == p[1]) {
            return Err("duplicate simultaneous input".into());
        }
        Ok(events)
    }
}

#[cfg(test)]
pub fn drive(
    sim: &mut Brain,
    step: usize,
    frame: &[usize],
    teaching: Option<(usize, &Settings)>,
    parts: usize,
    stagger: u64,
) -> Result<Response> {
    present(
        sim,
        step,
        Stimulus {
            cue: frame,
            second: &[],
            frames: &[],
            after: 0,
            stagger,
        },
        teaching.map(|(effect, settings)| Teaching {
            effect: Some(effect),
            settings,
        }),
        &Layout {
            parts,
            ..Default::default()
        },
    )
}

#[derive(Clone, Copy)]
pub struct Teaching<'a> {
    pub effect: Option<usize>,
    pub settings: &'a Settings,
}

pub fn present(
    sim: &mut Brain,
    step: usize,
    stimulus: Stimulus<'_>,
    teaching: Option<Teaching<'_>>,
    layout: &Layout,
) -> Result<Response> {
    let parts = layout.parts;
    let events = stimulus.events()?;
    // Reject invalid schedules before enqueuing even the common primer.
    let mut previous = [None; EYE];
    for &(when, i) in &events {
        if let Some(last) = previous[i]
            && when - last
                < sim
                    .network()
                    .neuron(NeuronId(i as u64))
                    .unwrap()
                    .params()
                    .refractory_period_us
        {
            return Err("another frame precedes sensory recovery".into());
        }
        previous[i] = Some(when);
    }
    let (prime, gap) = teaching.map_or((0, 0), |lesson| {
        (lesson.settings.prime, lesson.settings.interval)
    });
    let target = teaching.and_then(|lesson| lesson.effect);
    if sim.pending_event_count() != 0
        || gap > 12000
        || (teaching.is_some() && events.last().is_some_and(|&(t, _)| t >= gap))
        || target.is_some_and(|k| k >= ACTIONS)
    {
        return Err("invalid exposure or pending events".into());
    }
    // current_time is the last event, which may be much earlier than the window end.
    let origin = step as u64 * WINDOW;
    if sim.current_time().0 > origin {
        return Err("trial overlaps previous input".into());
    }
    // At test time no teaching object exists. A primer cannot reach a probe.
    if prime != 0 {
        for i in EYE + INNER..CELLS {
            sim.schedule_external_input(SimTime(origin + 1), NeuronId(i as u64), 3.0)?;
        }
    }
    let onset = origin + prime;
    for &(lag, i) in &events {
        sim.schedule_external_input(SimTime(onset + 1 + lag), NeuronId(i as u64), 1.6)?;
    }
    if let Some(k) = target {
        for j in 0..POOL {
            sim.schedule_external_input(
                SimTime(onset + 1 + gap),
                NeuronId((EYE + INNER + k * POOL + j) as u64),
                3.0,
            )?;
        }
    }
    sim.run_until(SimTime(origin + WINDOW))?;
    if sim.pending_event_count() != 0 {
        return Err("unsettled trial".into());
    }
    let mut out = Response {
        motor: [0; OUTPUT],
        spikes: vec![0; parts],
        late: vec![0; parts],
        inhibitory: vec![0; parts],
        extra: 0,
        trace: Vec::new(),
    };
    let mut seen = [false; CELLS];
    let mut observed = Vec::with_capacity(events.len());
    let mut primed = [false; OUTPUT];
    for event in sim.drain_event_log().into_events() {
        if let ObservationEvent::SpikeEmitted(spike) = event {
            let i = spike.neuron_id.0 as usize;
            if spike.time.0 <= onset {
                if prime == 0
                    || spike.time.0 != origin + 1
                    || i < EYE + INNER
                    || std::mem::replace(&mut primed[i - EYE - INNER], true)
                {
                    return Err("unexpected activity before teaching cue".into());
                }
                continue;
            }
            let when = spike.time.0 - onset;
            if i < EYE {
                observed.push((when - 1, i));
                continue;
            }
            if seen[i] {
                out.extra += 1;
                continue;
            }
            seen[i] = true;
            if i >= EYE + INNER {
                out.motor[i - EYE - INNER] = when as u32;
            } else {
                let s = i - EYE;
                out.trace.push((s as u16, when.try_into()?));
                let group = layout.part(s);
                out.spikes[group] += 1;
                out.late[group] += usize::from(when > 351);
                out.inhibitory[group] += usize::from(inhibitory(s));
            }
        }
    }
    if prime != 0 && !primed.iter().all(|&p| p) {
        return Err("motor priming failed".into());
    }
    observed.sort_unstable();
    out.trace.sort_unstable();
    if out.extra != 0 || observed != events {
        return Err(format!(
            "{} repeated spikes, eye {}/{} at {}, inner {:?}",
            out.extra,
            observed.len(),
            events.len(),
            origin,
            out.spikes
        )
        .into());
    }
    Ok(out)
}

pub fn weights(sim: &Brain) -> Vec<f32> {
    (0..CONTACTS)
        .map(|i| {
            sim.network()
                .synapse(SynapseId(i as u64))
                .unwrap()
                .weight()
                .get()
        })
        .collect()
}

#[derive(Serialize)]
pub struct Changes {
    initial: f64,
    final_sum: f64,
    absolute: f64,
    increased: usize,
    decreased: usize,
}

pub fn changes(before: &[f32], brain: &Brain) -> Vec<Changes> {
    let after = weights(brain);
    let bounds = [0, K * INNER, (K + AFFERENTS) * INNER, CONTACTS];
    bounds
        .windows(2)
        .map(|b| {
            let a = &before[b[0]..b[1]];
            let z = &after[b[0]..b[1]];
            Changes {
                initial: a.iter().map(|&v| v as f64).sum(),
                final_sum: z.iter().map(|&v| v as f64).sum(),
                absolute: a
                    .iter()
                    .zip(z)
                    .map(|(&x, &y)| (x as f64 - y as f64).abs())
                    .sum(),
                increased: a.iter().zip(z).filter(|(x, y)| x < y).count(),
                decreased: a.iter().zip(z).filter(|(x, y)| x > y).count(),
            }
        })
        .collect()
}
