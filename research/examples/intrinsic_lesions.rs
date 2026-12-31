//! Frozen paired probes. Read checkpoints and recorded inputs only.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::core::{NeuronId, Polarity, SynapseId};
use nerva::runtime::ObservationEvent;
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{Model, WINDOW_US};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;
use std::io;
use std::path::PathBuf;

const N: usize = 6;
const T: usize = 32;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    c: PathBuf,
    e: PathBuf,
    seed: u64,
    offset: u64,
    inhibition: Option<f32>,
    inputs: Vec<protocol::Input>,
}

fn read_model(path: &PathBuf, plan: &Plan) -> Result<Model> {
    let mut m = Model::load_checkpoint(path)?;
    if m.config().seed != plan.seed
        || m.next_observation_us() != plan.offset * WINDOW_US + 1
        || m.config().development
        || m.diagnostic_learning_rule().is_enabled()
        || !m.visual_exposure_enabled()
        || !m.desktop_direction_regulation_enabled()
        || m.config().keyboard.keys().len() != 105
        || m.processing_ids().iter().map(|n| n.0).ne(256..512)
    {
        return Err("unexpected branch, geometry or clock".into());
    }
    m.freeze()?;
    Ok(m)
}

#[derive(Clone, Copy, Debug)]
struct Edge {
    id: SynapseId,
    source: u64,
    target: u64,
    c: f32,
    e: f32,
    inh: bool,
    activity: usize,
}

impl Edge {
    fn delta(&self) -> f64 {
        f64::from(self.e) - f64::from(self.c)
    }

    fn details(&self) -> Value {
        json!({"id":self.id.0,"source":self.source,"target":self.target,
            "c":self.c,"e":self.e,"change":self.delta(),"source_c":self.activity})
    }

    fn match_cost(&self, x: &Self) -> f64 {
        let w = (f64::from(self.c) - f64::from(x.c)) / 0.05;
        let a = self.activity.abs_diff(x.activity) as f64 / 20.;
        w * w + a * a
    }
}

fn inventory(c: &Model, e: &Model, counts: &[usize]) -> Result<Vec<Edge>> {
    let mut result = vec![];
    if c.network().synapse_count() != e.network().synapse_count() {
        return Err("different inventories".into());
    }
    for a in c.network().synapses() {
        let b = e.network().synapse(a.id()).ok_or("missing contact")?;
        let pol = |m: &Model, n: NeuronId| m.network().neuron(n).map(|p| p.polarity());
        if a.pre() != b.pre()
            || a.post() != b.post()
            || a.delay_us() != b.delay_us()
            || a.is_enabled() != b.is_enabled()
            || a.is_plastic() != b.is_plastic()
            || pol(c, a.pre()) != pol(e, b.pre())
        {
            return Err("non-homologous contact".into());
        }
        let (source, target) = (a.pre().0, a.post().0);
        if a.is_enabled()
            && a.is_plastic()
            && (256..512).contains(&source)
            && (256..512).contains(&target)
        {
            result.push(Edge {
                id: a.id(),
                source,
                target,
                c: a.weight().get(),
                e: b.weight().get(),
                inh: pol(c, a.pre()).ok_or("absent neuron")? == Polarity::Inhibitory,
                activity: counts[source as usize - 256],
            });
        }
    }
    Ok(result)
}

// Direction of change, extreme edges and controls in matched order.
type MatchedTail = (bool, Vec<Edge>, Vec<Edge>);

// Define both tails before matching. Controls come from the lower half
// of absolute movement of the same sign of transmission, without replacement.
fn select(edges: &[Edge], inh: bool) -> Result<Vec<MatchedTail>> {
    let mut pool: Vec<_> = edges.iter().copied().filter(|x| x.inh == inh).collect();
    pool.sort_by(|x, y| {
        x.delta()
            .abs()
            .total_cmp(&y.delta().abs())
            .then(x.id.0.cmp(&y.id.0))
    });
    let mut available = pool[..pool.len() / 2].to_vec();
    let mut groups = Vec::new();
    for up in [true, false] {
        let mut tail: Vec<_> = pool
            .iter()
            .copied()
            .filter(|x| if up { x.delta() > 0. } else { x.delta() < 0. })
            .collect();
        tail.sort_by(|x, y| {
            y.delta()
                .abs()
                .total_cmp(&x.delta().abs())
                .then(x.id.0.cmp(&y.id.0))
        });
        tail.truncate(N);
        available.retain(|a| !tail.iter().any(|b| a.id == b.id));
        groups.push((up, tail, vec![]));
    }
    for (_, tail, matched) in &mut groups {
        for x in tail {
            let (i, _) = available
                .iter()
                .enumerate()
                .min_by(|(_, a), (_, b)| {
                    x.match_cost(a)
                        .total_cmp(&x.match_cost(b))
                        .then(a.id.0.cmp(&b.id.0))
                })
                .ok_or("insufficient control edges")?;
            matched.push(available.remove(i));
        }
    }
    Ok(groups)
}

#[derive(Default, PartialEq)]
struct Response {
    core: Vec<Vec<usize>>,
    motor: Vec<Vec<usize>>,
    keys: Vec<Vec<u32>>,
}

fn totals(rows: &[Vec<usize>]) -> Vec<usize> {
    let mut result = vec![0; rows[0].len()];
    for row in rows {
        for (total, val) in result.iter_mut().zip(row) {
            *total += val;
        }
    }
    result
}

fn summary(x: &Response) -> Value {
    json!({"core":totals(&x.core).iter().sum::<usize>(),"motor":totals(&x.motor).iter().sum::<usize>()})
}

fn distance(a: &Response, b: &Response) -> Value {
    let measure = |x: &[Vec<usize>], y: &[Vec<usize>]| {
        let mut touched = BTreeSet::new();
        let mut l1 = 0;
        let mut net = 0i64;
        let mut windows = 0;
        let mut first = 0;
        for (t, (u, v)) in x.iter().zip(y).enumerate() {
            windows += usize::from(u != v);
            for (i, (a, b)) in u.iter().zip(v).enumerate() {
                if a != b {
                    touched.insert(i);
                    l1 += a.abs_diff(*b);
                    net += *b as i64 - *a as i64;
                    if t == 0 {
                        first += a.abs_diff(*b);
                    }
                }
            }
        }
        json!({"l1":l1,"net":net,"cells":touched.len(),"windows":windows,"first":first})
    };
    json!({"core":measure(&a.core,&b.core),"motor":measure(&a.motor,&b.motor),
        "key_windows":a.keys.iter().zip(&b.keys).filter(|(x,y)|x!=y).count()})
}

struct Panel<'a> {
    plan: &'a Plan,
    frames: Vec<Frame>,
    external: Vec<Vec<(u64, u64, u32)>>,
}

struct Frozen {
    history: Vec<Model>,
    baseline: Response,
}

impl Panel<'_> {
    fn run(
        &mut self,
        mut m: Model,
        mut history: Option<&mut Vec<Model>>,
        starts: Option<&[Model]>,
        blocked: &[SynapseId],
        old: &[Edge],
    ) -> Result<(Response, usize)> {
        let mut response = Response::default();
        let mut cancelled = 0;
        for (t, (input, frame)) in self.plan.inputs.iter().zip(&self.frames).enumerate() {
            if let Some(h) = history.as_mut() {
                h.push(m.diagnostic_fork()?);
            }
            if t == 0 || starts.is_some() {
                if t > 0 {
                    m = starts.ok_or("missing history")?[t].diagnostic_fork()?;
                }
                if !blocked.is_empty() {
                    cancelled += m.diagnostic_block_synapses(blocked)?;
                }
                for x in old {
                    m.diagnostic_synapse_weight(x.id, x.c)?;
                }
            }
            input.apply_feedback(&mut m, self.plan.inhibition)?;
            let mut observed = vec![];
            let mut leak = false;
            let step = m.step_observed(frame, WINDOW_US, |event| match event {
                ObservationEvent::ExternalInput {
                    time,
                    target,
                    amplitude,
                } => observed.push((time.0, target.0, amplitude.to_bits())),
                ObservationEvent::SynapticArrival { synapse_id, .. }
                    if blocked.contains(synapse_id) =>
                {
                    leak = true
                }
                _ => {}
            })?;
            if self.external.len() == t {
                self.external.push(observed);
            } else if self.external[t] != observed {
                return Err("different external events".into());
            }
            if leak
                || step.weight_changes != 0
                || step.homeostasis_changes != 0
                || !step.pruned.is_empty()
                || !step.formed.is_empty()
                || step.end_us != (self.plan.offset + t as u64 + 1) * WINDOW_US
            {
                return Err("failed block, freeze or clock".into());
            }
            response.core.push(step.core_counts);
            response.motor.push(
                m.config()
                    .keyboard
                    .keys()
                    .iter()
                    .map(|k| step.motor_counts[k.channel() as usize])
                    .collect(),
            );
            response.keys.push(
                m.desktop_keys()
                    .iter()
                    .map(|k| k.channel() as u32)
                    .collect(),
            );
        }
        Ok((response, cancelled))
    }

    fn baseline(&mut self, m: &Model) -> Result<Frozen> {
        let mut history = vec![];
        let (result, _) = self.run(m.diagnostic_fork()?, Some(&mut history), None, &[], &[])?;
        let mut sham = m.diagnostic_fork()?;
        if sham.diagnostic_block_synapses(&[])? != 0
            || !m.same_replay_state(&sham)
            || self.run(sham, None, None, &[], &[])?.0 != result
        {
            return Err("sham diverged".into());
        }
        Ok(Frozen {
            history,
            baseline: result,
        })
    }

    fn cut(&mut self, c: &Frozen, e: &Frozen, group: &[Edge]) -> Result<Value> {
        let ids: Vec<_> = group.iter().map(|x| x.id).collect();
        let mut trial = json!({});
        for (windowed, label) in [(false, "persistent"), (true, "local")] {
            let mut probe = |m: &Frozen, block: bool| {
                self.run(
                    m.history[0].diagnostic_fork()?,
                    None,
                    windowed.then_some(m.history.as_slice()),
                    if block { &ids } else { &[] },
                    if block { &[] } else { group },
                )
            };
            let (bc, nc) = probe(c, true)?;
            let (be, ne) = probe(e, true)?;
            // Change just the selected weights, leaving E's pre-existing queue intact.
            let (old, _) = probe(e, false)?;
            trial[label] = json!({"cancelled":[nc,ne],"c":distance(&c.baseline,&bc),"e":distance(&e.baseline,&be),
              "old":distance(&old,&be),"restore":distance(&e.baseline,&old)});
        }
        Ok(trial)
    }
}

fn main() -> Result<()> {
    let plan: Plan = serde_json::from_reader(io::stdin().lock())?;
    if plan.inputs.len() != T {
        return Err("wrong panel length".into());
    }
    let c = read_model(&plan.c, &plan)?;
    let e = read_model(&plan.e, &plan)?;
    let mut panel = Panel {
        plan: &plan,
        frames: plan
            .inputs
            .iter()
            .map(|x| Frame::read_ppm(&x.frame))
            .collect::<Result<_>>()?,
        external: vec![],
    };
    let rc = panel.baseline(&c)?;
    let re = panel.baseline(&e)?;
    let edges = inventory(&c, &e, &totals(&rc.baseline.core))?;
    let mut groups = vec![];
    for inh in [false, true] {
        for (up, tail, matched) in select(&edges, inh)? {
            let mut row = json!({"inh":inh,"up":up,"n":tail.len()});
            if !tail.is_empty() {
                for (name, selected) in [("tail", tail), ("matched", matched)] {
                    let mut singles = vec![];
                    for edge in &selected {
                        let trial = panel.cut(&rc, &re, std::slice::from_ref(edge))?;
                        singles.push(json!({"edge":edge.details(),"trial":trial}));
                    }
                    row[name] = json!({"singles":singles,"joint":panel.cut(&rc,&re,&selected)?});
                }
            }
            groups.push(row);
        }
    }
    let counts = |inh: bool| edges.iter().filter(|x| x.inh == inh).count();
    let directions = |inh: bool| {
        let mut values = [0usize; 3];
        for x in edges.iter().filter(|x| x.inh == inh) {
            values[if x.delta() < 0. {
                0
            } else if x.delta() > 0. {
                2
            } else {
                1
            }] += 1;
        }
        values
    };
    let output = json!({"direction":[directions(false),directions(true)],"framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),"n_core":[counts(false),counts(true)],
        "groups":groups,"baseline":{"c":summary(&rc.baseline),"e":summary(&re.baseline)},"windows":T});
    serde_json::to_writer(io::stdout().lock(), &output)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn both_tails_exclude_zero_and_controls_are_unique() -> Result<()> {
        let edges = (0..100)
            .map(|i| Edge {
                id: SynapseId(i),
                source: 256 + i,
                target: 256,
                c: 1.,
                e: if i < 40 { 1. } else { i as f32 / 64. },
                activity: i as usize,
                inh: i >= 96,
            })
            .collect::<Vec<_>>();
        let groups = select(&edges, false)?;
        let mut seen = BTreeSet::new();
        for (up, tail, matched) in groups {
            assert_eq!(tail.len(), N);
            assert_eq!(matched.len(), N);
            assert_eq!(tail[0].id.0, if up { 95 } else { 40 });
            for a in tail {
                assert!(seen.insert(a.id.0));
                assert_eq!(a.delta() > 0., up);
                assert!(!a.inh && a.delta() != 0.);
            }
            for b in matched {
                assert!(seen.insert(b.id.0));
                assert!(!b.inh && b.delta().abs() <= 4. / 64.);
            }
        }
        Ok(())
    }

    #[test]
    fn redistributed_activity_counts_even_without_net_change() {
        let a = Response {
            core: vec![vec![2, 0], vec![0, 2]],
            motor: vec![vec![0], vec![0]],
            keys: vec![vec![], vec![]],
        };
        let b = Response {
            core: vec![vec![0, 2], vec![1, 1]],
            motor: vec![vec![0], vec![1]],
            keys: vec![vec![], vec![3]],
        };
        let d = distance(&a, &b);
        assert_eq!(
            d["core"],
            json!({"l1":6,"net":0,"windows":2,"first":4,"cells":2})
        );
        assert_eq!(d["motor"]["windows"], 1);
        assert_eq!(d["motor"]["net"], 1);
        assert_eq!(d["key_windows"], 1);
    }
}
