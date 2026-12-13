//! Two local readouts of early activity. Each pair of signed contacts sees
//! a later teaching event, once for the early and once for the revised choice.
//! Both the error estimate and the expected change are available at recall.
//! Only the environment knows the second view and teacher before that point.
use super::{Contact, LIMIT, Polarity, Readout, Result, SimTime, cell, validate};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

const PRIOR: f32 = 24.;
const CLASSES: usize = 60;

#[derive(Default, Serialize, Deserialize, Clone, Copy)]
#[serde(deny_unknown_fields)]
struct Evidence {
    total: u32,
    error: u32,
    repair: u32,
    harm: u32,
}

impl Evidence {
    fn connect(&self, i: usize, n: usize, row: &mut Vec<Contact>) -> Result<()> {
        if self.total > 100_000_000
            || self.error > self.total
            || self.repair > self.error
            || self.harm > self.total - self.error
        {
            return Err("impossible evidence".into());
        }
        let norm = self.total as f32 + PRIOR;
        if row.is_empty() {
            row.push(Contact::new(i, 0, n, 2)?);
            row.push(Contact::new(i, 1, n, 2)?);
        }
        row[0]
            .plus
            .set_weight(super::Weight::new(self.repair as f32 / norm)?)?;
        row[0]
            .minus
            .set_weight(super::Weight::new(self.harm as f32 / norm)?)?;
        row[1].publish(self.error as f32 / norm)?;
        Ok(())
    }
}

type Lesson = (Vec<usize>, Option<usize>, Option<usize>, usize);

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Request {
    inputs: usize,
    #[serde(default)]
    prior: Option<Vec<Evidence>>,
    #[serde(default)]
    lessons: Vec<Lesson>,
    #[serde(default)]
    probes: Vec<Vec<usize>>,
}

pub(super) fn run(r: Request) -> Result<Value> {
    let n = r.inputs;
    if r.lessons.len() + r.probes.len() > LIMIT || r.prior.as_ref().is_some_and(|v| v.len() != n) {
        return Err("invalid forecast history".into());
    }
    let mut net = Readout::new(n, 2)?;
    let mut history = r.prior.unwrap_or_else(|| vec![Evidence::default(); n]);
    for (i, e) in history.iter().enumerate() {
        e.connect(i, n, &mut net.rows[i])?;
    }
    let mut repair = cell(2 * n + 2, Polarity::Excitatory, 1.5)?;
    let mut harm = cell(2 * n + 3, Polarity::Excitatory, 1.5)?;
    let mut before = Vec::new();
    for (cue, early, later, teach) in r.lessons {
        if early
            .into_iter()
            .chain(later)
            .chain([teach])
            .any(|i| i >= CLASSES)
        {
            return Err("invalid forecast category".into());
        }
        // The sensory volley and readout precede both outcome comparisons.
        before.push(net.present(&cue)?);
        let wrong = early != Some(teach);
        let revised = later == Some(teach);
        let now = SimTime(net.clock + 20);
        let good = repair
            .integrate_input(now, f32::from(wrong) + f32::from(revised))?
            .is_some();
        let bad = harm
            .integrate_input(now, f32::from(!wrong) + f32::from(!revised))?
            .is_some();
        if good != (wrong && revised) || bad != (!wrong && !revised) {
            return Err("incorrect coincidence".into());
        }
        for i in cue {
            let e = &mut history[i];
            e.total += 1;
            e.error += u32::from(wrong);
            e.repair += u32::from(good);
            e.harm += u32::from(bad);
            e.connect(i, n, &mut net.rows[i])?;
        }
    }
    let mut readings = Vec::with_capacity(r.probes.len());
    for cue in r.probes {
        validate(&cue, n)?;
        readings.push(net.present(&cue)?);
    }
    Ok(json!({"state":history,"before":before,"currents":readings}))
}

#[cfg(test)]
mod tests {
    use super::*;
    fn action(v: Value) -> Result<Value> {
        run(serde_json::from_value(v)?)
    }

    #[test]
    fn useful_and_harmful_revisions_are_different_from_mistakes() -> Result<()> {
        let r = action(
            json!({"inputs":3,"lessons":[[[0],0,1,1],[[1],0,1,0],[[2],1,2,0]],
            "probes":[[0],[1],[2],[0,1]]}),
        )?;
        let p = 1f32 / 25.;
        assert_eq!(r["before"], json!([[0., 0.], [0., 0.], [0., 0.]]));
        assert_eq!(r["currents"], json!([[p, p], [-p, 0.], [0., p], [0., p]]));
        let copy = action(json!({"inputs":3,"prior":r["state"],"probes":[[1],[0]]}))?;
        assert_eq!(copy["state"], r["state"]);
        assert_eq!(copy["currents"], json!([[-p, 0.], [p, p]]));
        Ok(())
    }

    #[test]
    fn same_prefix_is_independent_of_future_teacher() -> Result<()> {
        let a = action(json!({"inputs":2,"lessons":[[[0],null,1,1],[[0,1],0,1,0]]}))?;
        let b = action(json!({"inputs":2,"lessons":[[[0],null,1,1],[[0,1],0,1,1]]}))?;
        assert_eq!(a["before"], b["before"]);
        assert_ne!(a["state"], b["state"]);
        Ok(())
    }

    #[test]
    fn reject_corrupted_or_injected_observations() {
        for r in [
            json!({"inputs":1,"prior":[{"total":1,"repair":0,"error":1,"harm":1}]}),
            json!({"inputs":1,"lessons":[[[0],0,60,0]]}),
            json!({"inputs":1,"probes":[[0,0]]}),
            json!({"inputs":1,"probes":[[0]],"truth":[0]}),
            json!({"inputs":1,"prior":[]}),
        ] {
            assert!(action(r).is_err());
        }
    }
}
