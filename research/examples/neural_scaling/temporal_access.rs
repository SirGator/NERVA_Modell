//! LR-0075 E09b. Probes branch from a common live system. Analysis receives
//! spike trains, never the other way round. No classification inside this module.
use super::*;

const COPY_US: u64 = 1100;
const FRAME_US: u64 = 32_000;

struct Cuts {
    all: Vec<SynapseId>,
    paired: Vec<SynapseId>,
    control: Vec<SynapseId>,
    // At-rest diagnostics ignore all earlier activity. These are not predictions
    // of the state-dependent membrane voltage during the learning sequence.
    excited: Vec<usize>,
    summed: Vec<f64>,
}

fn cuts(e: &Engine, motor: usize) -> Result<Cuts> {
    let source = |id: NeuronId| (id.0 as usize) < MOTOR && id.0 as usize % 4 == motor;
    let net = e.sim.network();
    let mut used = BTreeSet::new();
    let mut plan = Cuts {
        all: vec![],
        paired: vec![],
        control: vec![],
        excited: vec![0; e.cfg.n],
        summed: vec![0.; e.cfg.n],
    };
    for edge in net.synapses().filter(|s| s.is_enabled() && source(s.pre())) {
        let index = edge.post().0 as usize;
        let pre = net.neuron(edge.pre()).ok_or("missing source")?;
        plan.summed[index] += f64::from(net.synaptic_amplitude(edge.id(), 5.)?.get());
        if pre.polarity() == Polarity::Excitatory {
            plan.excited[index] += 1;
        }
        if !(MOTOR..MOTOR + e.cfg.port).contains(&index) {
            continue;
        }
        plan.all.push(edge.id());
        let Some(other) = net
            .incoming_synapses(edge.post())?
            .filter(|s| {
                s.is_enabled()
                    && !source(s.pre())
                    && s.delay_us() == edge.delay_us()
                    && net.neuron(s.pre()).unwrap().polarity() == pre.polarity()
                    && !used.contains(&s.id())
            })
            .min_by_key(|s| {
                (
                    net.neuron(s.pre())
                        .unwrap()
                        .spike_count()
                        .abs_diff(pre.spike_count()),
                    (edge.weight().get() - s.weight().get()).abs().to_bits(),
                    s.id(),
                )
            })
        else {
            continue;
        };
        used.insert(other.id());
        plan.paired.push(edge.id());
        plan.control.push(other.id());
    }
    Ok(plan)
}

fn cut_probe(e: &Engine, motor: usize, onset: u64, ids: &[SynapseId]) -> Result<Value> {
    let mut branch = e.fork()?;
    let net = branch.sim.network();
    let table = ids
        .iter()
        .map(|&id| {
            let s = net.synapse(id).unwrap();
            let pre = net.neuron(s.pre()).unwrap();
            json!([
                id.0,
                s.pre().0,
                s.post().0,
                pre.polarity() == Polarity::Inhibitory,
                s.delay_us(),
                pre.spike_count(),
                s.weight().get()
            ])
        })
        .collect::<Vec<_>>();
    let cancelled = branch.sim.disable_synapses_and_cancel_arrivals(ids)?;
    let mut out = branch.step_timed(None, Some(motor), false, false, onset, FRAME_US)?;
    Ok(json!({"edges":table,"cancelled":cancelled,"spikes":out["spikes"].take()}))
}

fn probe(e: &Engine, image: Option<&Packet>, motor: Option<usize>, onset: u64) -> Result<Value> {
    let mut out = e
        .fork()?
        .step_timed(image, motor, false, false, onset, FRAME_US)?;
    if let Some(m) = motor
        && image.is_none()
    {
        let c = cuts(e, m)?;
        let port = MOTOR..MOTOR + e.cfg.port;
        out["all"] = cut_probe(e, m, onset, &c.all)?;
        out["paired"] = cut_probe(e, m, onset, &c.paired)?;
        out["control"] = cut_probe(e, m, onset, &c.control)?;
        out["geometry"] = json!({
          "max_exc":c.excited.iter().max(),
          "max_exc_port":c.excited[port.clone()].iter().max(),
          "max_net":c.summed.iter().copied().reduce(f64::max),
          "max_net_port":c.summed[port].iter().copied().reduce(f64::max)
        });
    }
    Ok(out)
}

pub(super) fn run(batch: Run, lead_us: u64) -> Result<Value> {
    if !matches!(lead_us, 1400 | 3400 | 6400)
        || batch.checkpoint.is_some()
        || batch.config.delay != 0
        || batch.config.gain
        || batch.config.legacy
    {
        return Err("unsupported temporal experiment".into());
    }
    let onset = COPY_US + lead_us;
    let mut e = Engine::new(batch.config)?;
    let start = e.inspect();
    let mut audit = vec![e.audit()?];
    let mut events = vec![];
    let mut previous_probe = false;
    for a in batch.actions {
        if a.growth.is_some() || a.lesion.is_some() || (a.probe && (a.learn || a.rest)) {
            return Err("invalid temporal event".into());
        }
        if previous_probe && !a.probe {
            audit.push(e.audit()?);
        }
        let p = a
            .input
            .map(|i| batch.stimuli.get(i).ok_or("missing stimulus"))
            .transpose()?;
        events.push(if a.probe {
            probe(&e, p, a.motor, onset)?
        } else {
            e.step_timed(p, a.motor, a.learn, a.rest, onset, FRAME_US)?
        });
        previous_probe = a.probe;
    }
    audit.push(e.audit()?);
    Ok(
        json!({"audit":audit,"initial":start,"end":e.inspect(),"sim_us":e.at,
              "lead_us":lead_us,"onset_us":onset,"frame_us":FRAME_US,"events":events}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn cuts_are_matched_and_probes_leave_no_trace() -> Result<()> {
        let e = Engine::new(super::super::tests::config())?;
        let initial = e.save()?;
        let mut pairs = 0;
        for m in 0..4 {
            let plan = cuts(&e, m)?;
            pairs += plan.paired.len();
            assert!(plan.paired.len() <= plan.all.len());
            assert_eq!(plan.paired.len(), plan.control.len());
            let net = e.sim.network();
            for (i, j) in plan.paired.iter().zip(plan.control) {
                let x = net.synapse(*i).unwrap();
                let y = net.synapse(j).unwrap();
                assert_eq!(x.post(), y.post());
                assert_eq!(x.delay_us(), y.delay_us());
                assert!(!plan.all.contains(&j));
                assert_eq!(
                    net.neuron(x.pre()).unwrap().polarity(),
                    net.neuron(y.pre()).unwrap().polarity()
                );
            }
            let result = probe(&e, None, Some(m), 4500)?;
            assert_eq!(
                result["spikes"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .filter(|s| s[0] == COPY_US)
                    .count(),
                8
            );
        }
        assert!(pairs > 0);
        assert_eq!(initial, e.save()?);
        Ok(())
    }
}
