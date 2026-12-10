//! Experimental growth rule driven by locally coincident source spikes.

use super::{WINDOW_US, development::SOURCE_AGE_US, fail};
use crate::Result;
use nerva::{
    core::{Network, NeuronId, Polarity, SimTime},
    development::{
        DevelopmentPlan, FormationConfig, IncomingGrowthDrive, PlannedFormation,
        local_candidates_in,
    },
    primitives::Weight,
    runtime::RecruitmentPool,
};
use std::{collections::BTreeSet, ops::Range};

fn recent_sources(network: &Network, now: SimTime, sources: Range<u64>) -> BTreeSet<NeuronId> {
    let recent: Vec<_> = sources
        .map(NeuronId)
        .filter_map(|id| {
            let source = network.neuron(id)?;
            if source.polarity() != Polarity::Excitatory {
                return None;
            }
            let age = now.duration_since(source.last_spike()?)?;
            (age <= SOURCE_AGE_US).then_some((id, age))
        })
        .collect();
    let Some(newest) = recent.iter().map(|&(_, age)| age).min() else {
        return BTreeSet::new();
    };
    recent
        .into_iter()
        .filter_map(|(id, age)| (age - newest <= WINDOW_US).then_some(id))
        .collect()
}

/// Extend occupied rows that see part of the active set. Select at most one
/// vacant row to observe the whole set using the existing lateral priority.
pub(super) fn plan_formations(
    plan: &mut DevelopmentPlan,
    network: &Network,
    now: SimTime,
    pool: &RecruitmentPool,
    sources: Range<u64>,
    cap: usize,
    formation: &FormationConfig,
) -> Result<()> {
    let active = recent_sources(network, now, sources);
    if active.len() < pool.minimum_sources {
        return Ok(());
    }

    let mut represented = false;
    let mut reservation = None;
    for &target in pool.members.iter().rev() {
        let incoming: Vec<_> = network.incoming_synapses(target).map_err(fail)?.collect();
        let positive: BTreeSet<_> = incoming
            .iter()
            .filter(|edge| edge.is_enabled() && edge.weight() > Weight::ZERO)
            .map(|edge| edge.pre())
            .collect();
        if active.is_subset(&positive) {
            represented = true;
            continue;
        }

        let vacant = positive.is_empty()
            && incoming
                .iter()
                .all(|edge| edge.is_enabled() && active.contains(&edge.pre()));
        let observes_part = !positive.is_disjoint(&active);
        if !observes_part && !vacant {
            continue;
        }

        let present: BTreeSet<_> = incoming
            .iter()
            .filter(|edge| edge.is_enabled())
            .map(|edge| edge.pre())
            .collect();
        let missing: Vec<_> = active.difference(&present).copied().collect();
        if missing.is_empty() {
            represented |= vacant;
            continue;
        }

        let cell = network
            .neuron(target)
            .ok_or_else(|| crate::error("missing coincident-growth target"))?;
        let demand = IncomingGrowthDrive::from_neuron(cell).map_err(fail)?.demand;
        if (vacant && reservation.is_some())
            || incoming.len() + missing.len() > cap
            || demand <= formation.growth_threshold
            || demand < missing.len() as f32 * formation.drive_consumption
        {
            continue;
        }
        let candidates =
            local_candidates_in(network, target, now, &formation.candidate_search, &missing)
                .map_err(fail)?;
        if candidates.len() != missing.len() {
            continue;
        }
        let additions = candidates
            .into_iter()
            .map(move |candidate| PlannedFormation {
                target,
                source: candidate.source,
                score: candidate.score,
            });
        if vacant {
            reservation = Some(additions);
        } else {
            plan.formations.extend(additions);
        }
    }
    if let Some(additions) = reservation.filter(|_| !represented) {
        plan.formations.extend(additions);
    }
    Ok(())
}
