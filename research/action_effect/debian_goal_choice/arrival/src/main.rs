#[allow(dead_code)]
mod experiment {
    include!("../../native/src/main.rs");
    use nerva::learning::{ArrivalConfirmationConfig, ArrivalConfirmationSite};

    const STOPS: [usize; 6] = [16, 24, 48, 72, 96, 120];

    #[derive(Deserialize, PartialEq, Copy, Clone)]
    #[serde(rename_all = "snake_case")]
    enum Mode {
        Pair,
        Confirmed,
        Disconnected,
        Frozen,
    }

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Request {
        mode: Mode,
        job: Job,
    }

    #[derive(Serialize)]
    struct Checkpoint {
        blocks: usize,
        after: Vec<Decision>,
    }

    fn condition(mut source: Tissue, mode: Mode) -> Result<Tissue> {
        if mode == Mode::Pair {
            return Ok(source);
        }
        let network = source.network().clone();
        let mut sites = Vec::new();
        for port in 0..MOTORS {
            let target = NeuronId((PLAN + port) as u64);
            let observation = SynapseId(port as u64);
            let synapse = network.synapse(observation).ok_or("missing motor trace")?;
            if synapse.pre() != NeuronId(port as u64)
                || synapse.post() != target
                || synapse.is_plastic()
            {
                return Err("invalid local motor trace".into());
            }
            let candidates = network
                .incoming_synapse_ids(target)
                .iter()
                .copied()
                .filter(|&id| network.synapse(id).is_some_and(Synapse::is_plastic))
                .collect();
            sites.push(ArrivalConfirmationSite {
                target,
                observation,
                candidates,
            });
        }
        let rule = source.plasticity_rule().clone().with_arrival_confirmation(
            ArrivalConfirmationConfig {
                window_us: 8_000,
                potentiation: 0.030,
                depression: 0.022,
                sites,
            },
        )?;
        source = GraphBuilder::new(network, rule, RuntimeConfig::default(), 5.).build()?;
        if mode == Mode::Disconnected {
            for port in 0..MOTORS {
                source.update_synapse(SynapseId(port as u64), |s| {
                    s.set_enabled(false);
                    Ok(())
                })?;
            }
        }
        source.set_learning_enabled(mode != Mode::Frozen);
        Ok(source)
    }

    pub(super) fn study() -> Result<()> {
        let Request { mode, job } = serde_json::from_reader(std::io::stdin().lock())?;
        job.motor_groups.validate()?;
        if !job.trace_enabled || !job.veto || job.episodes.len() != 360 || job.probes.len() != 3 {
            return Err("expected the full paired reversal protocol".into());
        }
        let starting = build(job.seed)?;
        let (cells, contacts, graph) = inventory(&starting);
        let mut sim = condition(starting, mode)?;
        let before = probes(&sim, &job.probes, &job.motor_groups)?;
        let mut acquisition = Vec::new();
        let mut checkpoints = Vec::new();
        for (index, episode) in job.episodes.iter().enumerate() {
            acquisition.push(frame(
                &mut sim,
                &episode.motor_ports,
                &episode.pulses,
                episode.feedback_us,
            )?);
            let episodes = index + 1;
            if episodes.is_multiple_of(3) && STOPS.contains(&(episodes / 3)) {
                checkpoints.push(Checkpoint {
                    blocks: episodes / 3,
                    after: probes(&sim, &job.probes, &job.motor_groups)?,
                });
            }
        }
        serde_json::to_writer(
            std::io::stdout().lock(),
            &serde_json::json!({
                "cells": cells, "contacts": contacts, "graph": graph, "quorum": QUORUM,
                "before": before, "acquisition": acquisition, "checkpoints": checkpoints,
            }),
        )?;
        Ok(())
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    experiment::study()
}
