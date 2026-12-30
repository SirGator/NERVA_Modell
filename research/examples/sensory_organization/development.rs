//! Offline local contact exchange at an empty queue, using the native development primitives.
//! Candidate sets and resources are drawn before the first lesson. Selection uses only the
//! inner spikes since the previous exchange. The effect and all probe data stay outside.
use crate::{
    Job, Result,
    engine::{Brain, weights},
    layout::{self, CONTACTS, Draw, EYE, INNER, K, Row, inhibitory},
};
use nerva::{
    core::{NeuronId, SynapseId},
    development::{DevelopmentPlan, FormationConfig, PlannedFormation, PlannedPruning},
};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Rule {
    /// Remove and re-form the same inputs to measure any effect of re-initializing contacts.
    Sham,
    Random,
    Coactive,
    Synchronous,
    Leading,
    /// Break alignment across cells but preserve each cell's firing times and count.
    Shuffled,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Development {
    pub rule: Rule,
    pub parts: Vec<usize>,
    /// Number of completed lessons. Exchanges precede any measurement at the same step.
    pub at: Vec<usize>,
    /// Each quartet uses four same-sign local contacts. No slot is ever replaced twice.
    pub quartets: usize,
}

#[derive(Debug)]
struct Quartet {
    slots: [usize; 4],
    order: [usize; 3],
}

// Three ways to pair four distinct targets. Every actual exchange changes all four sources.
const PAIRINGS: [[usize; 4]; 4] = [[0, 1, 2, 3], [1, 0, 3, 2], [2, 3, 0, 1], [3, 2, 1, 0]];

#[derive(Debug, Serialize)]
pub struct Decision {
    pub slots: [usize; 4],
    pub sources: [usize; 4],
    pub choice: usize,
    /// Number of simultaneous activations before and after the exchange, on the same past events.
    pub aligned: [usize; 2],
}

#[derive(Debug, Serialize)]
pub struct Exchange {
    pub step: usize,
    pub decisions: Vec<Decision>,
}

pub struct Schedule<'a> {
    job: &'a Job,
    config: &'a Development,
    groups: Vec<Vec<Quartet>>,
    selected: usize,
    events: Vec<[u16; INNER]>,
    shifts: [usize; INNER],
    pub log: Vec<Exchange>,
}

fn source(rows: &[Row], id: usize) -> usize {
    rows[id / K][id % K]
}

/// Reserve all alternative edges as well as the actual ones. Thus every assignment, even
/// at later developmental steps, remains feasible in every control arm.
fn reserve(
    rows: &[Row],
    part: usize,
    width: usize,
    local: usize,
    count: usize,
    seed: u64,
) -> Result<Vec<Quartet>> {
    let mut rng = Draw(seed ^ 0x1708_f62d_6a2c_3941 ^ (part as u64).wrapping_mul(0x9e37_79b9));
    let mut taken = vec![[false; K]; INNER];
    let mut reserved: Vec<BTreeSet<usize>> =
        rows.iter().map(|r| r.iter().copied().collect()).collect();
    let mut selected = Vec::new();
    for _ in 0..count * 200 {
        let mut slots = [0; 4];
        let mut size = 0;
        for _ in 0..300 {
            let t = part * width + rng.index(width);
            let j = rng.index(local);
            let s = rows[t][j];
            if taken[t][j]
                || slots[..size].iter().any(|&old| {
                    let u = old / K;
                    let x = source(rows, old);
                    u == t
                        || x == s
                        || u == s
                        || t == x
                        || inhibitory(s) != inhibitory(x)
                        || reserved[t].contains(&x)
                        || reserved[u].contains(&s)
                })
            {
                continue;
            }
            slots[size] = t * K + j;
            size += 1;
            if size == 4 {
                break;
            }
        }
        if size != 4 {
            continue;
        }
        for &id in &slots {
            taken[id / K][id % K] = true;
            for &other in &slots {
                reserved[id / K].insert(source(rows, other));
            }
        }
        let mut order = [1, 2, 3];
        rng.shuffle(&mut order);
        selected.push(Quartet { slots, order });
        if selected.len() == count {
            return Ok(selected);
        }
    }
    Err("insufficient disjoint local contacts for this development schedule".into())
}

impl<'a> Schedule<'a> {
    pub fn new(job: &'a Job, rows: &[Row]) -> Result<Option<Self>> {
        let Some(config) = job.development.as_ref() else {
            return Ok(None);
        };
        let width = job.layout.width()?;
        let local = K - job.layout.bridges;
        let count = config
            .quartets
            .checked_mul(config.at.len())
            .ok_or("too many exchanges")?;
        if config.parts.is_empty()
            || config.parts.windows(2).any(|p| p[0] >= p[1])
            || config.parts.iter().any(|&p| p >= job.layout.parts)
            || config.at.first().is_none_or(|&s| s == 0)
            || config.at.windows(2).any(|p| p[0] >= p[1])
            || config.at.last().is_some_and(|&s| s > job.lessons.len())
            || job.lessons.iter().any(|l| l.frozen)
            || job.layout.labels_only
            || job.layout.split_at != 0
            || count == 0
            || count > width * local / 8
            || width < 60
            || job.intervention.as_ref().is_some_and(|c| c.practice)
        {
            return Err("unsupported developmental budget, compartment or timing".into());
        }
        let mut groups: Vec<Vec<_>> = config.at.iter().map(|_| Vec::new()).collect();
        for &p in &config.parts {
            for (i, q) in reserve(rows, p, width, local, count, job.seed)?
                .into_iter()
                .enumerate()
            {
                groups[i / config.quartets].push(q);
            }
        }
        let mut rng = Draw(job.seed ^ 0xb2b7_9e12_37a3_128b);
        let shifts = std::array::from_fn(|_| rng.next() as usize);
        Ok(Some(Self {
            job,
            config,
            groups,
            selected: 0,
            events: vec![],
            shifts,
            log: vec![],
        }))
    }

    pub fn observe(&mut self, trace: &[(u16, u16)]) {
        if self.selected < self.groups.len() {
            let mut spikes = [0; INNER];
            for &(i, t) in trace {
                spikes[usize::from(i)] = t;
            }
            self.events.push(spikes);
        }
    }

    fn activity(&self, rule: Rule, s: usize, t: usize) -> usize {
        let n = self.events.len();
        let delta = if rule == Rule::Shuffled {
            self.shifts[s] % n
        } else {
            0
        };
        (0..n)
            .filter(|&i| {
                let x = self.events[(i + delta) % n][s];
                let y = self.events[i][t];
                x != 0
                    && y != 0
                    && match rule {
                        Rule::Coactive => true,
                        Rule::Leading => (360..=960).contains(&y.saturating_sub(x)),
                        _ => x.abs_diff(y) <= 200,
                    }
            })
            .count()
    }

    fn choose(&self, q: &Quartet, rows: &[Row]) -> Decision {
        let sources = q.slots.map(|id| source(rows, id));
        let total = |rule, code: usize| {
            q.slots
                .iter()
                .enumerate()
                .map(|(i, id)| self.activity(rule, sources[PAIRINGS[code][i]], id / K))
                .sum::<usize>()
        };
        let choice = match self.config.rule {
            Rule::Sham => 0,
            Rule::Random => q.order[0],
            // Keep the first random candidate on ties. Inactivity cannot force an ordering.
            rule => q
                .order
                .iter()
                .copied()
                .rev()
                .max_by_key(|&code| total(rule, code))
                .unwrap(),
        };
        Decision {
            slots: q.slots,
            sources,
            choice,
            aligned: [
                total(Rule::Synchronous, 0),
                total(Rule::Synchronous, choice),
            ],
        }
    }

    pub fn advance(&mut self, sim: &mut Brain, rows: &mut Vec<Row>, step: usize) -> Result<()> {
        if self.config.at.get(self.selected) != Some(&step) {
            return Ok(());
        }
        if sim.pending_event_count() != 0 || self.events.is_empty() {
            return Err("no completed development window".into());
        }
        let decisions: Vec<_> = self.groups[self.selected]
            .iter()
            .map(|q| self.choose(q, rows))
            .collect();
        let mut proposed = rows.clone();
        let mut edits = BTreeMap::new();
        for d in &decisions {
            for (i, &id) in d.slots.iter().enumerate() {
                let next = d.sources[PAIRINGS[d.choice][i]];
                if edits.insert(id, next).is_some() {
                    return Err("duplicate slot".into());
                }
                proposed[id / K][id % K] = next;
            }
        }
        layout::validate(&proposed, &self.job.layout)?;
        replace(sim, rows, &edits)?;
        *rows = proposed;
        self.log.push(Exchange { step, decisions });
        self.events.clear();
        self.selected += 1;
        Ok(())
    }
}

/// Work on a private fork. A failed operation cannot leave a half-pruned live graph.
/// Pauses exceed the pair window. The sham arm also measures re-initialization directly.
fn replace(sim: &mut Brain, rows: &[Row], edits: &BTreeMap<usize, usize>) -> Result<()> {
    let mut work = sim.diagnostic_fork()?;
    let before = weights(&work);
    let mut prune = DevelopmentPlan::default();
    let mut grow = DevelopmentPlan::default();
    let mut original = Vec::new();
    let mut fixed = Vec::new();
    for (&id, &next) in edits {
        let key = SynapseId(id as u64);
        let old = work.network().synapse(key).ok_or("missing local contact")?;
        let target = NeuronId((EYE + id / K) as u64);
        if old.pre() != NeuronId((EYE + source(rows, id)) as u64)
            || old.post() != target
            || !old.is_enabled()
            || old.delay_us() != 600
        {
            return Err("not an active local slot".into());
        }
        original.push((key, old.weight()));
        if !old.is_plastic() {
            fixed.push(key);
        }
        prune.prunings.push(PlannedPruning {
            synapse_id: key,
            target,
        });
        grow.formations.push(PlannedFormation {
            source: NeuronId((EYE + next) as u64),
            target,
            score: 0.,
        });
    }
    let rules = FormationConfig {
        drive_consumption: 0.,
        delay_us: 600,
        plastic: true,
        ..Default::default()
    };
    let first = original.first().ok_or("empty edit")?.0;
    prune.commit(&mut work, &rules, first)?;
    // The original graph has consecutive IDs. Re-form in ascending order in the exact holes.
    let created = grow.commit(&mut work, &rules, first)?;
    if created.len() != edits.len() || work.network().synapse_count() != CONTACTS {
        return Err("wrong synapse count after exchange".into());
    }
    work.set_synapse_weights(&original)?;
    if !fixed.is_empty() {
        work.set_synapses_plastic(&fixed, false)?;
    }
    for (record, (&id, &next)) in created.iter().zip(edits) {
        let key = SynapseId(id as u64);
        let old = sim.network().synapse(key).unwrap();
        let new = work
            .network()
            .synapse(key)
            .ok_or("missing re-formed synapse")?;
        if key != record.synapse_id
            || new.post() != old.post()
            || new.pre() != NeuronId((EYE + next) as u64)
            || new.delay_us() != old.delay_us()
            || new.is_plastic() != old.is_plastic()
            || !new.is_enabled()
        {
            return Err("wrong endpoint, delay or plasticity".into());
        }
    }
    if before != weights(&work) {
        return Err("target weights changed during exchange".into());
    }
    *sim = work;
    Ok(())
}
