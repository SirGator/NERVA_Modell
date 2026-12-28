//! Mark pre-existing edges before experience. Interventions are applied
//! after all learning and never inspect a stimulus or an expected answer.
use super::{Model, Polarity, Result, SynapseId, TokenPorts};
use std::fs::File;
use std::io::{BufWriter, Write};

pub(super) struct Competition {
    mask: u8,
    out: BufWriter<File>,
}

pub(super) fn incoming(model: &Model, ports: &TokenPorts) -> [Vec<SynapseId>; 3] {
    let graph = model.network();
    let mut groups = [vec![], vec![], vec![]];
    for synapse in graph
        .synapses()
        .filter(|s| ports.outputs().contains(&s.post()))
    {
        let source = synapse.pre();
        let inhibitory = graph.neuron(source).unwrap().polarity() == Polarity::Inhibitory;
        let group = if ports.inputs().contains(&source) || ports.outputs().contains(&source) {
            assert!(!inhibitory);
            2
        } else {
            usize::from(inhibitory)
        };
        groups[group].push(synapse.id());
    }
    groups
}

impl Competition {
    pub(super) fn new(mask: u8, path: &str) -> Result<Self> {
        if mask > 7 {
            return Err("invalid source mask".into());
        }
        let mut out = BufWriter::new(File::create_new(path)?);
        writeln!(
            out,
            "seed\tswap\tarm\tmask\texcitatory\tinhibitory\tports\tblocked\tcancelled"
        )?;
        Ok(Self { mask, out })
    }

    pub(super) fn apply(
        &mut self,
        seed: u64,
        swap: usize,
        arm: &str,
        model: &mut Model,
        old: &[Vec<SynapseId>; 3],
    ) -> Result<()> {
        let blocked: Vec<_> = old
            .iter()
            .enumerate()
            .filter(|(index, _)| self.mask & (1 << index) != 0)
            .flat_map(|(_, group)| group.iter().copied())
            .collect();
        let cancelled = if blocked.is_empty() {
            0
        } else {
            model.diagnostic_block_synapses(&blocked)?
        };
        let [e, i, p] = old.each_ref().map(Vec::len);
        writeln!(
            self.out,
            "{seed}\t{swap}\t{arm}\t{}\t{e}\t{i}\t{p}\t{}\t{cancelled}",
            self.mask,
            blocked.len()
        )?;
        self.out.flush()?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{VisualParameters, with_visual_parameters};
    use std::collections::BTreeSet;

    #[test]
    fn sources_partition_native_incoming_edges_without_changing_the_ports() -> Result<()> {
        let (model, ports) =
            with_visual_parameters(15071, true, true, 4, VisualParameters::default())?;
        let native = incoming(&model, &ports);
        let all: BTreeSet<_> = native.iter().flatten().copied().collect();
        assert_eq!(native.iter().map(Vec::len).sum::<usize>(), all.len());
        assert_eq!(
            ports
                .outputs()
                .iter()
                .map(|&id| model.network().incoming_synapse_ids(id).len())
                .sum::<usize>(),
            all.len()
        );
        assert!(native[2].len() >= 4);
        for id in ports.outputs() {
            assert!(
                native[2]
                    .iter()
                    .any(|&s| model.network().synapse(s).unwrap().post() == *id)
            );
        }
        Ok(())
    }
}
