//! Bounded temporal association of successive views in one receptive field.

use serde::{Deserialize, Serialize};

const MAX_VIEWS: usize = 16;
const CONFIRMATIONS: u8 = 2;

fn is_zero<T: Default + PartialEq>(value: &T) -> bool {
    *value == T::default()
}

#[derive(Serialize, Deserialize)]
struct FieldSample {
    view: Vec<u64>,
    direct: u64,
    #[serde(default, skip_serializing_if = "is_zero")]
    recalled: u64,
}

#[derive(Serialize, Deserialize)]
struct Entry {
    field: usize,
    view: Vec<u64>,
    candidates: u64,
    confirmations: u8,
    conflict: bool,
}

#[derive(Default, Serialize, Deserialize)]
pub(super) struct ViewAssociations {
    entries: Vec<Entry>,
    previous: Option<Vec<FieldSample>>,
}

#[derive(Default, Serialize)]
pub(super) struct Report {
    pub(super) updated: usize,
    pub(super) matched: Vec<usize>,
    pub(super) confirmed: usize,
    #[serde(skip_serializing_if = "is_zero")]
    pub(super) recalled_updates: usize,
}

impl ViewAssociations {
    fn observe(&mut self, field: usize, view: &[u64], candidates: u64) -> usize {
        if let Some(entry) = self
            .entries
            .iter_mut()
            .find(|e| e.field == field && e.view == view)
        {
            if entry.conflict {
                return 0;
            }
            if entry.candidates != candidates {
                entry.conflict = true;
                return 1;
            }
            if entry.confirmations < CONFIRMATIONS {
                entry.confirmations += 1;
                return 1;
            }
        } else if self.entries.len() < MAX_VIEWS {
            self.entries.push(Entry {
                field,
                view: view.to_vec(),
                candidates,
                confirmations: 1,
                conflict: false,
            });
            return 1;
        }
        0
    }

    fn associate(
        &mut self,
        current: &[FieldSample],
        previous: &[FieldSample],
        recall_sources: bool,
        report: &mut Report,
    ) {
        if current.len() != previous.len() {
            return;
        }
        let mut changed = current
            .iter()
            .zip(previous)
            .enumerate()
            .filter_map(|(i, (a, b))| (a.view != b.view).then_some(i));
        let Some(field) = changed.next() else {
            return;
        };
        if changed.next().is_some()
            || current[field].direct != 0
            || current
                .iter()
                .zip(previous)
                .enumerate()
                .any(|(i, (a, b))| i != field && (a.direct == 0 || a.direct != b.direct))
        {
            return;
        }
        let prior = &previous[field];
        if prior.direct != 0 {
            report.updated = self.observe(field, &current[field].view, prior.direct);
        } else if recall_sources && prior.recalled != 0 {
            report.updated = self.observe(field, &current[field].view, prior.recalled);
            report.recalled_updates = report.updated;
        }
    }

    pub(super) fn step(
        &mut self,
        image: &[u64],
        width: usize,
        fields: &[Vec<usize>],
        offsets: &mut [Vec<Vec<isize>>],
        plastic: bool,
        recall_sources: bool,
    ) -> Report {
        if fields.is_empty() || offsets.is_empty() || offsets.len() > u64::BITS as usize {
            return Report::default();
        }
        if !plastic && self.entries.is_empty() {
            return Report::default();
        }
        let words_per_row = width / 64;
        let mut samples: Vec<_> = fields
            .iter()
            .enumerate()
            .map(|(field, sites)| {
                let first = sites.iter().min().unwrap() / width;
                let end = sites.iter().max().unwrap() / width + 1;
                let direct = offsets.iter().enumerate().fold(0, |mask, (unit, fields)| {
                    mask | (u64::from(!fields[field].is_empty()) << unit)
                });
                FieldSample {
                    direct,
                    recalled: 0,
                    view: image[first * words_per_row..end * words_per_row].to_vec(),
                }
            })
            .collect();

        // Recall reads only previously confirmed contacts. A learning event
        // cannot affect its own motor readout.
        let mut report = Report {
            confirmed: self
                .entries
                .iter()
                .filter(|e| e.confirmations == CONFIRMATIONS && !e.conflict)
                .count(),
            ..Report::default()
        };
        for (field, sample) in samples.iter_mut().enumerate() {
            if sample.direct != 0 {
                continue;
            }
            if let Some(entry) = self.entries.iter().find(|e| {
                e.field == field
                    && e.confirmations == CONFIRMATIONS
                    && !e.conflict
                    && e.view == sample.view
            }) {
                sample.recalled = entry.candidates;
                for (i, unit) in offsets.iter_mut().enumerate() {
                    if entry.candidates & (1_u64 << i) != 0 {
                        unit[field].push(0);
                    }
                }
                report.matched.push(field);
            }
        }
        if plastic {
            if let Some(before) = self.previous.take() {
                self.associate(&samples, &before, recall_sources, &mut report);
            }
            self.previous = Some(samples);
        }
        report
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn two_transitions_recall_before_updating_and_keep_other_fields() {
        let fields = [vec![0], vec![64]];
        let known = [vec![vec![0], vec![2]], vec![vec![], vec![2]]];
        let novel = [vec![vec![], vec![2]], vec![vec![], vec![2]]];
        let mut memory = ViewAssociations::default();
        for confirmation in 1..=2 {
            memory.step(&[1, 3], 64, &fields, &mut known.clone(), true, false);
            let mut observed = novel.clone();
            let update = memory.step(&[2, 3], 64, &fields, &mut observed, true, false);
            assert_eq!(update.updated, 1);
            assert!(update.matched.is_empty());
            assert_eq!(observed, novel);
            assert_eq!(memory.entries[0].confirmations, confirmation);
        }
        let mut observed = novel.clone();
        assert_eq!(
            memory
                .step(&[2, 4], 64, &fields, &mut observed, false, false)
                .matched,
            [0]
        );
        assert_eq!(observed, known);
    }

    #[test]
    fn simultaneous_changes_and_conflicting_links_do_not_recall() {
        let fields = [vec![0], vec![64]];
        let first = [vec![vec![0], vec![2]], vec![vec![], vec![2]]];
        let other = [vec![vec![], vec![2]], vec![vec![0], vec![2]]];
        let novel = [vec![vec![], vec![2]], vec![vec![], vec![2]]];
        let mut memory = ViewAssociations::default();
        memory.step(&[1, 3], 64, &fields, &mut first.clone(), true, false);
        assert_eq!(
            memory
                .step(&[2, 4], 64, &fields, &mut novel.clone(), true, false)
                .updated,
            0
        );
        for (view, mut source) in [(1, first.clone()), (1, first), (3, other)] {
            memory.step(&[view, 3], 64, &fields, &mut source, true, false);
            memory.step(&[2, 3], 64, &fields, &mut novel.clone(), true, false);
        }
        assert!(memory.entries[0].conflict);
        assert!(memory
            .step(&[2, 3], 64, &fields, &mut novel.clone(), false, true)
            .matched
            .is_empty());
    }

    #[test]
    fn field_sites_may_be_in_connected_component_order() {
        let fields = [vec![64, 0], vec![128]];
        let mut offsets = [vec![vec![0], vec![0]]];
        let mut memory = ViewAssociations::default();
        let result = memory.step(&[1, 2, 3], 64, &fields, &mut offsets, true, false);
        assert_eq!(result.updated, 0);
        assert_eq!(memory.previous.unwrap()[0].view, [1, 2]);
    }

    #[test]
    fn only_a_confirmed_predecessor_supplies_a_recalled_source() {
        let fields = [vec![0], vec![64]];
        let direct = [vec![vec![0], vec![2]]];
        let novel = [vec![vec![], vec![2]]];
        let mut memory = ViewAssociations::default();
        for confirmation in 1..=2 {
            memory.step(&[1, 3], 64, &fields, &mut direct.clone(), true, true);
            memory.step(&[2, 3], 64, &fields, &mut novel.clone(), true, true);
            let update = memory.step(&[3, 3], 64, &fields, &mut novel.clone(), true, true);
            assert_eq!(update.updated, 0);
            assert_eq!(memory.entries[0].confirmations, confirmation);
        }
        for recall_sources in [false, true, true] {
            let source = memory.step(
                &[2, 3],
                64,
                &fields,
                &mut novel.clone(),
                true,
                recall_sources,
            );
            assert_eq!(source.matched, [0]);
            let target = memory.step(
                &[3, 3],
                64,
                &fields,
                &mut novel.clone(),
                true,
                recall_sources,
            );
            assert_eq!(target.updated, usize::from(recall_sources));
            assert_eq!(target.recalled_updates, target.updated);
            assert!(target.matched.is_empty());
        }
        assert_eq!(memory.entries.len(), 2);
        assert_eq!(memory.entries[0].confirmations, 2);
        assert_eq!(memory.entries[1].confirmations, 2);
        assert_eq!(
            memory
                .step(&[3, 3], 64, &fields, &mut novel.clone(), false, false)
                .matched,
            [0]
        );
    }
}
