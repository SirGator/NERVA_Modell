mod file;

use crate::{FRAME_US, GroupMap, Mode, Result, Session, brain, learning};
use brain::Tissue;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::path::Path;

const COMPLETED_FEEDBACK: u8 = 1;
const RULE_REVISION: u16 = 1;
const CELLS: usize = 26_997;
const CONTACTS: usize = 87_952;

#[derive(Deserialize, Serialize)]
struct Identity {
    seed: u64,
    mode: Mode,
    motor_groups: GroupMap,
    completed: u64,
    phase: u8,
    rule_revision: u16,
}

impl Identity {
    fn from_session(session: &Session) -> Self {
        Self {
            seed: session.seed,
            mode: session.mode,
            motor_groups: session.groups.clone(),
            completed: session.opportunity,
            phase: COMPLETED_FEEDBACK,
            rule_revision: RULE_REVISION,
        }
    }

    fn validate_boundary(&self, tissue: &Tissue) -> Result<learning::PendingEvidence> {
        self.motor_groups.validate()?;
        let time = tissue.current_time();
        // Intrinsic spikes and synaptic arrivals after this boundary belong to
        // the next frame and remain queued in the checkpoint.
        if self.phase != COMPLETED_FEEDBACK
            || self.rule_revision != RULE_REVISION
            || self.completed == 0
            || self.completed.checked_mul(FRAME_US) != Some(time.0)
            || self
                .completed
                .checked_add(1)
                .and_then(|n| n.checked_mul(FRAME_US))
                .is_none()
            || tissue.next_event_time().is_some_and(|next| next <= time)
            || !tissue.event_log().is_empty()
            || tissue.learning_enabled() != (self.mode != Mode::Frozen)
            || tissue.homeostasis_enabled()
            || tissue.network().neuron_count() != CELLS
            || tissue.network().synapse_count() != CONTACTS
        {
            return Err("checkpoint does not match the adaptive motor feedback boundary".into());
        }
        tissue.validate_checkpoint()?;
        tissue.plasticity_rule().checkpoint_evidence(
            time,
            self.mode != Mode::Frozen,
            self.mode != Mode::CopyOff,
        )
    }

    fn validate_graph(&self, tissue: &Tissue) -> Result<()> {
        let template = brain::build(self.seed, &self.motor_groups, self.mode != Mode::Frozen)?;
        for (loaded, source) in tissue.network().neurons().zip(template.network().neurons()) {
            if (
                loaded.id(),
                loaded.position(),
                loaded.polarity(),
                loaded.params(),
            ) != (
                source.id(),
                source.position(),
                source.polarity(),
                source.params(),
            ) {
                return Err("checkpoint cell differs from the native template".into());
            }
        }
        for (loaded, source) in tissue
            .network()
            .synapses()
            .zip(template.network().synapses())
        {
            loaded.validate()?;
            if (
                loaded.id(),
                loaded.pre(),
                loaded.post(),
                loaded.delay_us(),
                loaded.is_enabled(),
                loaded.is_plastic(),
                loaded.short_term_config(),
            ) != (
                source.id(),
                source.pre(),
                source.post(),
                source.delay_us(),
                source.is_enabled(),
                source.is_plastic(),
                source.short_term_config(),
            ) {
                return Err("checkpoint contact differs from the native template".into());
            }
            if learning::is_adaptive_contact(source)
                && !matches!(self.mode, Mode::Frozen | Mode::CopyOff)
            {
                if !(learning::FLOOR..=learning::CAP).contains(&loaded.weight().get()) {
                    return Err("checkpoint adaptive weight outside its native bounds".into());
                }
            } else if loaded.weight() != source.weight() {
                return Err("checkpoint modified a fixed native connection".into());
            }
        }
        Ok(())
    }
}

fn receipt(
    op: &str,
    identity: &Identity,
    tissue: &Tissue,
    stamp: file::Stamp,
    evidence: learning::PendingEvidence,
) -> Value {
    json!({
        "op": op,
        "seed": identity.seed,
        "mode": identity.mode,
        "motor_groups": identity.motor_groups,
        "completed": identity.completed,
        "next_opportunity": identity.completed + 1,
        "time_us": tissue.current_time().0,
        "cells": tissue.network().neuron_count(),
        "contacts": tissue.network().synapse_count(),
        "queued_events": tissue.pending_event_count(),
        "local_evidence": evidence,
        "bytes": stamp.bytes,
        "checkpoint_hash": stamp.hash,
    })
}

pub(super) fn save(session: &Session, path: &Path, expected_completed: u64) -> Result<Value> {
    if session.pending || session.failed || session.opportunity == 0 {
        return Err("save requires a completed feedback boundary".into());
    }
    if session.opportunity != expected_completed {
        return Err("save request refers to a different completed opportunity".into());
    }
    let identity = Identity::from_session(session);
    let evidence = identity.validate_boundary(&session.brain)?;
    let stamp = file::write(path, &(&identity, &session.brain))?;
    Ok(receipt("save", &identity, &session.brain, stamp, evidence))
}

pub(super) fn resume(
    path: &Path,
    seed: u64,
    mode: Mode,
    motor_groups: &GroupMap,
    expected_completed: u64,
    checkpoint_hash: &str,
) -> Result<(Session, Value)> {
    let ((identity, brain), stamp) = file::read::<(Identity, Tissue)>(path, checkpoint_hash)?;
    if identity.completed != expected_completed {
        return Err("checkpoint refers to a different completed opportunity".into());
    }
    if identity.seed != seed || identity.mode != mode || &identity.motor_groups != motor_groups {
        return Err("checkpoint does not match the caller's seed, mode and motor groups".into());
    }
    let evidence = identity.validate_boundary(&brain)?;
    identity.validate_graph(&brain)?;
    let reply = receipt("resume", &identity, &brain, stamp, evidence);
    let session = Session {
        brain,
        seed: identity.seed,
        mode: identity.mode,
        groups: identity.motor_groups,
        opportunity: identity.completed,
        pending: false,
        failed: false,
    };
    Ok((session, reply))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Action, feedback, read};
    use nerva::primitives::Weight;
    use std::{
        fs,
        path::PathBuf,
        sync::atomic::{AtomicU64, Ordering},
    };

    static NEXT_TEST: AtomicU64 = AtomicU64::new(0);

    struct Scratch(PathBuf);

    impl Scratch {
        fn new() -> Result<Self> {
            let id = NEXT_TEST.fetch_add(1, Ordering::Relaxed);
            let path =
                std::env::temp_dir().join(format!("nerva-motor-test-{}-{id}", std::process::id()));
            fs::create_dir(&path)?;
            Ok(Self(path))
        }
    }

    impl Drop for Scratch {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    fn completed() -> Result<Session> {
        let groups = GroupMap {
            a: [0, 1, 2, 3, 4, 5, 6, 7],
            b: [8, 9, 10, 11, 12, 13, 14, 15],
        };
        let seed = 94_051;
        let mut brain = brain::build(seed, &groups, true)?;
        read(&mut brain, &groups, 1, &[(100, 0)], "propose")?;
        feedback(&mut brain, Mode::Local, 1, Action::A, &[])?;
        Ok(Session {
            brain,
            seed,
            groups,
            mode: Mode::Local,
            opportunity: 1,
            pending: false,
            failed: false,
        })
    }

    #[test]
    fn checkpoint_preserves_runtime_state_and_pending_contact_update() -> Result<()> {
        let scratch = Scratch::new()?;
        let path = scratch.0.join("saved.bin");
        let mut continuous = completed()?;
        let saved = save(&continuous, &path, 1)?;
        assert_eq!(saved["local_evidence"]["open"], 1);
        assert!(saved["queued_events"].as_u64().unwrap() > 0);
        let (mut restored, receipt) = resume(
            &path,
            continuous.seed,
            continuous.mode,
            &continuous.groups,
            1,
            saved["checkpoint_hash"].as_str().unwrap(),
        )?;
        assert_eq!(receipt["local_evidence"], saved["local_evidence"]);
        assert!(continuous.brain.same_replay_state(&restored.brain));
        let reference = read(
            &mut continuous.brain,
            &continuous.groups,
            2,
            &[(100, 0)],
            "propose",
        )?;
        let actual = read(
            &mut restored.brain,
            &restored.groups,
            2,
            &[(100, 0)],
            "propose",
        )?;
        assert_eq!(reference["changes"], 1);
        assert_eq!(reference, actual);
        assert!(continuous.brain.same_replay_state(&restored.brain));
        Ok(())
    }

    #[test]
    fn valid_checksum_does_not_authorize_an_altered_contact_or_phase() -> Result<()> {
        let scratch = Scratch::new()?;
        let mut session = completed()?;
        let mut identity = Identity::from_session(&session);
        let path = scratch.0.join("wrong-contact.bin");
        let fixed = session
            .brain
            .network()
            .synapses()
            .find(|edge| !learning::is_adaptive_contact(edge))
            .unwrap()
            .id();
        session
            .brain
            .update_synapse(fixed, |edge| edge.set_weight(Weight::ZERO))?;
        let stamp = file::write(&path, &(&identity, &session.brain))?;
        let Err(error) = resume(
            &path,
            session.seed,
            session.mode,
            &session.groups,
            1,
            &stamp.hash,
        ) else {
            return Err("a modified fixed checkpoint contact was restored".into());
        };
        assert_eq!(
            error.to_string(),
            "checkpoint modified a fixed native connection"
        );
        let path = scratch.0.join("wrong-phase.bin");
        identity.phase = 0;
        let stamp = file::write(&path, &(&identity, &session.brain))?;
        let Err(error) = resume(
            &path,
            session.seed,
            session.mode,
            &session.groups,
            1,
            &stamp.hash,
        ) else {
            return Err("an incomplete checkpoint phase was restored".into());
        };
        assert_eq!(
            error.to_string(),
            "checkpoint does not match the adaptive motor feedback boundary"
        );
        Ok(())
    }
}
