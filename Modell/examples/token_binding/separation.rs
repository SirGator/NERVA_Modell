//! Immutable observation of the existing event-driven sensory network.
use super::{Model, Result, SimTime, TokenPorts, read_spike_traces};
use nerva::core::{NeuronId, NeuronRole, Polarity};
use std::io::Write;

pub(super) struct Observation<'a> {
    ids: Vec<NeuronId>,
    before: Vec<u64>,
    stream: &'a mut dyn Write,
}

impl<'a> Observation<'a> {
    pub(super) fn start(
        model: &Model,
        ports: &TokenPorts,
        seed: u64,
        swap: usize,
        arm: &str,
        stream: &'a mut dyn Write,
    ) -> Result<Self> {
        let graph = model.network();
        let mut ids = Vec::new();
        let mut groups = Vec::new();
        for n in graph.neurons() {
            let group = match n.role() {
                Some(NeuronRole::Sensory) => 0,
                Some(NeuronRole::Processing) if ports.inputs().contains(&n.id()) => 5,
                Some(NeuronRole::Processing) if ports.outputs().contains(&n.id()) => 6,
                Some(NeuronRole::Processing) => {
                    let direct = graph.incoming_synapse_ids(n.id()).iter().any(|&id| {
                        let pre = graph.synapse(id).unwrap().pre();
                        graph.neuron(pre).unwrap().role() == Some(NeuronRole::Sensory)
                    });
                    (if direct { 1 } else { 3 }) + u8::from(n.polarity() == Polarity::Inhibitory)
                }
                _ => continue,
            };
            ids.push(n.id());
            groups.push(group);
        }
        assert_eq!(
            groups.iter().filter(|&&g| g > 0).count(),
            model.processing_ids().len()
        );
        stream.write_all(b"NVPOP01\n")?;
        stream.write_all(&seed.to_le_bytes())?;
        stream.write_all(&[u8::try_from(swap)?, u8::from(arm == "base")])?;
        stream.write_all(&u32::try_from(ids.len())?.to_le_bytes())?;
        for id in &ids {
            stream.write_all(&id.get().to_le_bytes())?;
        }
        stream.write_all(&groups)?;
        Ok(Self {
            before: vec![0; ids.len()],
            ids,
            stream,
        })
    }

    pub(super) fn before(&mut self, model: &Model) {
        for (&id, count) in self.ids.iter().zip(&mut self.before) {
            *count = model.network().neuron(id).unwrap().spike_count();
        }
    }

    pub(super) fn after(&mut self, model: &Model, now: SimTime) -> Result<()> {
        for (&id, &count) in self.ids.iter().zip(&self.before) {
            let end = model.network().neuron(id).unwrap().spike_count();
            let delta = end
                .checked_sub(count)
                .ok_or("cumulative spike count decreased")?;
            self.stream
                .write_all(&u16::try_from(delta)?.to_le_bytes())?;
        }
        for value in read_spike_traces(model.network(), &self.ids, now)? {
            if !value.is_finite() {
                return Err("nonfinite trace".into());
            }
            self.stream.write_all(&value.to_le_bytes())?;
        }
        Ok(())
    }
}
