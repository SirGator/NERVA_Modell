mod file;

use crate::{
    FRAME_US, GROUP, GroupMap, Mode, MotorFeatureInput, NamedGroups, Result, Session,
    brain::{Layout, Tissue},
    build_tissue,
    learning::EffectProtection,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::path::Path;

// Store an explicit variant tag in the binary format. The existing JSON wire
// format uses untagged groups and must keep accepting those same commands.
#[derive(Deserialize, Serialize, PartialEq, Eq)]
enum Groups {
    Named([usize; GROUP], [usize; GROUP]),
    Indexed(Vec<[usize; GROUP]>),
}

impl From<&GroupMap> for Groups {
    fn from(groups: &GroupMap) -> Self {
        match groups {
            GroupMap::Named(g) => Self::Named(g.a, g.b),
            GroupMap::Indexed(g) => Self::Indexed(g.clone()),
        }
    }
}

impl From<&Groups> for GroupMap {
    fn from(groups: &Groups) -> Self {
        match groups {
            Groups::Named(a, b) => Self::Named(NamedGroups { a: *a, b: *b }),
            Groups::Indexed(g) => Self::Indexed(g.clone()),
        }
    }
}

#[derive(Deserialize, Serialize, PartialEq)]
pub(super) struct Identity {
    seed: u64,
    mode: Mode,
    groups: Groups,
    effect_protection: EffectProtection,
    motor_feature_input: MotorFeatureInput,
    completed: u64,
}

impl Identity {
    pub(super) fn new(
        seed: u64,
        mode: Mode,
        groups: &GroupMap,
        effect_protection: EffectProtection,
        motor_feature_input: MotorFeatureInput,
        completed: u64,
    ) -> Self {
        Self {
            seed,
            mode,
            groups: groups.into(),
            effect_protection,
            motor_feature_input,
            completed,
        }
    }

    fn validate_boundary(&self, brain: &Tissue, layout: Layout) -> Result<()> {
        let time = brain.current_time();
        if self.completed == 0
            || self.completed.checked_mul(FRAME_US) != Some(time.0)
            || self
                .completed
                .checked_add(1)
                .and_then(|next| next.checked_mul(FRAME_US))
                .is_none()
            || brain.next_event_time().is_some_and(|next| next <= time)
            || !brain.event_log().is_empty()
            || brain.learning_enabled() != (self.mode != Mode::Frozen)
            || brain.homeostasis_enabled()
        {
            return Err("checkpoint does not match the adaptive motor feedback boundary".into());
        }
        brain.validate_checkpoint()?;
        brain.plasticity_rule().validate_checkpoint(
            time,
            self.mode != Mode::Frozen,
            self.mode != Mode::CopyOff,
            layout,
            self.mode.scope(),
            self.effect_protection,
        )
    }

    fn validate_graph(&self, brain: &Tissue, groups: &GroupMap, layout: Layout) -> Result<()> {
        let template = build_tissue(
            self.seed,
            groups,
            self.mode,
            self.effect_protection,
            self.motor_feature_input,
            layout,
        )?;
        let (actual, expected) = (brain.network(), template.network());
        if actual.neuron_count() != expected.neuron_count()
            || actual.synapse_count() != expected.synapse_count()
        {
            return Err("checkpoint budget differs from the native template".into());
        }
        for (loaded, source) in actual.neurons().zip(expected.neurons()) {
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
        for (loaded, source) in actual.synapses().zip(expected.synapses()) {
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
            let valid_weight = match self.mode {
                Mode::Frozen | Mode::CopyOff => loaded.weight() == source.weight(),
                _ => template
                    .plasticity_rule()
                    .accepts_saved_weight(source, loaded),
            };
            if !valid_weight {
                return Err("checkpoint has an invalid native contact weight".into());
            }
        }
        Ok(())
    }
}

fn receipt(
    op: &str,
    identity: &Identity,
    groups: &GroupMap,
    brain: &Tissue,
    stamp: file::Stamp,
) -> Value {
    json!({
        "op": op, "seed": identity.seed, "mode": identity.mode, "motor_groups": groups,
        "effect_protection": identity.effect_protection, "motor_feature_input": identity.motor_feature_input,
        "completed": identity.completed, "next_opportunity": identity.completed + 1,
        "time_us": brain.current_time().0, "cells": brain.network().neuron_count(),
        "contacts": brain.network().synapse_count(), "queued_events": brain.pending_event_count(),
        "bytes": stamp.bytes, "checkpoint_hash": stamp.hash,
    })
}

pub(super) fn save(session: &Session, path: &Path, expected_completed: u64) -> Result<Value> {
    if session.pending || session.failed || session.opportunity != expected_completed {
        return Err("save requires the expected completed feedback boundary".into());
    }
    let identity = Identity::new(
        session.seed,
        session.mode,
        &session.groups,
        session.effect_protection,
        session.motor_feature_input,
        session.opportunity,
    );
    identity.validate_boundary(&session.brain, session.layout)?;
    let stamp = file::write(path, &(&identity, &session.brain))?;
    Ok(receipt(
        "save",
        &identity,
        &session.groups,
        &session.brain,
        stamp,
    ))
}

pub(super) fn resume(
    path: &Path,
    expected: Identity,
    checkpoint_hash: &str,
) -> Result<(Session, Value)> {
    let ((identity, brain), stamp) = file::read::<(Identity, Tissue)>(path, checkpoint_hash)?;
    if identity != expected {
        return Err(
            "checkpoint does not match the requested session configuration and opportunity".into(),
        );
    }
    let groups = GroupMap::from(&identity.groups);
    groups.validate()?;
    let layout = Layout::new(groups.len());
    identity.validate_boundary(&brain, layout)?;
    identity.validate_graph(&brain, &groups, layout)?;
    let reply = receipt("resume", &identity, &groups, &brain, stamp);
    Ok((
        Session {
            brain,
            seed: identity.seed,
            groups,
            layout,
            mode: identity.mode,
            effect_protection: identity.effect_protection,
            motor_feature_input: identity.motor_feature_input,
            opportunity: identity.completed,
            pending: false,
            failed: false,
        },
        reply,
    ))
}
