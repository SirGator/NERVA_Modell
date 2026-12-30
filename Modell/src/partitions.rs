//! CLI options for the initial recurrent graph. No per-step routing.

use nerva_qemu::Result;
use nerva_vm::model::{
    Model,
    hemispheres::{Hemispheres, Tissue},
};
use serde_json::{Value, json};
use std::collections::BTreeMap;

#[derive(Default)]
pub(super) struct Options {
    parts: Option<usize>,
    sizes: Option<Vec<usize>>,
    bridges: Option<usize>,
    tissue: Option<Tissue>,
}

impl Options {
    pub fn set(&mut self, flag: &str, value: &str) -> Result<()> {
        match flag {
            "--hemispheres" if self.parts.is_none() && self.sizes.is_none() => {
                self.parts = Some(value.parse()?)
            }
            "--hemisphere-sizes" if self.parts.is_none() && self.sizes.is_none() => {
                self.sizes = Some(
                    value
                        .split(',')
                        .map(str::parse)
                        .collect::<std::result::Result<_, _>>()?,
                );
            }
            "--bridges" if self.bridges.is_none() => self.bridges = Some(value.parse()?),
            "--layers" if self.tissue.is_none() => {
                self.tissue = Some(Tissue::Layers(value.parse()?))
            }
            "--clusters" if self.tissue.is_none() => {
                self.tissue = Some(Tissue::Clusters(value.parse()?))
            }
            _ => return Err(format!("conflicting or repeated partition option {flag}").into()),
        }
        Ok(())
    }

    pub fn build(self, cells: usize) -> Result<Option<Hemispheres>> {
        let parts = self.parts.or_else(|| self.sizes.as_ref().map(Vec::len));
        let Some(n) = parts else {
            if self.tissue.is_some() || self.bridges.is_some() {
                return Err("select --hemispheres or --hemisphere-sizes first".into());
            }
            return Ok(None);
        };
        let mut plan = Hemispheres::balanced(cells, n, self.bridges.unwrap_or(usize::from(n > 1)))?;
        if let Some(sizes) = self.sizes {
            if sizes.contains(&0)
                || sizes.iter().try_fold(0usize, |x, &v| x.checked_add(v)) != Some(cells)
            {
                return Err("positive --hemisphere-sizes must sum to --processing".into());
            }
            plan.sizes = sizes;
        }
        plan.tissue = self.tissue.unwrap_or(Tissue::Mixed);
        Ok(Some(plan))
    }
}

/// Report actual connections so that subsequent development is visible,
/// including contacts that no longer follow the construction recipe.
pub(super) fn counts(model: &Model, plan: &Hemispheres) -> Result<Value> {
    let groups = plan.members(model.processing_ids(), model.config().seed)?;
    let owner: BTreeMap<_, _> = groups
        .iter()
        .enumerate()
        .flat_map(|(i, g)| g.iter().map(move |&id| (id, i)))
        .collect();
    let mut local = vec![0usize; groups.len()];
    let mut external = local.clone();
    let mut incoming = local.clone();
    for (&cell, &i) in &owner {
        for edge in model.network().outgoing_synapses(cell)? {
            if edge.is_enabled()
                && let Some(&j) = owner.get(&edge.post())
            {
                if i == j {
                    local[i] += 1;
                } else {
                    external[i] += 1;
                    incoming[j] += 1;
                }
            }
        }
    }
    Ok(json!({"local":local,"outgoing":external,"incoming":incoming}))
}

pub(super) fn describe(model: &Model, plan: Option<&Hemispheres>) -> Result<Value> {
    let rule = if model
        .diagnostic_learning_rule()
        .three_factor_config()
        .is_some()
    {
        "ThreeFactor"
    } else {
        "PairStdp"
    };
    let mut report = json!({
        "config":model.config(),"sensor":model.sensor_config(),
        "neurons":model.network().neuron_count(),"contacts":model.network().synapse_count(),
        "core_contacts":model.core_synapse_count(),"learning_rule":rule,
        "hemispheres":plan,
    });
    if let Some(plan) = plan {
        report["connections"] = counts(model, plan)?;
    }
    Ok(report)
}
