//! Only incident weights, previous spike times and local quotas enter development.
use super::*;
use nerva::framework::budget::{BudgetSide, ContactBudget};
use nerva::runtime::GeometryUpdate;
use std::collections::BTreeSet;

#[derive(Default)]
pub(super) struct Report {
    pub growth: usize,
    pub stable: usize,
    pub limited: usize,
    pub restored: usize,
}

#[derive(Serialize, Deserialize)]
pub(super) struct Development {
    outgoing: Vec<(NeuronId, ContactBudget)>,
    incoming: Vec<(NeuronId, ContactBudget)>,
    // Dense bookkeeping for possible contacts in this small reference graph.
    pair: Vec<u8>,
    capacity: Vec<u8>,
    slow: Vec<f32>,
}

impl Development {
    pub fn init(s: &Tissue) -> Result<Self> {
        let mut pair = vec![0; BODY * BODY];
        let mut outgoing = vec![];
        let mut incoming = vec![];
        let net = s.network();
        for e in net.synapses() {
            if e.pre().0 < BODY as u64 && e.post().0 < BODY as u64 {
                pair[e.pre().0 as usize * BODY + e.post().0 as usize] = u8::MAX;
            }
        }
        let limit = |ids: &[SynapseId], factor: f64| -> Result<ContactBudget> {
            let mut maximum = 0.;
            for &id in ids {
                let edge = net.synapse(id).ok_or("lost edge")?;
                maximum +=
                    f64::from(edge.weight().get()) * if edge.is_plastic() { factor } else { 1. };
            }
            Ok(ContactBudget {
                maximum,
                reserve: Weight::new(0.)?,
            })
        };
        for j in 0..BODY {
            let owner = nid(j);
            // Smoothly vary the available amount, without routing by region.
            let field = (j / 16) as f64 / 15.;
            outgoing.push((
                owner,
                limit(net.outgoing_synapse_ids(owner), 1.5 + 0.30 * field)?,
            ));
            incoming.push((
                owner,
                limit(net.incoming_synapse_ids(owner), 1.10 + 0.30 * field)?,
            ));
        }
        Ok(Self {
            pair,
            capacity: vec![2; BODY],
            slow: vec![0.; net.synapse_count()],
            outgoing,
            incoming,
        })
    }

    pub fn validate(&self, s: &Tissue) -> Result<()> {
        if self.pair.len() != BODY * BODY
            || self.capacity.len() != BODY
            || self.slow.len() != s.network().synapse_count()
            || self
                .slow
                .iter()
                .any(|w| !w.is_finite() || !(0. ..=1.).contains(w))
            || self.capacity.iter().any(|c| *c > 2)
            || self.slow.len()
                != COPY * 64
                    + OUTPUTS * 16
                    + self.capacity.iter().map(|&v| 2 - v as usize).sum::<usize>()
        {
            return Err("invalid developmental state".into());
        }
        for limits in [&self.incoming, &self.outgoing] {
            if limits.len() != BODY
                || !limits
                    .iter()
                    .enumerate()
                    .all(|(i, (id, b))| *id == nid(i) && b.maximum.is_finite() && b.maximum >= 0.)
            {
                return Err("invalid budgets".into());
            }
        }
        if !s
            .network()
            .synapses()
            .enumerate()
            .all(|(i, e)| e.id().0 == i as u64)
        {
            return Err("non-contiguous ids".into());
        }
        Ok(())
    }

    fn coactivity(&mut self, s: &Tissue, spikes: &[(u64, usize)]) {
        // Count each directed pre/post opportunity at most once per 100 ms.
        let mut used = BTreeSet::new();
        for (i, &(t, post)) in spikes.iter().enumerate() {
            if post >= BODY || self.capacity[post] == 0 {
                continue;
            }
            for &(u, pre) in spikes[..i].iter().rev() {
                if t - u > 2100 {
                    break;
                }
                if t - u <= 1000 || pre >= BODY || post == pre {
                    continue;
                }
                let ix = pre * BODY + post;
                if self.pair[ix] >= 4
                    || s.network().neuron(nid(pre)).unwrap().polarity() != Polarity::Excitatory
                {
                    continue;
                }
                if used.insert(ix) {
                    self.pair[ix] += 1;
                }
            }
        }
    }

    fn grow(&mut self, s: &mut Tissue, report: &mut Report) -> Result<()> {
        let mut update = GeometryUpdate::default();
        for post in 0..BODY {
            if self.capacity[post] == 0 {
                continue;
            }
            let Some(pre) = (0..BODY).find(|&pre| self.pair[pre * BODY + post] == 4) else {
                continue;
            };
            update.synapses.push(Synapse::new(
                SynapseId(self.slow.len() as u64),
                nid(pre),
                nid(post),
                Weight::new(0.033)?,
                1000,
                true,
            )?);
            self.pair[pre * BODY + post] = u8::MAX;
            self.slow.push(0.);
            self.capacity[post] -= 1;
        }
        report.growth = update.synapses.len();
        if report.growth > 0 {
            s.apply_geometry(s.current_time(), update)?;
        }
        Ok(())
    }

    fn consolidate(&mut self, s: &mut Tissue, r: &mut Report) -> Result<()> {
        let mut updates = vec![];
        for e in s.network().synapses().filter(|e| e.is_plastic()) {
            let w = e.weight().get();
            let slow = &mut self.slow[e.id().0 as usize];
            // Sustained magnitude can include an already strong spatial contact.
            *slow += 0.125 * (w - *slow);
            if *slow >= 0.30 {
                r.stable += 1;
                if *slow > w + 0.001 {
                    updates.push((e.id(), Weight::new(w + 0.25 * (*slow - w))?));
                }
            }
        }
        r.restored = updates.len();
        if !updates.is_empty() {
            s.set_synapse_weights(&updates)?;
        }
        Ok(())
    }

    pub fn advance(
        &mut self,
        s: &mut Tissue,
        spikes: &[(u64, usize)],
        step: u64,
        arm: Arm,
    ) -> Result<Report> {
        let mut r = Report::default();
        if arm != Arm::Static {
            self.coactivity(s, spikes);
            if step.is_multiple_of(10) {
                self.grow(s, &mut r)?;
                self.consolidate(s, &mut r)?;
            }
        }
        if arm != Arm::Uncapped && step.is_multiple_of(2) {
            for (side, bounds) in [
                (BudgetSide::Outgoing, &self.outgoing),
                (BudgetSide::Incoming, &self.incoming),
            ] {
                r.limited += side.apply(s, bounds)?.limited;
            }
        }
        Ok(r)
    }
}
