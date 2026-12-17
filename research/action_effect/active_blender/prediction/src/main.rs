type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

mod signed {
    // Keep the published forecaster and its learning rule intact.
    #![allow(dead_code)]
    include!("../../../affordance_prediction/src/main.rs");

    pub fn evaluate() -> Result<()> {
        let job: Job = serde_json::from_reader(std::io::stdin().lock())?;
        if job.training.is_empty()
            || job.training.len() > 128
            || !(1..=12).contains(&job.probes.len())
        {
            return Err("expected bounded acquisition and up to twelve probe episodes".into());
        }
        for episode in job.training.iter().chain(&job.probes) {
            episode.validate()?;
        }
        let mut tissue = graph::build(job.seed)?;
        let (cells, contacts, graph) = inventory(&tissue);
        let reference = probes(&tissue, 0, &job.probes, Probe::Reference)?;
        let before = probes(&tissue, 0, &job.probes, Probe::Prediction)?;
        tissue.set_learning_enabled(job.learning);
        let training = job
            .training
            .iter()
            .enumerate()
            .map(|(index, episode)| {
                frame(
                    &mut tissue,
                    FRAME * index as u64,
                    FRAME,
                    &episode.tonic,
                    Some(episode.motor),
                    &episode.effect,
                    episode.onset,
                )
            })
            .collect::<Result<_>>()?;
        let after_training = FRAME * job.training.len() as u64;
        serde_json::to_writer(
            std::io::stdout().lock(),
            &Record {
                cells,
                contacts,
                graph,
                reference,
                before,
                training,
                after: probes(&tissue, after_training, &job.probes, Probe::Prediction)?,
                tone_only: probes(&tissue, after_training, &job.probes, Probe::ToneOnly)?,
                motor_only: probes(&tissue, after_training, &job.probes, Probe::MotorOnly)?,
                cut_copy: probes(&tissue, after_training, &job.probes, Probe::CutCopy)?,
            },
        )?;
        Ok(())
    }
}

fn main() -> Result<()> {
    signed::evaluate()
}
