//! Read-only summaries of the library's per-contact learning audit, one frame at a time.

use nerva::{
    core::SynapseId,
    learning::WeightUpdateMode,
    runtime::{DelayedLearningSummary, LearningAuditEvent},
};
use nerva_qemu::Result;
use nerva_vm::model::{Model, Step};
use serde::Serialize;
use std::{
    fs::File,
    io::{BufWriter, Write},
    path::Path,
};

#[derive(Serialize, Debug)]
struct Delayed {
    id: u64,
    integrations: usize,
    signal_integrations: usize,
    requests: usize,
    requests_without_change: usize,
    changes: usize,
    max_request: f64,
    requested: [f64; 2],
    published: [f64; 2],
    clipped: [f64; 2],
    rounding: [f64; 2],
    carry: [f64; 2],
}

impl Delayed {
    fn new(id: u64, s: &DelayedLearningSummary) -> Result<Self> {
        let carry = [
            s.first_residual.ok_or("missing first residual")?,
            s.last_residual.ok_or("missing last residual")?,
        ];
        Ok(Self {
            id,
            integrations: s.integrations,
            signal_integrations: s.integrations - s.zero_signal_integrations,
            requests: s.nonzero_requested,
            requests_without_change: s.nonzero_requested_without_weight_change,
            changes: s.actual_changes,
            max_request: s.max_abs_requested,
            requested: [s.positive_requested, s.negative_requested],
            published: [s.positive_actual, s.negative_actual],
            clipped: [s.positive_clipped, s.negative_clipped],
            rounding: [s.positive_rounding_error, s.negative_rounding_error],
            carry,
        })
    }
}

#[derive(Serialize, Debug)]
pub(super) struct Window {
    start_us: u64,
    end_us: u64,
    tagged: usize,
    signal_cells: usize,
    tagged_with_signal: usize,
    weight_changes: usize,
    delayed: Vec<Delayed>,
}

impl Window {
    pub fn read(model: &mut Model, step: &Step) -> Result<Self> {
        // This call rejects a truncated log, even if it missed only one event.
        let log = model.take_learning_audit()?;
        let observed = log
            .events
            .iter()
            .filter(|v| {
                matches!(v,
                    LearningAuditEvent::Trace{old_weight,new_weight,..} if old_weight != new_weight
                )
            })
            .count();
        if observed != step.weight_changes {
            return Err("learning audit and native weight events differ".into());
        }
        let net = model.network();
        let signal_cells = net
            .neurons()
            .filter(|v| v.modulation().learning_signal != 0.)
            .count();
        let mut tagged = 0;
        let mut tagged_with_signal = 0;
        for edge in net.synapses().filter(|e| e.learning_eligibility() != 0.) {
            tagged += 1;
            let post = net.neuron(edge.post()).ok_or("missing postsynaptic cell")?;
            tagged_with_signal += usize::from(post.modulation().learning_signal != 0.);
        }
        // Keep the entire delayed ledger, including contacts pruned at the
        // end of the frame. The counts above describe the graph after pruning.
        let delayed = log
            .delayed
            .iter()
            .map(|(id, s)| Delayed::new(id.0, s))
            .collect::<Result<Vec<_>>>()?;
        Ok(Self {
            start_us: step.start_us,
            end_us: step.end_us,
            tagged,
            signal_cells,
            tagged_with_signal,
            weight_changes: observed,
            delayed,
        })
    }
}

/// Each completed frame contributes exactly once. These observations refer
/// to the integration interval, not to the state of the cells at its end.
#[derive(Default, Debug, Serialize)]
struct Windows {
    weight_changed: u64,
    no_integration: u64,
    no_signal: u64,
    no_request: u64,
    clipped: u64,
    carry_changed: u64,
    rounded_only: u64,
    other: u64,
}

#[derive(Default, Debug, Serialize)]
struct Spacing {
    checked_requests: u64,
    below_half_gap: u64,
    max_ratio: f64,
}

impl Spacing {
    // The smaller gap covers either sign, even at a power of two. Use
    // strict inequality before and after the cast to exclude ties.
    fn check(&mut self, weight: f32, maximum: f64, requests: u64) {
        let w = f64::from(weight);
        let gap = (w - f64::from(weight.next_down())).min(f64::from(weight.next_up()) - w);
        let ratio = maximum.max(f64::from(maximum as f32)) / (0.5 * gap);
        self.checked_requests += requests;
        if ratio < 1. {
            self.below_half_gap += requests;
        }
        self.max_ratio = self.max_ratio.max(ratio);
    }
}

#[derive(Default, Debug, Serialize)]
pub(super) struct Summary {
    windows: Windows,
    #[serde(skip_serializing_if = "Option::is_none")]
    direct_spacing: Option<Spacing>,
    integrations: u64,
    signal_integrations: u64,
    requests: u64,
    requests_without_change: u64,
    weight_changes: u64,
    max_request: f64,
}

impl Summary {
    pub fn record(&mut self, frame: &Window, model: &Model) {
        let rows = &frame.delayed;
        let direct =
            model.diagnostic_learning_rule().weight_update_mode() == WeightUpdateMode::DirectF32;
        self.weight_changes += frame.weight_changes as u64;
        for row in rows {
            self.integrations += row.integrations as u64;
            self.signal_integrations += row.signal_integrations as u64;
            self.requests += row.requests as u64;
            self.requests_without_change += row.requests_without_change as u64;
            self.max_request = self.max_request.max(row.max_request);
            // A single end weight only bounds the entire interval for
            // contacts that never changed and survived structural pruning.
            if direct
                && row.requests > 0
                && row.changes == 0
                && let Some(s) = model.network().synapse(SynapseId(row.id))
            {
                self.direct_spacing.get_or_insert_default().check(
                    s.weight().get(),
                    row.max_request,
                    row.requests as u64,
                );
            }
        }
        let w = &mut self.windows;
        if frame.weight_changes > 0 {
            w.weight_changed += 1;
        } else if rows.is_empty() {
            w.no_integration += 1;
        } else if rows.iter().all(|d| d.signal_integrations == 0) {
            w.no_signal += 1;
        } else if rows.iter().all(|d| d.requests == 0) {
            w.no_request += 1;
        } else if rows.iter().any(|d| d.clipped != [0.; 2]) {
            w.clipped += 1;
        } else if rows.iter().any(|d| d.carry[0] != d.carry[1]) {
            w.carry_changed += 1;
        } else if direct
            && rows.iter().all(|d| {
                // Both signs must match separately for every contact. A net
                // cancellation or an existing residual is not enough evidence.
                d.carry == [0.; 2] && d.requested == d.rounding
            })
        {
            w.rounded_only += 1;
        } else {
            w.other += 1;
        }
    }
}

pub(super) struct Audit {
    file: Option<BufWriter<File>>,
    pub summary: Option<Summary>,
}

impl Audit {
    pub fn enable(model: &mut Model) -> Result<()> {
        model.enable_learning_audit(1_000_000)
    }

    pub fn start(model: &mut Model, directory: Option<&Path>, summary: bool) -> Result<Self> {
        Self::enable(model)?;
        let file = directory
            .map(|dir| File::create_new(dir.join("learning.jsonl")).map(BufWriter::new))
            .transpose()?;
        Ok(Self {
            file,
            summary: summary.then(Summary::default),
        })
    }

    pub fn write(&mut self, model: &mut Model, step: &Step) -> Result<()> {
        let record = Window::read(model, step)?;
        if let Some(summary) = &mut self.summary {
            summary.record(&record, model);
        }
        if let Some(file) = &mut self.file {
            serde_json::to_writer(&mut *file, &record)?;
            file.write_all(b"\n")?;
            file.flush()?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use nerva_qemu::capture::Frame;
    use nerva_vm::model::{Architecture, LearningRule, ModelConfig, SensorConfig, SpikeCoding};

    fn new_model(rule: LearningRule) -> Result<Model> {
        Model::with_sensor_and_learning(
            ModelConfig {
                architecture: Architecture::Hippocampal,
                neuromodulation: true,
                development: false,
                homeostasis: false,
                feedback: false,
                ..Default::default()
            },
            SensorConfig {
                resolution: 8,
                coding: SpikeCoding::Deterministic,
                ..Default::default()
            },
            rule,
        )
    }

    #[test]
    fn spacing_uses_the_smaller_gap_and_never_credits_a_rounding_tie() {
        let mut d = Spacing::default();
        // Below 1 the adjacent f32 values are twice as close as above it.
        let half = 2f64.powi(-25);
        d.check(1., half * 0.75, 4);
        d.check(1., half, 5);
        d.check(1., half.next_down(), 6); // rounds to a tie as f32
        assert_eq!(d.checked_requests, 15);
        assert_eq!(d.below_half_gap, 4);
        assert_eq!(d.max_ratio, 1.);
        d.check(1., half * 1.25, 8);
        assert_eq!(d.max_ratio, 1.25);
        d.check(0., f64::from(f32::from_bits(1)) / 4., 7);
        assert_eq!(d.below_half_gap, 11);
        assert_eq!(d.checked_requests, 30);
    }

    #[test]
    fn a_zero_weight_count_has_several_distinct_explanations() -> Result<()> {
        let model = new_model(LearningRule::ThreeFactor)?;
        let mut report = Summary::default();
        let mut frame = Window {
            start_us: 1,
            end_us: 50000,
            tagged: 1,
            signal_cells: 0,
            tagged_with_signal: 0,
            weight_changes: 0,
            delayed: Vec::new(),
        };
        report.record(&frame, &model);
        frame.delayed.push(Delayed {
            id: u64::MAX,
            integrations: 3,
            signal_integrations: 0,
            requests: 0,
            requests_without_change: 0,
            changes: 0,
            max_request: 0.,
            requested: [0.; 2],
            published: [0.; 2],
            clipped: [0.; 2],
            rounding: [0.; 2],
            carry: [0.; 2],
        });
        report.record(&frame, &model);
        frame.delayed[0].signal_integrations = 2;
        report.record(&frame, &model);
        let d = &mut frame.delayed[0];
        d.requests = 2;
        d.requests_without_change = 2;
        d.max_request = 1e-10;
        d.requested = [1e-10, -1e-10];
        report.record(&frame, &model); // opposing signs cancel, but are not attributed to rounding
        frame.delayed[0].rounding = frame.delayed[0].requested;
        report.record(&frame, &model);
        let d = &mut frame.delayed[0];
        d.rounding = [0.; 2];
        d.carry = [0., 1e-10];
        d.requested = [2e-10, -1e-10];
        d.max_request = 2e-10;
        report.record(&frame, &model);
        let d = &mut frame.delayed[0];
        d.carry = [0.; 2];
        d.clipped = d.requested;
        report.record(&frame, &model);
        frame.delayed.clear();
        frame.weight_changes = 3;
        report.record(&frame, &model); // pair rule with no delayed trace
        assert!(report.direct_spacing.is_none()); // absent contact cannot be checked
        assert_eq!(report.weight_changes, 3);
        assert_eq!(report.requests, 8);
        assert_eq!(report.integrations, 18);
        assert_eq!(report.signal_integrations, 10);
        let windows = serde_json::to_value(report.windows)?;
        assert_eq!(windows.as_object().unwrap().len(), 8);
        assert!(windows.as_object().unwrap().values().all(|n| n == 1));
        Ok(())
    }

    #[test]
    fn observing_every_frame_keeps_exact_pixel_replay_and_weight_accounting() -> Result<()> {
        let picture = Frame::new(8, 8, vec![255; 192])?;
        let dark = Frame::new(8, 8, vec![0; 192])?;
        for rule in [
            LearningRule::PairStdp,
            LearningRule::ThreeFactor,
            LearningRule::ThreeFactorAccumulated,
        ] {
            let mut observed = new_model(rule)?;
            let mut original = new_model(rule)?;
            observed.enable_learning_audit(1_000_000)?;
            let mut requests = 0;
            let mut changes = 0;
            let mut summary = Summary::default();
            for frame in [&picture, &picture, &dark] {
                let step = observed.step(frame)?;
                assert_eq!(step, original.step(frame)?);
                let v = Window::read(&mut observed, &step)?;
                summary.record(&v, &observed);
                assert_eq!(v.weight_changes, step.weight_changes);
                assert!(v.tagged_with_signal <= v.tagged);
                changes += v.weight_changes;
                for d in &v.delayed {
                    assert!(d.requests_without_change <= d.requests);
                    assert!(d.requests <= d.signal_integrations);
                    assert!(d.signal_integrations <= d.integrations);
                    let net = |p: [f64; 2]| p[0] + p[1];
                    let error = net(d.requested)
                        - net(d.published)
                        - net(d.clipped)
                        - net(d.rounding)
                        - (d.carry[1] - d.carry[0]);
                    assert!(error.abs() < 1e-12, "{d:?}");
                    requests += d.requests;
                }
                if rule == LearningRule::PairStdp {
                    assert_eq!(v.tagged, 0);
                    assert!(v.delayed.is_empty());
                } else {
                    assert_eq!(
                        v.delayed.iter().map(|d| d.changes).sum::<usize>(),
                        v.weight_changes
                    );
                }
            }
            observed.disable_learning_audit()?;
            assert_eq!(summary.requests, requests as u64);
            assert_eq!(summary.weight_changes, changes as u64);
            let windows = serde_json::to_value(summary.windows)?;
            assert_eq!(
                windows
                    .as_object()
                    .unwrap()
                    .values()
                    .map(|n| n.as_u64().unwrap())
                    .sum::<u64>(),
                3
            );
            if rule != LearningRule::ThreeFactor {
                assert!(summary.direct_spacing.is_none());
            }
            assert!(observed.same_replay_state(&original));
            assert_eq!(requests > 0, rule != LearningRule::PairStdp);
            if rule != LearningRule::ThreeFactor {
                assert!(changes > 0);
            }
        }
        Ok(())
    }

    #[test]
    fn missing_observations_cannot_look_like_a_quiet_trial() -> Result<()> {
        let mut m = new_model(LearningRule::ThreeFactor)?;
        m.enable_learning_audit(1)?;
        let s = m.step(&Frame::new(8, 8, vec![255; 192])?)?;
        assert!(Window::read(&mut m, &s).is_err());
        Ok(())
    }
}
