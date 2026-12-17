//! Window-level intervention on the unchanged inverse graph.
#[allow(dead_code)]
mod experiment {
    include!("../../native/src/main.rs");
    use nerva::framework::budget::{BudgetSide, ContactBudget};

    const PLASTIC: f64 = 8. * 0.75 + 8. * 0.05;
    const STOPS: [usize; 11] = [24, 25, 28, 36, 48, 72, 73, 76, 84, 96, 120];

    fn limits(sim: &Tissue) -> Result<Vec<(NeuronId, ContactBudget)>> {
        let net = sim.network();
        (FEATURE..BRAKE)
            .map(|i| {
                let neuron = NeuronId(i as u64);
                let mut fixed = 0.;
                let mut plastic = 0;
                for &id in net.outgoing_synapse_ids(neuron) {
                    let edge = net.synapse(id).ok_or("missing contact")?;
                    if edge.is_plastic() {
                        if !(PLAN..SENSOR).contains(&(edge.post().0 as usize)) {
                            return Err("unrelated plastic output".into());
                        }
                        plastic += 1;
                    } else {
                        fixed += f64::from(edge.weight().get());
                    }
                }
                if plastic != MOTORS {
                    return Err("unexpected plastic output count".into());
                }
                Ok((
                    neuron,
                    ContactBudget {
                        maximum: fixed + PLASTIC,
                        reserve: Weight::ZERO,
                    },
                ))
            })
            .collect()
    }

    fn weights(sim: &Tissue) -> (f64, f64) {
        let mut sums = [0.; FEATURES];
        for s in sim.network().synapses().filter(|s| s.is_plastic()) {
            sums[s.pre().0 as usize - FEATURE] += f64::from(s.weight().get());
        }
        (sums.iter().sum(), sums.into_iter().fold(0., f64::max))
    }

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Request {
        bounded: bool,
        job: Job,
    }

    pub(super) fn study() -> Result<()> {
        let Request { bounded, job } = serde_json::from_reader(std::io::stdin().lock())?;
        job.motor_groups.validate()?;
        if !job.learning
            || !job.trace_enabled
            || !job.veto
            || job.episodes.len() != 360
            || job.probes.len() != 3
        {
            return Err("expected full active reversal protocol".into());
        }
        let mut sim = build(job.seed)?;
        let (cells, contacts, graph) = inventory(&sim);
        let budget = limits(&sim)?;
        let before = probes(&sim, &job.probes, &job.motor_groups)?;
        sim.set_learning_enabled(true);
        let mut acquisition = Vec::new();
        let mut edits = Vec::new();
        let mut checkpoints = Vec::new();
        for (i, e) in job.episodes.iter().enumerate() {
            acquisition.push(frame(&mut sim, &e.motor_ports, &e.pulses, e.feedback_us)?);
            if bounded {
                let report = BudgetSide::Outgoing.apply(&mut sim, &budget)?;
                if report.pools != FEATURES {
                    return Err("incomplete projection".into());
                }
                if report.limited > 0 {
                    edits.push((i + 1, report.limited, report.changed, report.removed));
                }
            }
            if (i + 1).is_multiple_of(3) && STOPS.contains(&((i + 1) / 3)) {
                let (total, highest) = weights(&sim);
                if bounded && highest > PLASTIC {
                    return Err("local maximum exceeded".into());
                }
                checkpoints.push(serde_json::json!({
                    "blocks":(i+1)/3, "total":total,"highest":highest,
                    "after":probes(&sim,&job.probes,&job.motor_groups)?
                }));
            }
        }
        serde_json::to_writer(
            std::io::stdout().lock(),
            &serde_json::json!({
                "cells":cells,"contacts":contacts,"graph":graph,"quorum":QUORUM,
                "before":before,"acquisition":acquisition,"edits":edits,"checkpoints":checkpoints
            }),
        )?;
        Ok(())
    }

    #[test]
    fn preexisting_inhibition_is_outside_the_plastic_limit() -> Result<()> {
        let sim = build(12)?;
        let rows = limits(&sim)?;
        assert_eq!(rows.len(), 768);
        assert!(
            rows.chunks_exact(2)
                .all(|pair| pair[0].1.maximum == 6.4
                    && pair[1].1.maximum == 6.4 + f64::from(1.15_f32))
        );
        Ok(())
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    experiment::study()
}
