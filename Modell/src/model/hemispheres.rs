//! Optional initial organization of the recurrent scaffold. No route is
//! selected at run time. The resulting contacts use ordinary plasticity and
//! can develop independently, including across the initial boundaries.

use super::{
    LearningRule, Model, ModelConfig, ModelKind, Network, NeuronId, Result, SensorConfig, Synapse,
    random::shuffle,
};

/// Local contacts on a shuffled rank within each hemisphere. A layered
/// circuit closes the last layer onto the first. Clusters use one local
/// slot to reach the next cluster when at least one local slot exists.
#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum Tissue {
    Mixed,
    Layers(usize),
    Clusters(usize),
}

/// Every source keeps its number of outgoing contacts. The last `bridges`
/// slots reach the next part of a directed ring. Exact sizes allow
/// asymmetric parts. This recipe is only read at construction.
#[derive(Clone, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Hemispheres {
    pub sizes: Vec<usize>,
    pub bridges: usize,
    pub tissue: Tissue,
}

impl Hemispheres {
    pub fn balanced(cells: usize, parts: usize, bridges: usize) -> Result<Self> {
        if parts == 0 || parts > cells || (parts == 1 && bridges != 0) {
            return Err("expected nonempty hemispheres and a destination for each bridge".into());
        }
        let sizes = (0..parts)
            .map(|i| cells / parts + usize::from(i < cells % parts))
            .collect();
        Ok(Self {
            sizes,
            bridges,
            tissue: Tissue::Mixed,
        })
    }

    pub(super) fn validate_shape(&self, cells: usize) -> Result<()> {
        if self.sizes.is_empty()
            || self
                .sizes
                .iter()
                .any(|&width| width == 0 || self.bridges > width)
            || self
                .sizes
                .iter()
                .try_fold(0usize, |sum, &v| sum.checked_add(v))
                != Some(cells)
            || (self.sizes.len() == 1 && self.bridges > 0)
        {
            return Err("invalid hemisphere sizes or bridge count".into());
        }
        for &width in &self.sizes {
            self.block_width(width)?;
        }
        Ok(())
    }

    fn block_width(&self, width: usize) -> Result<usize> {
        match self.tissue {
            Tissue::Mixed => Ok(width),
            Tissue::Layers(n) | Tissue::Clusters(n) if n >= 2 && width.is_multiple_of(n) => {
                Ok(width / n)
            }
            _ => Err("each part needs evenly sized layers or clusters".into()),
        }
    }

    /// The same shuffled cells are sliced at different ranks across the
    /// matched conditions. This avoids assigning a whole visual field or
    /// the cells closest to the screen to any one part by construction.
    pub fn members(&self, cells: &[NeuronId], seed: u64) -> Result<Vec<Vec<NeuronId>>> {
        self.validate_shape(cells.len())?;
        let mut order = cells.to_vec();
        let mut rng = seed ^ 0x972d_4233_c5b6_b11e;
        shuffle(&mut order, &mut rng);
        let mut cursor = 0;
        Ok(self
            .sizes
            .iter()
            .map(|&len| {
                let part = order[cursor..cursor + len].to_vec();
                cursor += len;
                part
            })
            .collect())
    }

    pub(super) fn wire(&self, net: &mut Network, cells: &[NeuronId], seed: u64) -> Result<()> {
        let parts = self.members(cells, seed)?;
        for (i, group) in parts.iter().enumerate() {
            let next = &parts[(i + 1) % parts.len()];
            let width = group.len();
            let block = self.block_width(width)?;
            let mut rng = seed ^ 0xc922_53ed_8045_4fcb ^ (i as u64);
            let mut cross = (0..next.len()).collect::<Vec<_>>();
            shuffle(&mut cross, &mut rng);
            let mut same = (1..block).collect::<Vec<_>>();
            let mut adjacent = (0..block).collect::<Vec<_>>();
            shuffle(&mut same, &mut rng);
            shuffle(&mut adjacent, &mut rng);
            for (rank, &source) in group.iter().enumerate() {
                let slots: Vec<_> = net
                    .outgoing_synapses(source)?
                    .filter(|s| cells.binary_search(&s.post()).is_ok())
                    .map(Synapse::id)
                    .collect();
                let local = slots
                    .len()
                    .checked_sub(self.bridges)
                    .ok_or("more bridges than recurrent slots")?;
                let capacity = match self.tissue {
                    Tissue::Mixed => block - 1,
                    _ => block,
                };
                if local > capacity || self.bridges > next.len() {
                    return Err("too few distinct target cells for the requested wiring".into());
                }
                let here = (rank / block) * block;
                let following = (here + block) % width;
                for (j, id) in slots.into_iter().enumerate() {
                    let target = if j >= local {
                        next[(rank + cross[j - local]) % next.len()]
                    } else {
                        let (section, offset) = match self.tissue {
                            Tissue::Layers(_) => (following, adjacent[j]),
                            Tissue::Clusters(_) if j + 1 == local => (following, adjacent[0]),
                            _ => (here, same[j]),
                        };
                        group[section + (rank + offset) % block]
                    };
                    let prior = net.remove_synapse(id)?;
                    net.add_synapse(Synapse::new(
                        id,
                        source,
                        target,
                        prior.weight(),
                        prior.delay_us(),
                        prior.is_plastic(),
                    )?)?;
                }
            }
        }
        Ok(())
    }
}

impl Model {
    /// The layout selected at construction. Development may have changed
    /// any of its edges. Older checkpoint formats recorded only the edges.
    pub fn initial_hemispheres(&self) -> Option<&Hemispheres> {
        self.initial_hemispheres.as_ref()
    }

    /// Build a recurrent model with an alternative initial graph. Its normal
    /// checkpoint preserves both the recipe and the evolved graph.
    pub fn with_hemispheres(
        config: ModelConfig,
        sensor: SensorConfig,
        rule: LearningRule,
        layout: &Hemispheres,
    ) -> Result<Self> {
        if config.kind != ModelKind::Recurrent {
            return Err("hemispheres need a recurrent processing population".into());
        }
        Self::assemble(config, sensor, rule, Some(layout))
    }
}
