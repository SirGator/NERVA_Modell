//! A prospective comparison on four discarded forks of one live state.

use super::*;
use nerva::runtime::GeometryUpdate;
use std::collections::BTreeMap;

#[path = "../dose/native.rs"]
pub(crate) mod dose;

const PROBES: [u64; 5] = [1, 25, 49, 73, 96];
const ARMS: [(&str, bool, bool); 4] = [
    ("baseline", false, false),
    ("quarter", true, false),
    ("spread", false, true),
    ("both", true, true),
];

struct Projection {
    // Anatomical plan once per net, never conditioned on an observation.
    contacts: Vec<(SynapseId, u64)>,
}

impl Projection {
    fn new(tissue: &Tissue, seed: u64) -> Result<Self> {
        let net = tissue.network();
        let mut contacts = Vec::new();
        let mut rng = Draw(seed ^ 0x7d1b9f4e);
        for dst in MOTOR..COMPETITORS {
            let mut ids = Vec::new();
            for &id in net.incoming_synapse_ids(nid(dst)) {
                let edge = net.synapse(id).ok_or("lost input")?;
                if (FRONT..MOTOR).contains(&(edge.pre().0 as usize))
                    && net.neuron(edge.pre()).ok_or("lost source")?.polarity()
                        == Polarity::Excitatory
                {
                    if edge.delay_us() != 440 || !edge.is_enabled() {
                        return Err("wrong association input".into());
                    }
                    ids.push(id);
                }
            }
            let n = ids.len();
            if n < 2 {
                return Err("cannot spread arrivals".into());
            }
            let order = sample(&mut rng, 0..n, n);
            // Pair each offset with its exact complement even if rounding occurs.
            let mut total = 0;
            for (i, &j) in order.iter().enumerate() {
                let denominator = (n - 1) as u64;
                let displacement =
                    (360 * (2 * i).abs_diff(n - 1) as u64 + denominator / 2) / denominator;
                let delay = if 2 * i < n {
                    440 - displacement
                } else {
                    440 + displacement
                };
                contacts.push((ids[j], delay));
                total += delay;
            }
            if total != 440 * n as u64 {
                return Err("mean contact delay changed".into());
            }
        }
        Ok(Self { contacts })
    }

    fn frozen(&self, parent: &Agent, quarter: bool, spread: bool) -> Result<Agent> {
        let mut tissue = parent.tissue.diagnostic_fork()?;
        tissue.freeze_learning();
        if quarter {
            let updates = self
                .contacts
                .iter()
                .map(|&(id, _)| -> Result<_> {
                    let weight = tissue
                        .network()
                        .synapse(id)
                        .ok_or("missing contact")?
                        .weight();
                    Ok((id, Weight::new(weight.get() * 0.25)?))
                })
                .collect::<Result<Vec<_>>>()?;
            tissue.set_synapse_weights(&updates)?;
        }
        if spread {
            tissue.apply_geometry(
                tissue.current_time(),
                GeometryUpdate {
                    delays: self.contacts.clone(),
                    ..Default::default()
                },
            )?;
        }
        tissue.set_dynamics_auditing(true);
        Ok(Agent {
            mode: Mode::Frozen,
            clock: parent.clock,
            random: parent.random,
            blocked_groups: [None; 2],
            motor_regulation_us: Default::default(),
            adapting_receptors: None,
            tissue,
        })
    }

    fn check_boundary(&self, tissue: &Tissue) -> Result<()> {
        if self
            .contacts
            .iter()
            .any(|&(id, _)| tissue.has_pending_arrival(id))
        {
            return Err("unfinished motor packets on treated edges".into());
        }
        Ok(())
    }
}

fn probe(mut copy: Agent, projection: &Projection, rgb: &[u8]) -> Result<Value> {
    let origin = copy.clock * STEP_US;
    let mut packets = vec![];
    let mut available = BTreeMap::new();
    let reply = copy.observe_with_events(rgb, 1280, 800, true, |event| {
        match *event {
            ObservationEvent::SynapticArrival {
                time,
                synapse_id,
                source,
                target,
                amplitude,
            } if (MOTOR..COMPETITORS).contains(&(target.0 as usize)) => {
                packets.push((
                    time.0 - origin,
                    synapse_id.0,
                    source.0,
                    target.0,
                    f64::from(amplitude),
                ));
            }
            ObservationEvent::NeuronIntegrated {
                time,
                target,
                refractory_until,
                ..
            } if (MOTOR..COMPETITORS).contains(&(target.0 as usize)) => {
                available.insert((time.0 - origin, target.0), time >= refractory_until);
            }
            _ => {}
        }
        false
    })?;
    if reply["cells"] != CELLS || reply["edges"] != 26_852 || reply["changes"] != 0 {
        return Err("fork changed inventory or learned".into());
    }
    projection.check_boundary(&copy.tissue)?;
    // Availability means outside refractoriness immediately before the input
    // batch. It is not a causal attribution of the ensuing discharge.
    let packets = packets
        .into_iter()
        .map(|(t, id, source, target, amp)| -> Result<_> {
            let open = *available
                .get(&(t, target))
                .ok_or("packet without integration")?;
            Ok((t, id, source, target, amp, open))
        })
        .collect::<Result<Vec<_>>>()?;
    Ok(json!({"reply":reply,"packets":packets}))
}

fn next(parent: &mut Agent, projection: &Projection, rgb: &[u8]) -> Result<Value> {
    let mut result = json!({});
    if PROBES.contains(&(parent.clock + 1)) {
        parent.validate()?;
        projection.check_boundary(&parent.tissue)?;
        let before = postcard::to_stdvec(&*parent)?;
        let mut arms = json!({});
        for (arm, quarter, spread) in ARMS {
            let copy = projection.frozen(parent, quarter, spread)?;
            arms[arm] = probe(copy, projection, rgb)?;
        }
        if before != postcard::to_stdvec(&*parent)? {
            return Err("fork changed parent".into());
        }
        result["checkpoint"] = json!(digest(&before));
        result["arms"] = arms;
    }
    result["live"] = parent.observe(rgb, 1280, 800, false)?;
    Ok(result)
}

pub(crate) fn run() -> Result<()> {
    let seed = std::env::args()
        .nth(1)
        .ok_or("expected network seed")?
        .parse()?;
    let mut parent = Agent::new(seed, Mode::Joint, Competition::ShortEarly)?;
    let projection = Projection::new(&parent.tissue, seed)?;
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let path: PathBuf = serde_json::from_str(&line?)?;
        let frame = regular(&path, Grid::rgb_bytes(1280, 800)? as u64)?;
        let mut result = next(&mut parent, &projection, &frame)?;
        if parent.clock == 1 {
            result["delays"] = json!(&projection.contacts);
        }
        writeln!(out, "{result}")?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_excitatory_motor_projections_are_edited() -> Result<()> {
        let parent = Agent::new(117, Mode::Joint, Competition::ShortEarly)?;
        let projection = Projection::new(&parent.tissue, 117)?;
        let both = projection.frozen(&parent, true, true)?;
        let plan: BTreeMap<_, _> = projection.contacts.iter().copied().collect();
        let old = parent.tissue.network();
        let new = both.tissue.network();
        assert_eq!(old.synapse_count(), new.synapse_count());
        assert!(!both.tissue.learning_enabled() && parent.tissue.learning_enabled());
        for a in old.synapses() {
            let b = new.synapse(a.id()).unwrap();
            assert_eq!(
                (a.pre(), a.post(), a.is_plastic()),
                (b.pre(), b.post(), b.is_plastic())
            );
            let eligible = (MOTOR..COMPETITORS).contains(&(a.post().0 as usize))
                && old.neuron(a.pre()).unwrap().polarity() == Polarity::Excitatory;
            assert_eq!(plan.contains_key(&a.id()), eligible);
            if eligible {
                assert_eq!(b.weight().get(), a.weight().get() * 0.25);
                assert_eq!(b.delay_us(), plan[&a.id()]);
            } else {
                assert_eq!((a.weight(), a.delay_us()), (b.weight(), b.delay_us()));
            }
        }
        Ok(())
    }
}
