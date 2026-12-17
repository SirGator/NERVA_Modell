use super::*;

const FACTORS: [u32; 3] = [1000, 875, 750];
const FRAMES: [u64; 5] = [1, 12, 24, 36, 48];

fn apply_gain(tissue: &mut Tissue, projection: &Projection, per_mille: u32) -> Result<()> {
    if !FACTORS.contains(&per_mille) || tissue.learning_enabled() {
        return Err("invalid gain or live treatment".into());
    }
    if per_mille == 1000 {
        return Ok(());
    }
    let factor = per_mille as f32 / 1000.;
    let edits = projection
        .contacts
        .iter()
        .map(|&(id, _)| -> Result<_> {
            let w = tissue
                .network()
                .synapse(id)
                .ok_or("lost projection")?
                .weight();
            Ok((id, Weight::new(w.get() * factor)?))
        })
        .collect::<Result<Vec<_>>>()?;
    tissue.set_synapse_weights(&edits)?;
    Ok(())
}

pub(crate) fn run() -> Result<()> {
    let seed = std::env::args().nth(1).ok_or("expected seed")?.parse()?;
    let mut parent = Agent::new(seed, Mode::Joint, Competition::ShortEarly)?;
    let projection = Projection::new(&parent.tissue, seed)?;
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let path: PathBuf = serde_json::from_str(&line?)?;
        let rgb = regular(&path, Grid::rgb_bytes(1280, 800)? as u64)?;
        let mut result = json!({});
        if parent.clock == 0 {
            result["delays"] = json!(&projection.contacts);
        }
        if FRAMES.contains(&(parent.clock + 1)) {
            parent.validate()?;
            projection.check_boundary(&parent.tissue)?;
            let before = postcard::to_stdvec(&parent)?;
            for (name, spread) in [("flat", false), ("spread", true)] {
                for factor in FACTORS {
                    let mut copy = projection.frozen(&parent, false, spread)?;
                    apply_gain(&mut copy.tissue, &projection, factor)?;
                    result["arms"][format!("{name}_{factor}")] = probe(copy, &projection, &rgb)?;
                }
            }
            if before != postcard::to_stdvec(&parent)? {
                return Err("changed learning branch".into());
            }
            result["checkpoint"] = json!(digest(&before));
        }
        result["live"] = parent.observe(&rgb, 1280, 800, false)?;
        writeln!(out, "{result}")?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_selected_weights_change_on_frozen_copies() -> Result<()> {
        let mut parent = Agent::new(171, Mode::Joint, Competition::ShortEarly)?;
        let projection = Projection::new(&parent.tissue, 171)?;
        assert!(apply_gain(&mut parent.tissue, &projection, 875).is_err());
        let plan: BTreeMap<_, _> = projection.contacts.iter().copied().collect();
        for factor in FACTORS {
            let mut clone = projection.frozen(&parent, false, true)?;
            apply_gain(&mut clone.tissue, &projection, factor)?;
            for edge in parent.tissue.network().synapses() {
                let current = clone.tissue.network().synapse(edge.id()).unwrap();
                let scale = if plan.contains_key(&edge.id()) {
                    factor as f32 / 1000.
                } else {
                    1.
                };
                assert_eq!(current.weight().get(), edge.weight().get() * scale);
                assert_eq!(
                    current.delay_us(),
                    plan.get(&edge.id()).copied().unwrap_or(edge.delay_us())
                );
            }
        }
        Ok(())
    }
}
