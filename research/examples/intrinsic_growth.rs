//! Native pre-commit audit on isolated sensory checkpoints.
#[cfg(feature = "intrinsic-research")]
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

#[cfg(not(feature = "intrinsic-research"))]
fn main() {
    eprintln!("requires --features intrinsic-research");
    std::process::exit(2);
}

#[cfg(feature = "intrinsic-research")]
fn main() -> nerva_qemu::Result<()> {
    experiment::run()
}

#[cfg(feature = "intrinsic-research")]
mod experiment {
    use super::protocol;
    use nerva::core::{NeuronId, SimTime};
    use nerva::development::{CandidateSearchConfig, local_candidates_in};
    use nerva::runtime::ObservationEvent;
    use nerva_qemu::{Result, capture::Frame};
    use nerva_vm::model::{
        Model,
        intrinsic::{Arm, Branch},
    };
    use serde::Deserialize;
    use serde_json::{Value, json};
    use std::{io, path::PathBuf};

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Request {
        path: PathBuf,
        offset: u64,
        arm: Arm,
        inputs: Vec<protocol::Input>,
        inhibition: Option<f32>,
        #[serde(default)]
        dark: bool,
        #[serde(default)]
        unpruned: bool,
        snapshots: Option<PathBuf>,
    }

    fn scalar(rules: &Value, key: &str) -> f32 {
        rules[key].as_f64().unwrap() as f32
    }

    fn search(rules: &Value) -> CandidateSearchConfig {
        CandidateSearchConfig {
            radius: scalar(rules, "radius"),
            activity_weight: scalar(rules, "activity_weight"),
            temporal_weight: scalar(rules, "temporal_weight"),
            distance_weight: scalar(rules, "distance_weight"),
            temporal_tau_us: scalar(rules, "temporal_tau_us"),
            recency_tau_us: scalar(rules, "recency_tau_us"),
            min_candidate_score: scalar(rules, "min_candidate_score"),
        }
    }

    fn drive_after(drive: f32, rate: f32) -> f32 {
        (drive + 0.002 * (50.0 - rate) * 0.1).clamp(0., 3.)
    }

    // Classification per target. The observer retains all unoccupied neighbors
    // before the commit, even if the native search was skipped. Re-query only
    // these IDs. This excludes edges freed by simultaneous pruning. For a
    // requesting cell the selected contact is already present after commit.
    #[derive(serde::Serialize, Default)]
    struct Boundary {
        updated: usize,
        drive_rose: usize,
        drive_fell: usize,
        under_input: usize,
        at_zero: usize,
        above_gate: usize,
        no_neighbor: usize,
        no_score: usize,
        candidates: usize,
        qualified: usize,
        requested_without_neighbor: usize,
        requested_without_score: usize,
        formed: usize,
        removed: usize,
        max_drive: f32,
        mean_input: f64,
        mean_firing: f64,
        audited_deletions: usize,
        min_below_us: Option<u64>,
        max_deleted_utility: f32,
        stored_above_gate: usize,
    }

    fn audit(
        m: &mut Model,
        prior: &[f32],
        changes: &mut std::collections::BTreeMap<NeuronId, (f32, f32, f32)>,
        now: SimTime,
        formed: &[(u64, u64, u64)],
        removed: usize,
    ) -> Result<(Boundary, Value)> {
        let observations = m.take_development_audit().ok_or("missing development")?;
        let values = observations["formation"]
            .as_array()
            .ok_or("missing targets")?;
        let boundary = now;
        let now = SimTime(observations["time_us"].as_u64().unwrap());
        if now.0 > boundary.0 || now.0 + 50000 < boundary.0 || values.len() != 256 {
            return Err(format!(
                "invalid maintenance time={:?} boundary={:?} cells={}",
                now,
                boundary,
                values.len()
            )
            .into());
        }
        let rules = m.development_audit_rules();
        let config = search(&rules);
        let mut stats = Boundary {
            removed,
            ..Default::default()
        };
        for edge in observations["pruning"]
            .as_array()
            .ok_or("missing pruning decisions")?
        {
            if edge["selected"] != true {
                continue;
            }
            let below = now.0 - edge["below_since_us"].as_u64().ok_or("no timer")?;
            let utility = scalar(edge, "decayed_utility");
            if below < rules["min_below_duration_us"].as_u64().unwrap()
                || edge["supported"] != true
                || utility >= scalar(&rules, "pruning_threshold")
            {
                return Err("pruning without local evidence or elapsed duration".into());
            }
            stats.audited_deletions += 1;
            stats.min_below_us = Some(
                stats
                    .min_below_us
                    .map_or(below, |previous| previous.min(below)),
            );
            stats.max_deleted_utility = stats.max_deleted_utility.max(utility);
            stats.stored_above_gate +=
                usize::from(scalar(edge, "stored_utility") >= scalar(&rules, "pruning_threshold"));
        }
        let mut signature = Vec::new();
        for ((target, &old), obs) in m.processing_ids().iter().zip(prior).zip(values) {
            let neuron = m.network().neuron(*target).ok_or("unknown target")?;
            // Local homeostasis has independent phases. Only at a change
            // does the runtime report its exact input rate. Separately align
            // a cloned cell to the common end to measure the current rate.
            let mut view = neuron.clone();
            view.advance_to(boundary)?;
            let rates = view.homeostatic_state();
            let drive = scalar(obs, "drive");
            let requested = drive > scalar(&rules, "growth_threshold");
            if obs["target"] != target.0 {
                return Err("wrong target".into());
            }
            if let Some((before, rate, after)) = changes.remove(target) {
                if old != before || drive != after || (drive_after(old, rate) - drive).abs() > 1e-6
                {
                    return Err("homeostatic change mismatch".into());
                }
                stats.updated += 1;
            } else if old != drive {
                return Err("unobserved drive change".into());
            }
            stats.drive_rose += usize::from(drive > old);
            stats.drive_fell += usize::from(drive < old);
            let neighbors = obs["neighbors"].as_array().ok_or("missing neighbors")?;
            let ids: Vec<_> = neighbors
                .iter()
                .map(|n| NeuronId(n[0].as_u64().unwrap()))
                .collect();
            let selected = obs["selected"].as_u64();
            let committed = formed
                .iter()
                .find(|(_, _, post)| *post == target.0)
                .map(|(_, pre, _)| *pre);
            let eligible = local_candidates_in(m.network(), *target, now, &config, &ids)?.len()
                + usize::from(selected.is_some());
            if committed != selected
                || selected.is_some() != (requested && eligible > 0)
                || obs["native_eligible"].as_u64() != requested.then_some(eligible as u64)
                || (rates.structural_drive - (drive - if committed.is_some() { 0.5 } else { 0. }))
                    .abs()
                    > 1e-6
            {
                return Err("search, commit or consumption mismatch".into());
            }
            stats.under_input += usize::from(rates.input_avg < 50.);
            stats.at_zero += usize::from(drive == 0.);
            stats.above_gate += usize::from(requested);
            stats.no_neighbor += usize::from(ids.is_empty());
            stats.no_score += usize::from(!ids.is_empty() && eligible == 0);
            stats.candidates += eligible;
            stats.qualified += usize::from(eligible > 0);
            stats.requested_without_neighbor += usize::from(requested && ids.is_empty());
            stats.requested_without_score +=
                usize::from(requested && !ids.is_empty() && eligible == 0);
            stats.formed += usize::from(committed.is_some());
            stats.max_drive = stats.max_drive.max(drive);
            stats.mean_input += f64::from(rates.input_avg) / 256.;
            stats.mean_firing += f64::from(rates.firing_avg) / 256.;
            signature.push(json!([
                target.0,
                rates.input_avg,
                rates.firing_avg,
                obs["target_trace"],
                obs["target_last_spike_us"],
                neighbors,
                eligible
            ]));
        }
        if !changes.is_empty() {
            return Err("unmatched maintenance changes".into());
        }
        if stats.formed != formed.len() {
            return Err("duplicate formations".into());
        }
        Ok((stats, Value::Array(signature)))
    }

    fn drives(model: &Model) -> Vec<f32> {
        model
            .processing_ids()
            .iter()
            .map(|&id| model.network().neuron(id).unwrap().structural_drive())
            .collect()
    }

    fn probe(
        base: &Model,
        plan: &Request,
        set: Option<f32>,
        reference: &mut Option<Value>,
    ) -> Result<Value> {
        let mut m = match set {
            None => base.diagnostic_fork()?,
            Some(x) => base.diagnostic_drive_fork(x)?,
        };
        let mut branch = Branch::load(&m, &plan.path.join("branch.bin"), plan.arm)?;
        m.enable_development_audit(
            m.processing_ids().iter().copied().collect(),
            if plan.dark && !plan.unpruned && set.is_none() {
                m.network()
                    .synapses()
                    .filter(|s| (256..512).contains(&s.pre().0) && (256..512).contains(&s.post().0))
                    .map(|s| s.id())
                    .collect()
            } else {
                Default::default()
            },
        )?;
        let mut observations = Vec::new();
        let mut prior = drives(&m);
        let mut changes = std::collections::BTreeMap::new();
        let mut activity = Vec::new();
        let mut inventories = vec![inventory(&m)];
        for (i, input) in plan.inputs.iter().enumerate() {
            input.apply_feedback(&mut m, plan.inhibition)?;
            let frame = Frame::read_ppm(&input.frame)?;
            let mut spikes = Vec::new();
            let (step, _) = branch.step(&mut m, &frame, |event| {
                if let ObservationEvent::HomeostasisChanged {
                    neuron_id,
                    input_avg,
                    old_structural_drive,
                    new_structural_drive,
                    ..
                } = *event
                    && (256..512).contains(&neuron_id.0)
                {
                    assert!(
                        changes
                            .insert(
                                neuron_id,
                                (old_structural_drive, input_avg, new_structural_drive)
                            )
                            .is_none()
                    );
                }
                if i == 0
                    && let ObservationEvent::SpikeEmitted(s) = event
                {
                    spikes.push((s.time.0, s.neuron_id.0));
                }
            })?;
            activity.push([
                step.sensory_spikes as usize,
                step.core_counts.iter().sum::<usize>(),
            ]);
            if i == 199 || i == 299 {
                inventories.push(inventory(&m));
                if let Some(root) = &plan.snapshots {
                    let clock = plan.offset + i as u64 + 1;
                    if m.next_observation_us() != clock * 50000 + 1 {
                        return Err("unexpected probe clock".into());
                    }
                    let dir = root.join(clock.to_string());
                    std::fs::create_dir_all(&dir)?;
                    let saved = dir.join("model.nvm");
                    m.save_checkpoint(&saved)?;
                    if !m.same_replay_state(&Model::load_checkpoint(saved)?) {
                        return Err("probe replay state differs".into());
                    }
                }
            }
            if !step.exploratory.is_empty() {
                return Err("unexpected exploratory topology".into());
            }
            if i % 2 == 0 {
                let (stats, signature) = audit(
                    &mut m,
                    &prior,
                    &mut changes,
                    SimTime(step.end_us),
                    &step.formed,
                    step.pruned.len(),
                )?;
                if i == 0 {
                    let facts = json!([signature, spikes, step.pruned]);
                    if let Some(other) = reference {
                        if *other != facts {
                            return Err("drive intervention changed pre-commit behavior".into());
                        }
                    } else {
                        *reference = Some(facts);
                    }
                }
                observations.push(stats);
                prior = drives(&m);
                if set.is_some() {
                    break;
                }
            } else if m.take_development_audit().is_some()
                || !step.formed.is_empty()
                || !step.pruned.is_empty()
            {
                return Err("unexpected mid-interval development".into());
            }
        }
        Ok(json!({"rows":observations,"activity":activity,"inventory":inventories}))
    }

    fn inventory(m: &Model) -> [usize; 2] {
        let mut counts = [0; 2];
        for s in m.network().synapses().filter(|s| {
            s.is_enabled() && (256..512).contains(&s.pre().0) && (256..512).contains(&s.post().0)
        }) {
            counts[usize::from(
                m.network().neuron(s.pre()).unwrap().polarity()
                    == nerva::core::Polarity::Inhibitory,
            )] += 1;
        }
        counts
    }
    pub fn run() -> Result<()> {
        let plan: Request = serde_json::from_reader(io::stdin().lock())?;
        let m = Model::load_checkpoint(plan.path.join("model.nvm"))?;
        if !matches!(plan.arm, Arm::Intact | Arm::G | Arm::H)
            || m.processing_ids().len() != 256
            || !m.config().development
            || m.next_observation_us() != plan.offset * 50_000 + 1
            || plan.offset % 2 != 1
            || !m.visual_exposure_enabled()
            || plan.inputs.is_empty()
        {
            return Err("wrong arm, checkpoint or clock".into());
        }
        let m = if plan.unpruned {
            m.diagnostic_unpruned_fork()?
        } else {
            m
        };
        let original = drives(&m);
        let mut reference = None;
        let natural = probe(&m, &plan, None, &mut reference)?;
        let low = probe(&m, &plan, Some(0.), &mut reference)?;
        let high = probe(&m, &plan, Some(3.), &mut reference)?;
        if drives(&m) != original {
            return Err("changed source".into());
        }
        println!(
            "{}",
            json!({"framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),"rules":m.development_audit_rules(),
            "initial_zero":original.iter().filter(|&&d|d==0.).count(),"initial_max":original.into_iter().fold(0f32,f32::max),
            "natural":natural,"low":low["rows"][0],"high":high["rows"][0]})
        );
        Ok(())
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        #[test]
        fn intervention_is_confined_to_a_copy() -> Result<()> {
            let model = Model::from_config(Default::default())?;
            let unchanged = model.diagnostic_fork()?;
            for invalid in [f32::NAN, -0.01, 3.01] {
                assert!(model.diagnostic_drive_fork(invalid).is_err());
            }
            let copy = model.diagnostic_drive_fork(0.5)?;
            assert!(drives(&copy).iter().all(|&d| d == 0.5));
            assert_eq!(copy.next_observation_us(), model.next_observation_us());
            let unpruned = model.diagnostic_unpruned_fork()?;
            assert!(unpruned.diagnostic_unpruned_fork().is_err());
            assert_eq!(drives(&model), drives(&unpruned));
            assert!(model.same_replay_state(&unchanged));
            assert!(!model.same_replay_state(&copy));
            Ok(())
        }

        #[test]
        fn strict_threshold_and_saturation() {
            assert_eq!(drive_after(0., 120.), 0.);
            assert_eq!(drive_after(3., 0.), 3.);
            assert_eq!(drive_after(0.5, 50.), 0.5);
            assert!(drive_after(0.5, 49.) > 0.5);
        }
    }
}
