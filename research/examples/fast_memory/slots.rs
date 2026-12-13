//! A second circuit with a fixed number of coincidence cells. Logical
//! sensory addresses are separate from the slow shared feature neurons.
//! A memory is represented by incoming synapses and one outgoing contact.
//! Empty slots have no live contacts. No hash-table recall by example id.
use super::{
    LIMIT, Neuron, Polarity, Readout, Result, Rule, SimTime, Snapshot, Synapse, SynapseId, Weight,
    cell, decide, id, validate,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

const KEYS: usize = 1 << 48;
const SLOTS: usize = KEYS + 256;
const MOTORS: usize = SLOTS + 2048;
const DETECTOR: usize = MOTORS + super::MAX_OUTPUTS;

#[derive(Clone, Copy, Debug, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
enum Policy {
    Frozen,
    Direct,
    Adaptive,
    Mean,
    Always,
    Selective,
    Fifo,
    Locked,
}

#[derive(Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    policy: Policy,
    capacity: usize,
    threshold: f32,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Trace {
    senders: Vec<usize>,
    receiver: usize,
    events: u32,
    last: u64,
}

#[derive(Deserialize, Serialize, Default)]
#[serde(deny_unknown_fields)]
struct Image {
    steps: u64,
    traces: Vec<Option<Trace>>,
}

type Cue = (Vec<usize>, Vec<usize>);
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Phase {
    lessons: Vec<(Cue, usize)>,
    probes: Vec<Cue>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Stream {
    state: Snapshot,
    plans: Vec<Plan>,
    phases: Vec<Phase>,
    #[serde(default)]
    prior: Option<Image>,
    #[serde(default)]
    exposures: Vec<u32>,
}

struct Path {
    incoming: Vec<Synapse>,
    outgoing: Synapse,
    events: u32,
    last: u64,
}

impl Path {
    fn connect(i: usize, key: &[usize], target: usize, events: u32, last: u64) -> Result<Self> {
        let post = SLOTS + i;
        let mut incoming = Vec::with_capacity(key.len());
        let base = i * 2049;
        let w = Weight::new(1.)?;
        for (u, &k) in key.iter().enumerate() {
            incoming.push(Synapse::new(
                SynapseId((base + u) as u64),
                id(k),
                id(post),
                w,
                10,
                false,
            )?);
        }
        let outgoing = Synapse::new(
            SynapseId((base + 2048) as u64),
            id(post),
            id(MOTORS + target),
            w,
            10,
            false,
        )?;
        Ok(Self {
            incoming,
            outgoing,
            events,
            last,
        })
    }
    fn receiver(&self) -> usize {
        (self.outgoing.post().0 as usize) - MOTORS
    }

    fn trace(&self) -> Trace {
        Trace {
            senders: self.incoming.iter().map(|s| s.pre().0 as usize).collect(),
            receiver: self.receiver(),
            events: self.events,
            last: self.last,
        }
    }

    fn excitation(&self, key: &[usize]) -> f32 {
        let mut sum = 0.;
        let mut j = 0;
        for syn in &self.incoming {
            let src = syn.pre().0 as usize;
            while j < key.len() && key[j] < src {
                j += 1;
            }
            if j == key.len() {
                break;
            }
            if key[j] == src {
                sum += f32::from(syn.signed_amplitude(Polarity::Excitatory));
            }
        }
        2. * sum / (key.len() + self.incoming.len()) as f32
    }
}

#[derive(Default, Serialize)]
struct Costs {
    needs: usize,
    created: usize,
    restored: usize,
    refused: usize,
    evicted: usize,
    changed: usize,
    reinforced: usize,
}

struct Slots {
    plan: Plan,
    cells: Vec<Neuron>,
    paths: Vec<Option<Path>>,
    discrepancy: Neuron,
    motors: Vec<Neuron>,
    steps: u64,
}

#[derive(Serialize)]
struct Recall {
    base: Option<usize>,
    choice: Option<usize>,
    fired: usize,
    exact: Option<usize>,
    signal: f32,
}

impl Slots {
    fn new(plan: Plan, m: usize, prior: Option<&Image>) -> Result<Self> {
        let n = plan.capacity;
        if n > 2048
            || !(0.5..=1.).contains(&plan.threshold)
            || match plan.policy {
                Policy::Direct | Policy::Adaptive | Policy::Mean => prior.is_some(),
                Policy::Frozen => n != 0,
                _ => n == 0,
            }
        {
            return Err("unsupported allocation policy".into());
        }
        let mut paths = (0..n).map(|_| None).collect::<Vec<_>>();
        let mut steps = 0;
        if let Some(snapshot) = prior {
            if snapshot.traces.len() != n || snapshot.steps > 1_000_000_000 {
                return Err("incompatible image".into());
            }
            steps = snapshot.steps;
            let mut keys = std::collections::BTreeSet::new();
            for (i, t) in snapshot.traces.iter().enumerate() {
                if let Some(t) = t {
                    validate(&t.senders, KEYS)?;
                    if !keys.insert(&t.senders)
                        || t.receiver >= m
                        || t.events == 0
                        || u64::from(t.events) > t.last
                        || t.last > steps
                    {
                        return Err("invalid or duplicate trace".into());
                    }
                    paths[i] = Some(Path::connect(i, &t.senders, t.receiver, t.events, t.last)?);
                }
            }
        }
        let cells = (0..n)
            .map(|j| cell(SLOTS + j, Polarity::Excitatory, plan.threshold))
            .collect::<Result<_>>()?;
        let motors = (0..m)
            .map(|j| cell(MOTORS + j, Polarity::Excitatory, 1.))
            .collect::<Result<_>>()?;
        Ok(Self {
            plan,
            cells,
            paths,
            discrepancy: cell(DETECTOR, Polarity::Excitatory, 1.5)?,
            motors,
            steps,
        })
    }

    fn image(&self) -> Image {
        Image {
            steps: self.steps,
            traces: self
                .paths
                .iter()
                .map(|v| v.as_ref().map(Path::trace))
                .collect(),
        }
    }

    fn recall(&mut self, clock: u64, key: &[usize], base: Option<usize>) -> Result<Recall> {
        validate(key, KEYS)?;
        let mut peak = 0.;
        let mut fired = 0;
        let mut exact = None;
        let mut winner = None;
        let mut ambiguous = false;
        for (j, p) in self.paths.iter().enumerate() {
            let Some(p) = p else { continue };
            let signal = p.excitation(key);
            let active = self.cells[j]
                .integrate_input(SimTime(clock + 20), signal)?
                .is_some();
            if active != (signal >= self.plan.threshold) {
                return Err("unexpected coincidence".into());
            }
            if active {
                fired += 1;
                if signal == 1. && exact.replace(j).is_some() {
                    return Err("overlapping full matches".into());
                }
                if signal > peak {
                    peak = signal;
                    winner = Some(p);
                    ambiguous = false;
                } else if signal == peak && winner.is_some_and(|x| x.receiver() != p.receiver()) {
                    ambiguous = true;
                }
            }
        }
        // External competition gates the most similar output connection.
        let choice = if let Some(p) = winner.filter(|_| !ambiguous) {
            let k = p.receiver();
            let drive = f32::from(p.outgoing.signed_amplitude(Polarity::Excitatory));
            if self.motors[k]
                .integrate_input(SimTime(clock + 30), drive)?
                .is_none()
            {
                return Err("missing fast output".into());
            }
            Some(k)
        } else {
            base
        };
        Ok(Recall {
            base,
            choice,
            fired,
            exact,
            signal: peak,
        })
    }

    fn write(
        &mut self,
        clock: u64,
        key: &[usize],
        target: usize,
        seen: &Recall,
        c: &mut Costs,
    ) -> Result<()> {
        if target >= self.motors.len() {
            return Err("invalid later teacher".into());
        }
        self.steps += 1;
        // A teaching pulse plus tonic drive. If the matching early
        // response was present, it contributes one inhibitory unit.
        let match_drive = if seen.base == Some(target) { 1. } else { 0. };
        let gate = self
            .discrepancy
            .integrate_input_with_components(
                SimTime(clock + 40),
                2. - match_drive,
                2. + match_drive,
                match_drive,
            )?
            .is_some();
        if gate != (seen.base != Some(target)) {
            return Err("conflict mismatch".into());
        }
        c.needs += usize::from(gate);
        if self.paths.is_empty() {
            return Ok(());
        }
        if !gate && self.plan.policy != Policy::Always {
            if let Some(j) = seen.exact {
                self.paths[j] = None;
                c.restored += 1;
            }
            return Ok(());
        }
        if let Some(j) = seen.exact {
            let p = self.paths[j].as_mut().ok_or("lost active slot")?;
            if p.receiver() == target {
                p.events += 1;
                p.last = self.steps;
                c.reinforced += 1;
            } else {
                self.paths[j] = Some(Path::connect(j, key, target, 1, self.steps)?);
                c.changed += 1;
            }
            return Ok(());
        }
        let free = self.paths.iter().position(Option::is_none);
        let slot = if let Some(i) = free {
            i
        } else if self.plan.policy == Policy::Locked {
            c.refused += 1;
            return Ok(());
        } else {
            c.evicted += 1;
            self.paths
                .iter()
                .enumerate()
                .filter_map(|(j, p)| {
                    p.as_ref().map(|p| {
                        (
                            if self.plan.policy == Policy::Fifo {
                                0
                            } else {
                                p.events
                            },
                            p.last,
                            j,
                        )
                    })
                })
                .min()
                .ok_or("empty pool")?
                .2
        };
        self.paths[slot] = Some(Path::connect(slot, key, target, 1, self.steps)?);
        c.created += 1;
        Ok(())
    }
}

fn adapt(
    net: &mut Readout,
    cue: &[usize],
    target: usize,
    v: &[f32],
    history: &mut [u32],
    uniform: bool,
) -> Result<()> {
    let local = |i: usize| (1. + history[i] as f32).sqrt().recip();
    let mean = cue.iter().map(|&i| local(i)).sum::<f32>() / (cue.len() as f32);
    net.scaled_correction(cue, target, Rule::Margin, v, |i| {
        if uniform { mean } else { local(i) }
    })?;
    for &i in cue {
        history[i] = history[i].checked_add(1).ok_or("exposure overflow")?;
    }
    Ok(())
}

fn trial(s: &Stream, plan: Plan) -> Result<Value> {
    let mut net = Readout::restore(&s.state)?;
    let mut history = s.exposures.clone();
    if matches!(plan.policy, Policy::Adaptive | Policy::Mean) && history.len() != net.inputs.len() {
        return Err("missing exposure history".into());
    }
    let mut slots = Slots::new(plan, s.state.outputs, s.prior.as_ref())?;
    let mut frames = Vec::new();
    for phase in &s.phases {
        let mut costs = Costs::default();
        let mut before = Vec::new();
        for ((cue, key), target) in &phase.lessons {
            let v = net.present(cue)?;
            let seen = slots.recall(net.clock, key, decide(&v))?;
            slots.write(net.clock, key, *target, &seen, &mut costs)?;
            if plan.policy == Policy::Direct {
                net.correct(cue, *target, Rule::Margin, &v)?;
            } else if matches!(plan.policy, Policy::Adaptive | Policy::Mean) {
                adapt(
                    &mut net,
                    cue,
                    *target,
                    &v,
                    &mut history,
                    plan.policy == Policy::Mean,
                )?;
            }
            before.push(seen);
        }
        let mut probes = Vec::new();
        for (cue, key) in &phase.probes {
            let v = net.present(cue)?;
            probes.push(slots.recall(net.clock, key, decide(&v))?);
        }
        let used = slots.paths.iter().flatten().count();
        frames.push(json!({"before":before,"probes":probes,"costs":costs,"used":used}));
    }
    Ok(json!({"frames":frames,"image":slots.image()}))
}

pub(super) fn run(s: Stream) -> Result<Value> {
    if s.plans.is_empty()
        || s.plans.len() > 64
        || s.phases.is_empty()
        || s.phases.len() > 128
        || s.phases
            .iter()
            .map(|p| p.lessons.len() + p.probes.len())
            .sum::<usize>()
            > LIMIT
        || (s.prior.is_some() && (s.plans.len() != 1 || s.plans[0].capacity == 0))
    {
        return Err("unsupported stream".into());
    }
    Ok(Value::Array(
        s.plans
            .iter()
            .map(|&plan| trial(&s, plan))
            .collect::<Result<_>>()?,
    ))
}

#[cfg(test)]
mod tests {
    use super::*;
    fn plan() -> Plan {
        Plan {
            capacity: 2,
            threshold: 1.,
            policy: Policy::Selective,
        }
    }
    fn teach(s: &mut Slots, key: &[usize], target: usize) -> Result<Costs> {
        let mut c = Costs::default();
        let clock = (s.steps + 1) * super::super::GAP;
        let seen = s.recall(clock, key, Some(0))?;
        s.write(clock, key, target, &seen, &mut c)?;
        Ok(c)
    }
    #[test]
    fn release_then_restore_exact_paths() -> Result<()> {
        let mut s = Slots::new(plan(), 3, None)?;
        assert_eq!(teach(&mut s, &[2], 0)?.created, 0);
        assert_eq!(teach(&mut s, &[2], 1)?.created, 1);
        assert_eq!(teach(&mut s, &[2], 2)?.changed, 1);
        let mut other = Slots::new(plan(), 3, Some(&s.image()))?;
        assert_eq!(other.recall(100000, &[2], None)?.choice, Some(2));
        assert_eq!(other.recall(150000, &[2, 3], None)?.choice, None);
        assert_eq!(teach(&mut s, &[2], 0)?.restored, 1);
        assert_eq!(s.recall(250000, &[2], Some(0))?.choice, Some(0));
        Ok(())
    }
    #[test]
    fn prefer_repeated_teaching_and_verify_snapshots() -> Result<()> {
        let mut s = Slots::new(plan(), 3, None)?;
        teach(&mut s, &[1], 1)?;
        assert_eq!(teach(&mut s, &[1], 1)?.reinforced, 1);
        teach(&mut s, &[2], 1)?;
        assert_eq!(teach(&mut s, &[3], 2)?.evicted, 1);
        assert_eq!(s.recall(250000, &[1], None)?.choice, Some(1));
        assert_eq!(s.recall(300000, &[2], None)?.choice, None);
        let mut bad = s.image();
        bad.traces[1].as_mut().unwrap().senders = vec![1];
        assert!(Slots::new(plan(), 3, Some(&bad)).is_err());
        assert!(s.recall(350000, &[KEYS], None).is_err());
        Ok(())
    }
    #[test]
    fn soft_conflict_falls_back_to_first_stage() -> Result<()> {
        let mut s = Slots::new(
            Plan {
                threshold: 0.8,
                ..plan()
            },
            3,
            None,
        )?;
        teach(&mut s, &[1, 2], 1)?;
        let r = s.recall(75000, &[1, 2, 3], Some(0))?;
        assert_eq!((r.choice, r.exact), (Some(1), None));
        teach(&mut s, &[2, 3], 2)?;
        let r = s.recall(150000, &[1, 2, 3], Some(0))?;
        assert_eq!((r.fired, r.choice, r.exact), (2, Some(0), None));
        Ok(())
    }
    #[test]
    fn history_redistributes_the_same_step() -> Result<()> {
        for uniform in [false, true] {
            let mut net = Readout::new(2, 2)?;
            let mut h = [0, 3];
            let v = net.present(&[0, 1])?;
            adapt(&mut net, &[0, 1], 1, &v, &mut h, uniform)?;
            assert_eq!(h, [1, 4]);
            assert_eq!(net.present(&[0, 1])?, [-0.375, 0.375]);
            assert_eq!(net.present(&[0])?[1], if uniform { 0.1875 } else { 0.25 });
        }
        Ok(())
    }
    #[test]
    fn primary_prediction_precedes_feedback() -> Result<()> {
        let q = (vec![0], vec![4]);
        let s = Stream {
            state: Snapshot {
                outputs: 2,
                rows: vec![vec![(0, 1.)]],
            },
            plans: vec![plan()],
            phases: vec![Phase {
                lessons: vec![(q.clone(), 1)],
                probes: vec![q],
            }],
            prior: None,
            exposures: vec![],
        };
        let r = run(s)?;
        assert_eq!(r[0]["frames"][0]["before"][0]["choice"], 0);
        assert_eq!(r[0]["frames"][0]["probes"][0]["choice"], 1);
        Ok(())
    }
}
