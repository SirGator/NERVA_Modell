use std::collections::BTreeMap;

const IN: usize = 2 * BANK;
const NC: usize = 96;
const W: u64 = 30_000;
const BIN: u64 = 250;

#[derive(Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Intervention {
    Baseline,
    TauHalf,
    TauDouble,
    DelayFlat,
    DelayLane,
    InhibitionHalf,
    InhibitionDouble,
}

const ARMS: [Intervention; 7] = [
    Intervention::Baseline,
    Intervention::TauHalf,
    Intervention::TauDouble,
    Intervention::DelayFlat,
    Intervention::DelayLane,
    Intervention::InhibitionHalf,
    Intervention::InhibitionDouble,
];

#[derive(Deserialize)]
#[serde(rename_all = "snake_case", deny_unknown_fields)]
pub enum Pipeline {
    Frames {
        references: Vec<Vec<Drive>>,
        probes: Vec<Vec<Drive>>,
    },
    Replay {
        references: Vec<Trace>,
        probes: Vec<Trace>,
    },
}

fn perturb(net: &mut Network, regime: Intervention) -> Result<()> {
    let tau_scale = match regime {
        Intervention::TauHalf => Some(0.5),
        Intervention::TauDouble => Some(2.),
        _ => None,
    };
    if let Some(scale) = tau_scale {
        for id in (IN..IN + NC).map(nid) {
            let cell = net.neuron_mut(id).ok_or("missing cortex neuron")?;
            cell.set_membrane_tau_us(SimTime::ZERO, cell.params().membrane_tau_us * scale)?;
        }
    }
    if regime == Intervention::DelayFlat {
        let mut totals = [(0_u64, 0_u64); NC];
        for e in net.synapses().filter(|e| e.is_plastic()) {
            let p = &mut totals[e.post().0 as usize - IN];
            p.0 += e.delay_us();
            p.1 += 1;
        }
        let rounded = totals.map(|(t, n)| (t + n / 2) / n);
        for e in net.synapses_mut().filter(|e| e.is_plastic()) {
            e.set_delay_us(rounded[e.post().0 as usize - IN])?;
        }
    }
    if regime == Intervention::DelayLane {
        for e in net.synapses_mut().filter(|e| e.is_plastic()) {
            let half = (e.pre().0 as usize / PLANES) % 2;
            let old = e.delay_us();
            e.set_delay_us(if half == 0 { old - 80 } else { old + 80 })?;
        }
    }
    let inhibitory_scale = match regime {
        Intervention::InhibitionHalf => Some(0.5),
        Intervention::InhibitionDouble => Some(2.),
        _ => None,
    };
    if let Some(scale) = inhibitory_scale {
        for e in net.synapses_mut().filter(|e| e.pre().0 as usize >= IN + NC) {
            e.set_weight(Weight::new(e.weight().get() * scale)?)?;
        }
    }
    Ok(())
}

#[derive(Serialize)]
struct Revision {
    pairs: u64,
    active: usize,
    tau_changed: usize,
    delay_changed: usize,
    inhibitory_weight_changed: usize,
    excitation_changed: usize,
}

fn compare_structure(base: &Network, current: &Network, regime: Intervention) -> Result<Revision> {
    let mut result = Revision {
        pairs: 0xcbf29ce484222325,
        active: 0,
        tau_changed: 0,
        delay_changed: 0,
        inhibitory_weight_changed: 0,
        excitation_changed: 0,
    };
    for (a, b) in base.synapses().zip(current.synapses()) {
        if a.id() != b.id()
            || a.pre() != b.pre()
            || a.post() != b.post()
            || a.is_plastic() != b.is_plastic()
            || !b.is_enabled()
            || b.weight().get() <= 0.
        {
            return Err("changed active contact inventory".into());
        }
        for v in [b.id().0, b.pre().0, b.post().0] {
            hash(&mut result.pairs, v);
        }
        result.active += 1;
        if a.delay_us() != b.delay_us() {
            if !a.is_plastic() {
                return Err("changed internal conduction".into());
            }
            result.delay_changed += 1;
        }
        if a.weight() != b.weight() {
            if a.pre().0 as usize >= IN + NC {
                result.inhibitory_weight_changed += 1;
            } else {
                result.excitation_changed += 1;
            }
        }
    }
    for id in base.neuron_ids() {
        let a = base.neuron(id).ok_or("missing original neuron")?;
        let b = current.neuron(id).ok_or("missing intervention neuron")?;
        let mut p = *a.params();
        p.membrane_tau_us = b.params().membrane_tau_us;
        if a.position() != b.position()
            || a.polarity() != b.polarity()
            || a.base_threshold() != b.base_threshold()
            || p != *b.params()
        {
            return Err("unexpected cell property change".into());
        }
        if a.params().membrane_tau_us != p.membrane_tau_us {
            if !(IN..IN + NC).contains(&(id.0 as usize)) {
                return Err("changed relay or inhibitory integration".into());
            }
            result.tau_changed += 1;
        }
    }
    let counts = (
        result.tau_changed,
        result.delay_changed,
        result.inhibitory_weight_changed,
    );
    let valid = match regime {
        Intervention::Baseline => counts == (0, 0, 0),
        Intervention::TauHalf | Intervention::TauDouble => counts == (NC, 0, 0),
        Intervention::DelayFlat | Intervention::DelayLane => {
            counts.0 == 0 && counts.1 > 0 && counts.2 == 0
        }
        Intervention::InhibitionHalf | Intervention::InhibitionDouble => counts == (0, 0, 4 * NC),
    };
    if !valid
        || result.excitation_changed != 0
        || result.active != NC * 101
        || current.neuron_count() != IN + NC + NC / 6
    {
        return Err("intervention changed an uncontrolled factor".into());
    }
    Ok(result)
}

type Field = Vec<(u16, u16, u16)>;

#[derive(Serialize)]
struct Sample {
    afferent_count: usize,
    afferent_hash: u64,
    charge: f64,
    inhibitory_charge: f64,
    current: Field,
    voltage: Field,
    spikes: Trace,
}

fn quantize(field: BTreeMap<(u16, u16), f64>) -> Field {
    field
        .into_iter()
        .filter_map(|((t, i), x)| {
            let val = (x.max(0.) * 100.).round() as u16;
            (val > 0).then_some((t, i, val))
        })
        .collect()
}

fn boundary(reference: &CapacitySim, pulses: &Trace) -> Result<Sample> {
    let mut sim = reference.diagnostic_fork()?;
    sim.set_dynamics_auditing(true);
    schedule_relay(&mut sim, pulses)?;
    sim.run_until(SimTime(W))?;
    let mut replay = Trace::new();
    let mut spikes = Trace::new();
    let mut arrival = BTreeMap::new();
    let mut voltage = BTreeMap::new();
    let mut afferent_count = 0;
    let mut afferent_hash = 0xcbf29ce484222325;
    let mut charge = 0.;
    let mut inhibitory_charge = 0.;
    for event in sim.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(spike) => {
                let i = spike.neuron_id.0 as usize;
                if i < IN {
                    replay.push((spike.time.0, i));
                } else if (IN..IN + NC).contains(&i) {
                    spikes.push((spike.time.0, i - IN));
                }
            }
            ObservationEvent::SynapticArrival {
                time,
                synapse_id,
                source,
                target,
                amplitude,
            } if (IN..IN + NC).contains(&(target.0 as usize)) => {
                if source.0 < IN as u64 {
                    for x in [time.0, synapse_id.0, u64::from(amplitude.to_bits())] {
                        hash(&mut afferent_hash, x);
                    }
                    afferent_count += 1;
                    charge += f64::from(amplitude);
                    *arrival
                        .entry(((time.0 / BIN) as u16, target.0 as u16 - IN as u16))
                        .or_insert(0.) += f64::from(amplitude);
                } else if amplitude < 0. {
                    inhibitory_charge -= f64::from(amplitude);
                }
            }
            ObservationEvent::NeuronIntegrated {
                time,
                target,
                potential_before,
                summed_input,
                threshold,
                refractory_until,
                ..
            } if (IN..IN + NC).contains(&(target.0 as usize)) && time >= refractory_until => {
                let before_crossing =
                    f64::from(potential_before + summed_input) / f64::from(threshold);
                let slot = (time.0 as u16 / BIN as u16, target.0 as u16 - IN as u16);
                let max = voltage.entry(slot).or_insert(0_f64);
                *max = max.max(before_crossing);
            }
            _ => {}
        }
    }
    replay.sort_unstable();
    spikes.sort_unstable();
    if &replay != pulses {
        return Err("receiver replay changed".into());
    }
    Ok(Sample {
        afferent_count,
        afferent_hash,
        charge,
        inhibitory_charge,
        current: quantize(arrival),
        voltage: quantize(voltage),
        spikes,
    })
}

#[derive(Serialize)]
struct TimedArm {
    weights: &'static str,
    regime: Intervention,
    revision: Revision,
    references: Vec<Sample>,
    probes: Vec<Sample>,
}

#[derive(Serialize)]
pub struct TimedStudy {
    cells: usize,
    contacts: usize,
    changed_weights: usize,
    receiver_refs: Vec<Trace>,
    receiver_probes: Vec<Trace>,
    arms: Vec<TimedArm>,
}

pub fn timing_study(seed: u64, input: Pipeline, train: Option<Vec<Drive>>) -> Result<TimedStudy> {
    let decode = |episodes: Vec<Vec<Drive>>| -> Result<Vec<Trace>> {
        episodes
            .iter()
            .map(|pixels| {
                if pixels.len() != 4 {
                    return Err("four physical frame windows required".into());
                }
                let [_, _, o] = front(seed, 16, PROBE_PERIOD, pixels)?;
                Ok(o)
            })
            .collect()
    };
    let (refs, probes) = match input {
        Pipeline::Frames { references, probes } => (decode(references)?, decode(probes)?),
        Pipeline::Replay { references, probes } => (references, probes),
    };
    if refs.len() != 4
        || probes.len() != 4
        || refs
            .iter()
            .chain(&probes)
            .flatten()
            .any(|&(t, i)| t > W || i >= IN)
    {
        return Err("invalid replay aperture".into());
    }
    let shape = Shape {
        name: "E".into(),
        cells: NC,
        coarse_degree: 48,
        local: true,
        matched_degree: false,
    };
    let (net, _) = population(seed, 16, &shape, 21.)?;
    let mut initial = vec![("initial", net)];
    let mut changed_weights = 0;
    if let Some(tape) = train {
        let [_, _, drive] = front(seed, 16, 24_000, &tape)?;
        let (trained, n) = train_cortex(&initial[0].1, &drive)?;
        changed_weights = n;
        initial.push(("trained", trained));
    }
    let cells = initial[0].1.neuron_count();
    let contacts = initial[0].1.synapse_count();
    let mut arms = Vec::new();
    for (weights, base) in initial {
        for regime in ARMS {
            let mut network = base.clone();
            perturb(&mut network, regime)?;
            let revision = compare_structure(&base, &network, regime)?;
            let sim = runtime(network, false)?;
            let run = |t: &Trace| boundary(&sim, t);
            arms.push(TimedArm {
                weights,
                regime,
                revision,
                references: refs.iter().map(run).collect::<Result<_>>()?,
                probes: probes.iter().map(run).collect::<Result<_>>()?,
            });
        }
    }
    Ok(TimedStudy {
        cells,
        contacts,
        changed_weights,
        arms,
        receiver_refs: refs,
        receiver_probes: probes,
    })
}
