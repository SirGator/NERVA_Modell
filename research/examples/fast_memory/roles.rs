//! Context-dependent word roles. All three storage controls allocate identical
//! triplets of synapses. Teaching, retesting a previous context and resolving
//! a conflict are separate events. Probes carry no teacher information.
use super::{GAP, LIMIT, Neuron, Polarity, Result, SimTime, Synapse, SynapseId, Weight, cell, id};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

const WORDS: usize = 1 << 48;
const SLOTS: usize = WORDS + 128;
const OUTPUT: usize = SLOTS + 2048;
const ROLES: usize = 111;
const CONTEXTS: usize = 61;

#[derive(Clone, Copy, Debug, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
enum Policy {
    Shared,
    Separate,
    Recheck,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum Kind {
    Broad,
    Anchor,
    Pending,
    Branch,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Trace {
    word: usize,
    context: usize,
    role: usize,
    kind: Kind,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Image {
    steps: u64,
    traces: Vec<Option<Trace>>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Request {
    policy: Policy,
    capacity: usize,
    #[serde(default)]
    prior: Option<Image>,
    #[serde(default)]
    lessons: Vec<(usize, usize, usize)>,
    #[serde(default)]
    probes: Vec<(usize, usize)>,
}

struct Path {
    kind: Kind,
    left: Synapse,
    right: Synapse,
    relay: Synapse,
}

impl Path {
    fn new(index: usize, t: Trace) -> Result<Self> {
        if t.word >= WORDS || t.context >= CONTEXTS || t.role >= ROLES {
            return Err("invalid role contact".into());
        }
        let conn = |k: usize, pre, post, w| -> Result<Synapse> {
            Ok(Synapse::new(
                SynapseId((3 * index + k) as u64),
                id(pre),
                id(post),
                Weight::new(w)?,
                10,
                false,
            )?)
        };
        let target = SLOTS + index;
        Ok(Self {
            kind: t.kind,
            left: conn(
                0,
                t.word,
                target,
                if t.kind == Kind::Broad { 2. } else { 1. },
            )?,
            right: conn(1, WORDS + t.context, target, 1.)?,
            relay: conn(2, target, OUTPUT + t.role, 1.)?,
        })
    }
    fn trace(&self) -> Trace {
        Trace {
            word: self.left.pre().0 as usize,
            context: self.right.pre().0 as usize - WORDS,
            role: self.relay.post().0 as usize - OUTPUT,
            kind: self.kind,
        }
    }
    fn amplitude(s: &Synapse) -> f32 {
        f32::from(s.signed_amplitude(Polarity::Excitatory))
    }
}

#[derive(Default, Serialize)]
struct Cost {
    added: usize,
    refused: usize,
    revised: usize,
    questions: usize,
    released: usize,
    separated: usize,
    conflict: usize,
    peak: usize,
}

struct Bank {
    policy: Policy,
    clock: u64,
    steps: u64,
    paths: Vec<Option<Path>>,
    sites: Vec<Neuron>,
    motor: Vec<Neuron>,
    conflict: Neuron,
    cost: Cost,
}

impl Bank {
    fn new(policy: Policy, n: usize, prior: Option<Image>) -> Result<Self> {
        if !(1..=2048).contains(&n) {
            return Err("role capacity".into());
        }
        let img = prior.unwrap_or_else(|| Image {
            steps: 0,
            traces: vec![None; n],
        });
        if img.traces.len() != n || img.steps > 1_000_000_000 {
            return Err("role image dimensions".into());
        }
        let mut paths = Vec::with_capacity(n);
        for (i, t) in img.traces.into_iter().enumerate() {
            paths.push(t.map(|x| Path::new(i, x)).transpose()?);
        }
        let count = paths.iter().flatten().count();
        let b = Self {
            policy,
            paths,
            steps: img.steps,
            clock: 0,
            sites: (0..n)
                .map(|i| cell(SLOTS + i, Polarity::Excitatory, 1.5))
                .collect::<Result<_>>()?,
            motor: (0..ROLES)
                .map(|i| cell(OUTPUT + i, Polarity::Excitatory, 0.5))
                .collect::<Result<_>>()?,
            conflict: cell(OUTPUT + ROLES, Polarity::Excitatory, 1.5)?,
            cost: Cost {
                peak: count,
                ..Cost::default()
            },
        };
        b.validate()?;
        Ok(b)
    }
    fn validate(&self) -> Result<()> {
        let mut groups = BTreeMap::<usize, Vec<Trace>>::new();
        let mut seen = BTreeSet::new();
        for p in self.paths.iter().flatten() {
            let t = p.trace();
            if !seen.insert((t.word, t.context)) {
                return Err("duplicate role address".into());
            }
            groups.entry(t.word).or_default().push(t);
        }
        for g in groups.values() {
            let single = g.len() == 1 && g[0].kind == Kind::Broad;
            let branches = g.iter().all(|t| t.kind == Kind::Branch);
            let question = g.len() == 2
                && g[0].role != g[1].role
                && g.iter().any(|t| t.kind == Kind::Anchor)
                && g.iter().any(|t| t.kind == Kind::Pending);
            let ok = match self.policy {
                Policy::Shared => single,
                Policy::Separate => branches,
                Policy::Recheck => single || question || (branches && g.len() >= 2),
            };
            if !ok {
                return Err("inconsistent role group".into());
            }
        }
        Ok(())
    }
    fn image(&self) -> Image {
        Image {
            steps: self.steps,
            traces: self
                .paths
                .iter()
                .map(|p| p.as_ref().map(Path::trace))
                .collect(),
        }
    }
    fn put(&mut self, i: usize, t: Trace) -> Result<()> {
        self.paths[i] = Some(Path::new(i, t)?);
        Ok(())
    }
    fn recruit(&mut self, t: Trace) -> Result<bool> {
        if let Some(i) = self.paths.iter().position(Option::is_none) {
            self.put(i, t)?;
            self.cost.added += 1;
            self.cost.peak = self.cost.peak.max(self.paths.iter().flatten().count());
            Ok(true)
        } else {
            self.cost.refused += 1;
            Ok(false)
        }
    }

    fn fire(&mut self, w: usize, c: usize) -> Result<Option<usize>> {
        if w >= WORDS || c >= CONTEXTS {
            return Err("invalid role input".into());
        }
        self.clock += GAP;
        let mut choice = None;
        for (i, path) in self.paths.iter().enumerate() {
            let Some(p) = path else { continue };
            if p.left.pre() != id(w) {
                continue;
            }
            let drive = Path::amplitude(&p.left)
                + if p.right.pre() == id(WORDS + c) {
                    Path::amplitude(&p.right)
                } else {
                    0.
                };
            let fired = self.sites[i]
                .integrate_input(SimTime(self.clock + 10), drive)?
                .is_some();
            if fired != (drive >= 1.5) {
                return Err("role threshold".into());
            }
            // Suppress the unresolved anchor until another observation of it.
            if fired && p.kind != Kind::Anchor {
                let target = p.trace().role;
                if choice.replace(target).is_some() {
                    return Err("competing role winners".into());
                }
                if self.motor[target]
                    .integrate_input(SimTime(self.clock + 20), Path::amplitude(&p.relay))?
                    .is_none()
                {
                    return Err("missing role spike".into());
                }
            }
        }
        Ok(choice)
    }

    fn teach(&mut self, w: usize, c: usize, y: usize) -> Result<Option<usize>> {
        let early = self.fire(w, c)?;
        if y >= ROLES {
            return Err("invalid role target".into());
        }
        let hit = f32::from(early == Some(y));
        let drive = f32::from(early.is_some()) + 1.;
        let change = self
            .conflict
            .integrate_input_with_components(SimTime(self.clock + 30), drive - hit, drive, hit)?
            .is_some();
        if change != early.is_some_and(|x| x != y) {
            return Err("conflict mismatch".into());
        }
        self.cost.conflict += usize::from(change);
        self.steps += 1;
        let group: Vec<_> = self
            .paths
            .iter()
            .enumerate()
            .filter_map(|(i, p)| {
                let t = p.as_ref()?.trace();
                (t.word == w).then_some((i, t))
            })
            .collect();
        let fresh = |kind| Trace {
            word: w,
            context: c,
            role: y,
            kind,
        };
        if group.is_empty() {
            self.recruit(fresh(if self.policy == Policy::Separate {
                Kind::Branch
            } else {
                Kind::Broad
            }))?;
        } else if group[0].1.kind == Kind::Broad {
            let (i, a) = group[0];
            if change {
                if a.context == c || self.policy == Policy::Shared {
                    self.put(i, fresh(Kind::Broad))?;
                    self.cost.revised += 1;
                } else if self.recruit(fresh(Kind::Pending))? {
                    self.put(
                        i,
                        Trace {
                            kind: Kind::Anchor,
                            ..a
                        },
                    )?;
                    self.cost.questions += 1;
                }
            }
        } else if group[0].1.kind == Kind::Branch {
            if let Some(&(i, _)) = group.iter().find(|(_, t)| t.context == c) {
                if change {
                    self.put(i, fresh(Kind::Branch))?;
                    self.cost.revised += 1;
                }
            } else {
                self.recruit(fresh(Kind::Branch))?;
            }
        } else {
            let &(i, a) = group
                .iter()
                .find(|(_, t)| t.kind == Kind::Anchor)
                .ok_or("no anchor")?;
            let &(j, b) = group
                .iter()
                .find(|(_, t)| t.kind == Kind::Pending)
                .ok_or("no proposal")?;
            if c == a.context {
                if y == b.role {
                    self.put(i, fresh(Kind::Broad))?;
                    self.paths[j] = None;
                    self.cost.released += 1;
                    self.cost.revised += 1;
                } else {
                    self.put(i, fresh(Kind::Branch))?;
                    self.put(
                        j,
                        Trace {
                            kind: Kind::Branch,
                            ..b
                        },
                    )?;
                    self.cost.separated += 1;
                    self.cost.revised += usize::from(y != a.role);
                }
            } else if c == b.context {
                if y == a.role {
                    self.put(
                        i,
                        Trace {
                            kind: Kind::Broad,
                            ..a
                        },
                    )?;
                    self.paths[j] = None;
                    self.cost.released += 1;
                } else if change {
                    self.put(j, fresh(Kind::Pending))?;
                    self.cost.revised += 1;
                }
            } else {
                self.cost.refused += 1;
            }
        }
        Ok(early)
    }
}

pub(super) fn run(r: Request) -> Result<Value> {
    if r.lessons.len() + r.probes.len() > LIMIT {
        return Err("role stream too long".into());
    }
    let mut b = Bank::new(r.policy, r.capacity, r.prior)?;
    let mut before = Vec::new();
    for (w, c, y) in r.lessons {
        before.push(b.teach(w, c, y)?);
    }
    b.validate()?;
    let choices = r
        .probes
        .into_iter()
        .map(|(w, c)| b.fire(w, c))
        .collect::<Result<Vec<_>>>()?;
    let used = b.paths.iter().flatten().count();
    Ok(json!({"before":before,"choices":choices,"used":used,"costs":b.cost,"image":b.image()}))
}

#[cfg(test)]
mod tests {
    use super::*;
    fn trial(v: Value) -> Result<Value> {
        run(serde_json::from_value(v)?)
    }

    #[test]
    fn same_observation_until_old_context_returns() -> Result<()> {
        let initial = trial(
            json!({"policy":"recheck","capacity":2,"lessons":[[7,1,3],[7,2,4]],"probes":[[7,1],[7,2],[7,3]]}),
        )?;
        assert_eq!(initial["choices"], json!([null, 4, null]));
        let go = |c, y| {
            trial(
                json!({"policy":"recheck","capacity":2,"prior":initial["image"],"lessons":[[7,c,y]],"probes":[[7,1],[7,2],[7,3]]}),
            )
        };
        let keep = go(1, 3)?;
        let change = go(1, 4)?;
        assert_eq!(keep["before"], change["before"]);
        assert_eq!(keep["choices"], json!([3, 4, null]));
        assert_eq!(keep["used"], 2);
        assert_eq!(change["choices"], json!([4, 4, 4]));
        assert_eq!(change["used"], 1);
        assert_eq!(go(2, 4)?["choices"], initial["choices"]);
        assert_eq!(go(2, 3)?["choices"], json!([3, 3, 3]));
        assert_eq!(go(3, 5)?["costs"]["refused"], 1);
        Ok(())
    }
    #[test]
    fn bound_prevents_loss_and_direct_correction_is_local() -> Result<()> {
        let r = trial(
            json!({"policy":"recheck","capacity":2,"lessons":[[7,1,3],[8,1,2],[7,2,4],[8,1,5]],
         "probes":[[7,1],[8,1],[9,1]]}),
        )?;
        assert_eq!(r["choices"], json!([3, 5, null]));
        assert_eq!(r["costs"]["refused"], 1);
        assert_eq!(r["costs"]["peak"], 2);
        Ok(())
    }
    #[test]
    fn switched_branch_no_crosstalk_after_reload() -> Result<()> {
        let a =
            trial(json!({"policy":"recheck","capacity":3,"lessons":[[11,0,1],[11,1,2],[11,0,1]]}))?;
        let b = trial(
            json!({"policy":"recheck","capacity":3,"prior":a["image"],"lessons":[[11,0,4],[11,2,9]],
         "probes":[[11,0],[11,1],[11,2],[11,3],[22,2]]}),
        )?;
        assert_eq!(b["choices"], json!([4, 2, 9, null, null]));
        let c = trial(
            json!({"policy":"recheck","capacity":3,"prior":b["image"],"probes":[[11,2],[11,1],[11,0]]}),
        )?;
        assert_eq!(b["image"], c["image"]);
        assert_eq!(c["choices"], json!([9, 2, 4]));
        Ok(())
    }
    #[test]
    fn bad_contacts_are_rejected() {
        let t = json!({"word":1,"context":2,"role":1,"kind":"pending"});
        for traces in [json!([t, t]), json!([null, t]), json!([null])] {
            assert!(
                trial(json!({"policy":"recheck","capacity":2,"prior":{"steps":2,"traces":traces}}))
                    .is_err()
            );
        }
        assert!(trial(json!({"policy":"shared","capacity":1,"lessons":[[0,0,111]]})).is_err());
        assert!(trial(json!({"policy":"recheck","capacity":1,"probes":[[0,61]]})).is_err());
    }
}
