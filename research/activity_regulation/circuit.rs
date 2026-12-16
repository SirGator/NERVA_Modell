use nerva::math::try_distance_attenuation;

pub type Pulse = (u64, usize);
pub const EPOCHS: usize = 28;
pub const PERIOD: u64 = 25_000;
pub const WASHOUT: u64 = 150_000;
const RATE_TARGET: f32 = 18.;
const INPUT_GATE: f32 = 4.;
const MINIMUM: f32 = 0.55;
const MAXIMUM: f32 = 1.50;
const MAXIMUM_STEP: f32 = 0.035;

#[derive(Clone, Copy, PartialEq, Eq, Debug, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Policy {
    Fixed,
    Fast,
    Local(u16),
    Shuffled(u16),
}

fn propose(threshold: f32, firing: f32, arrivals: f32, eta: f32) -> f32 {
    let step = (eta * (firing - RATE_TARGET)).clamp(-MAXIMUM_STEP, MAXIMUM_STEP);
    if step < 0. && arrivals < INPUT_GATE {
        threshold
    } else {
        (threshold + step).clamp(MINIMUM, MAXIMUM)
    }
}

#[derive(Serialize)]
pub struct Epoch {
    at: u64,
    afferent_spikes: usize,
    lower: usize,
    upper: usize,
    withheld: usize,
    at_floor: usize,
    at_ceiling: usize,
    base_mean: f64,
    firing_rate_mean: f64,
    input_rate_mean: f64,
}

impl Circuit {
    pub fn activity_probe(seed: u64, offset: usize, policy: Policy) -> Result<Self> {
        if !matches!(offset, 0 | 2) {
            return Err("unsupported inhibition comparison".into());
        }
        let base = Self::new(seed, Layout::Relay, true)?;
        let (mut net, rule, _, _) = base.sim.into_parts();
        if policy == Policy::Fixed {
            let alternative = Self::new(seed, Layout::Relay, false)?;
            for i in 2 * BANK..3 * BANK {
                *net.neuron_mut(nid(i)).ok_or("missing receiver")? = alternative
                    .sim
                    .network()
                    .neuron(nid(i))
                    .ok_or("missing fixed receiver")?
                    .clone();
            }
        }
        for i in 0..BANK {
            for j in [3, 4] {
                let edge = net
                    .synapse_mut(SynapseId((9 * i + j) as u64))
                    .ok_or("missing bridge")?;
                edge.set_weight(Weight::new(1.5 * edge.weight().get())?)?;
            }
            if offset != 0 {
                for j in [7, 8] {
                    let id = SynapseId((9 * i + j) as u64);
                    let before = net.synaptic_attenuation(id, DECAY_LENGTH)?;
                    let edge = net.remove_synapse(id)?;
                    let (x, y, plane) = cell_coords(i);
                    let bank = edge.post().0 as usize / BANK;
                    let dest = nid(bank * BANK + (y * SIDE + (x ^ offset)) * PLANES + plane);
                    let from = net
                        .neuron(edge.pre())
                        .ok_or("missing inhibitory source")?
                        .position();
                    let to = net
                        .neuron(dest)
                        .ok_or("missing inhibitory destination")?
                        .position();
                    let after = try_distance_attenuation(from.distance_to(to), DECAY_LENGTH)?;
                    let intended = before * edge.weight().get();
                    let w = intended / after;
                    if (w * after - intended).abs() > 1e-7 {
                        return Err("inhibitory contact does not match LR-0090-A amplitude".into());
                    }
                    net.add_synapse(Synapse::new(
                        id,
                        edge.pre(),
                        dest,
                        Weight::new(w)?,
                        edge.delay_us(),
                        false,
                    )?)?;
                }
            }
        }
        let mut sim =
            GraphBuilder::new(net, rule, RuntimeConfig::default(), DECAY_LENGTH).build()?;
        sim.freeze_learning();
        Ok(Self {
            sim,
            background: Vec::new(),
        })
    }

    pub fn inventory_signature(&self) -> Result<serde_json::Value> {
        let net = self.sim.network();
        let budget = self.budget()?;
        let mut degrees = [[0_u32; 2]; CELLS];
        let mut drive_hash = 0xcbf29ce484222325;
        let mut inhibition = 0f64;
        for i in 0..CONTACTS {
            let id = SynapseId(i as u64);
            let edge = net.synapse(id).ok_or("missing contact inventory")?;
            if !edge.is_enabled() || edge.weight().get() <= 0. {
                return Err("non-active contact in budget".into());
            }
            degrees[edge.pre().0 as usize][1] += 1;
            degrees[edge.post().0 as usize][0] += 1;
            if i % 9 < 7 {
                for v in [
                    i as u64,
                    edge.pre().0,
                    edge.post().0,
                    u64::from(edge.weight().get().to_bits()),
                    edge.delay_us(),
                ] {
                    hash(&mut drive_hash, v);
                }
            } else {
                inhibition +=
                    f64::from(net.synaptic_attenuation(id, DECAY_LENGTH)? * edge.weight().get());
            }
        }
        let mut degree_hash = 0xcbf29ce484222325;
        for [input, output] in degrees {
            hash(&mut degree_hash, u64::from(input));
            hash(&mut degree_hash, u64::from(output));
        }
        Ok(
            serde_json::json!({"actual":budget,"drive_hash":drive_hash,"degrees":degree_hash,
                             "effective_inhibition":inhibition}),
        )
    }

    pub fn clone_at_boundary(&self) -> Result<Self> {
        Ok(Self {
            sim: self.sim.diagnostic_fork()?,
            background: Vec::new(),
        })
    }

    pub fn thresholds(&self) -> Result<Vec<f32>> {
        (2 * BANK..3 * BANK)
            .map(|i| {
                self.sim
                    .network()
                    .neuron(nid(i))
                    .map(Neuron::base_threshold)
                    .ok_or_else(|| "missing receiver cell".into())
            })
            .collect()
    }

    fn advance_boundary(&mut self, last: SimTime) -> Result<()> {
        self.sim.run_until(last)?;
        self.sim.apply_geometry(last, Default::default())?;
        Ok(())
    }

    pub fn expose(&self, tape: &[Vec<Pulse>], policy: Policy) -> Result<(Self, Vec<Epoch>)> {
        let mut c = self.clone_at_boundary()?;
        let mut epochs = Vec::new();
        let start = c.sim.current_time().0;
        for (i, pulses) in tape.iter().enumerate() {
            let from = start + PERIOD * i as u64 + 1;
            for &(dt, source) in pulses {
                Self::pulse(&mut c.sim, from + dt, &[source])?;
            }
            let last = SimTime(start + PERIOD * (i as u64 + 1));
            c.advance_boundary(last)?;
            let observed = c
                .sim
                .drain_event_log()
                .into_events()
                .into_iter()
                .filter_map(|e| match e {
                    ObservationEvent::SpikeEmitted(s)
                        if (s.neuron_id.0 as usize) < BANK && s.time.0 >= from =>
                    {
                        Some((s.time.0 - from, s.neuron_id.0 as usize))
                    }
                    _ => None,
                })
                .collect::<Vec<_>>();
            if observed != *pulses {
                return Err("the actual afferent exposure changed".into());
            }
            let row = c.adapt(last, pulses.len(), policy)?;
            epochs.push(row);
        }
        let tail = SimTime(c.sim.current_time().0 + WASHOUT);
        c.advance_boundary(tail)?;
        c.sim.drain_event_log();
        Ok((c, epochs))
    }

    fn adapt(&mut self, now: SimTime, afferent_spikes: usize, policy: Policy) -> Result<Epoch> {
        let mut e = Epoch {
            at: now.0,
            afferent_spikes,
            lower: 0,
            upper: 0,
            withheld: 0,
            at_floor: 0,
            at_ceiling: 0,
            base_mean: 0.,
            firing_rate_mean: 0.,
            input_rate_mean: 0.,
        };
        let rate = if let Policy::Local(r) = policy {
            Some(f32::from(r) * 0.0001)
        } else {
            None
        };
        for id in (2 * BANK..3 * BANK).map(nid) {
            let mut cell = self
                .sim
                .network()
                .neuron(id)
                .ok_or("missing local state")?
                .clone();
            cell.advance_to(now)?;
            let firing = cell.estimated_firing_rate_hz();
            let input = cell.estimated_input_rate();
            let old = cell.base_threshold();
            let next = rate.map_or(old, |eta| propose(old, firing, input, eta));
            if let Some(_) = rate {
                e.withheld += usize::from(firing < RATE_TARGET && input < INPUT_GATE);
            }
            if next != old {
                self.sim.update_neuron(id, |n| {
                    n.advance_to(now)?;
                    n.set_threshold(next)
                })?;
            }
            e.lower += usize::from(next < old);
            e.upper += usize::from(next > old);
            e.at_floor += usize::from(next == MINIMUM);
            e.at_ceiling += usize::from(next == MAXIMUM);
            e.base_mean += f64::from(next) / BANK as f64;
            e.firing_rate_mean += f64::from(firing) / BANK as f64;
            e.input_rate_mean += f64::from(input) / BANK as f64;
        }
        Ok(e)
    }

    pub fn shuffle_thresholds(&mut self, seed: u64) -> Result<()> {
        let mut cells = self.thresholds()?;
        let mut draw = Draw(seed);
        for lane in 0..PLANES {
            let indices = (lane..BANK).step_by(PLANES).collect::<Vec<_>>();
            for j in (1..indices.len()).rev() {
                let k = (draw.unit() * (j + 1) as f32) as usize;
                cells.swap(indices[j], indices[k]);
            }
        }
        let now = self.sim.current_time();
        for (i, base) in cells.into_iter().enumerate() {
            self.sim.update_neuron(nid(2 * BANK + i), |n| {
                n.advance_to(now)?;
                n.set_threshold(base)
            })?;
        }
        Ok(())
    }

    pub fn probe(&self, background: &[usize], features: &[Pulse]) -> Result<Trial> {
        let mut sim = self.sim.diagnostic_fork()?;
        let origin = sim.current_time().0 + 1;
        for t in (origin..origin + WINDOW).step_by(CONTRAST_INTERVAL as usize) {
            Self::pulse(&mut sim, t, background)?;
        }
        for &(t, source) in features {
            Self::pulse(&mut sim, origin + t, &[source])?;
        }
        sim.run_until(SimTime(origin + WINDOW - 1))?;
        let mut result = Trial {
            spikes: std::array::from_fn(|_| Vec::new()),
            arrivals: [0; 9],
            magnitude: [0.; 9],
            active_contacts: CONTACTS,
            canceled: 0,
        };
        for e in sim.drain_event_log().into_events() {
            match e {
                ObservationEvent::SpikeEmitted(s) if s.time.0 >= origin => {
                    let i = s.neuron_id.0 as usize;
                    result.spikes[i / BANK].push(((s.time.0 - origin) as u16, (i % BANK) as u16));
                }
                ObservationEvent::SynapticArrival {
                    time,
                    synapse_id,
                    amplitude,
                    ..
                } if time.0 >= origin => {
                    let i = synapse_id.0 as usize % 9;
                    result.arrivals[i] += 1;
                    result.magnitude[i] += f64::from(amplitude.abs());
                }
                _ => {}
            }
        }
        Ok(result)
    }
}

#[cfg(test)]
mod activity_tests {
    use super::*;

    #[test]
    fn local_rule_guards_reduces_and_caps() {
        assert_eq!(propose(1., 0., 0., 0.0016), 1.);
        assert!(propose(1., 0., 4., 0.0016) < 1.);
        assert_eq!(propose(1., 900., 10., 0.0016), 1.035);
        assert_eq!(propose(MINIMUM, 0., 10., 0.0016), MINIMUM);
        assert_eq!(propose(MAXIMUM, 80., 10., 0.0016), MAXIMUM);
    }

    #[test]
    fn native_empty_exposure_keeps_thresholds_and_stays_silent() -> Result<()> {
        let c = Circuit::activity_probe(90101, 2, Policy::Local(16))?;
        let before = c.thresholds()?;
        let (end, trace) = c.expose(&vec![Vec::new(); EPOCHS], Policy::Local(16))?;
        assert_eq!(end.thresholds()?, before);
        assert!(
            trace
                .iter()
                .all(|e| e.withheld == BANK && e.lower == 0 && e.upper == 0)
        );
        assert!(end.probe(&[], &[])?.spikes.iter().all(Vec::is_empty));
        Ok(())
    }

    #[test]
    fn controls_keep_the_graph_and_permutation_keeps_each_lane() -> Result<()> {
        let mut local = Circuit::activity_probe(90111, 0, Policy::Local(8))?;
        let fast = Circuit::activity_probe(90111, 0, Policy::Fast)?;
        let fixed = Circuit::activity_probe(90111, 0, Policy::Fixed)?;
        assert_eq!(local.inventory_signature()?, fast.inventory_signature()?);
        assert_eq!(fixed.inventory_signature()?, fast.inventory_signature()?);
        let b = local.thresholds()?;
        local.shuffle_thresholds(9014)?;
        let a = local.thresholds()?;
        assert_ne!(a, b);
        for lane in 0..PLANES {
            let sorted = |xs: &[f32]| {
                let mut values = xs
                    .iter()
                    .skip(lane)
                    .step_by(PLANES)
                    .map(|x| x.to_bits())
                    .collect::<Vec<_>>();
                values.sort_unstable();
                values
            };
            assert_eq!(sorted(&a), sorted(&b));
        }
        Ok(())
    }
}
