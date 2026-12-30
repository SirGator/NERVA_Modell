//! Read-only summaries of the library's per-contact learning audit, one frame at a time.

use nerva::runtime::{DelayedLearningSummary, LearningAuditEvent};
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

pub(super) struct Audit(BufWriter<File>);

impl Audit {
    pub fn enable(model: &mut Model) -> Result<()> {
        model.enable_learning_audit(1_000_000)
    }

    pub fn start(model: &mut Model, directory: &Path) -> Result<Self> {
        Self::enable(model)?;
        Ok(Self(BufWriter::new(File::create_new(
            directory.join("learning.jsonl"),
        )?)))
    }

    pub fn write(&mut self, model: &mut Model, step: &Step) -> Result<()> {
        let record = Window::read(model, step)?;
        serde_json::to_writer(&mut self.0, &record)?;
        self.0.write_all(b"\n")?;
        self.0.flush()?;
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
            for frame in [&picture, &picture, &dark] {
                let step = observed.step(frame)?;
                assert_eq!(step, original.step(frame)?);
                let v = Window::read(&mut observed, &step)?;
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
