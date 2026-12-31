//! Replay Ecount once, then vary relative timing on fixed local histories.
//! The shifted copies never publish a weight to the network.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::core::{NeuronId, Polarity, SimTime, SynapseId};
use nerva::learning::centered::{CenteredDynamics, Contact, VoltageMean};
use nerva::primitives::Weight;
use nerva::runtime::ObservationEvent;
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{
    Model, WINDOW_US,
    intrinsic::{Arm, Branch},
};
use serde::Deserialize;
use serde_json::json;
use std::collections::BTreeMap;
use std::io;
use std::path::PathBuf;

const N: usize = 1000;
const ETA: f32 = 0.01;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    source: PathBuf,
    expected: PathBuf,
    start: u64,
    inhibition: Option<f32>,
    inputs: Vec<protocol::Input>,
}

struct Trace {
    id: SynapseId,
    target: NeuronId,
    arrivals: f32,
    voltage: Option<VoltageMean>,
    samples: Vec<(f32, f32)>,
}

fn rule() -> Result<CenteredDynamics> {
    Ok(CenteredDynamics::new(
        WINDOW_US as f32,
        2_000_000.,
        Some(200_000.),
        ETA,
        Weight::new(2.)?,
    )?)
}

fn replay(plan: &Plan, filter: &CenteredDynamics) -> Result<(Model, Vec<Trace>)> {
    let mut m = Model::load_checkpoint(&plan.source)?;
    if plan.inputs.len() != N || m.next_observation_us() != plan.start * WINDOW_US + 1 {
        return Err("wrong duration or starting clock".into());
    }
    let mut branch = Branch::start(&mut m, Arm::Ecount)?;
    let mut traces = BTreeMap::new();
    for s in m.network().synapses().filter(|s| {
        s.is_enabled()
            && s.pre().0 < 256
            && (256..512).contains(&s.post().0)
            && s.weight().get() == 0.
    }) {
        if !s.is_plastic()
            || m.network()
                .neuron(s.pre())
                .ok_or("missing source")?
                .polarity()
                != Polarity::Excitatory
        {
            return Err("expected plastic, excitatory visual input".into());
        }
        traces.insert(
            s.id(),
            Trace {
                id: s.id(),
                target: s.post(),
                arrivals: 0.,
                voltage: None,
                samples: Vec::with_capacity(N),
            },
        );
    }
    if traces.is_empty() {
        return Err("no null cohort".into());
    }
    for input in &plan.inputs {
        input.apply_feedback(&mut m, plan.inhibition)?;
        let frame = Frame::read_ppm(&input.frame)?;
        let (step, _) = branch.step(&mut m, &frame, |event| {
            if let ObservationEvent::SynapticArrival { synapse_id, .. } = event
                && let Some(trace) = traces.get_mut(synapse_id)
            {
                trace.arrivals += 1.;
            }
        })?;
        for trace in traces.values_mut() {
            let mut cell = m
                .network()
                .neuron(trace.target)
                .ok_or("missing target")?
                .clone();
            cell.advance_to(SimTime(step.end_us))?;
            let u = (0.5 + 0.5 * cell.membrane_potential() / cell.threshold()).clamp(0., 1.);
            let residual = trace
                .voltage
                .get_or_insert(VoltageMean::new(u)?)
                .observe(filter, u)?;
            let n = std::mem::take(&mut trace.arrivals);
            trace.samples.push((n / (1. + n), residual));
        }
    }
    let expected = Model::load_checkpoint(&plan.expected)?;
    if !expected.same_replay_state(&m)
        || branch
            != Branch::load(
                &expected,
                &plan.expected.with_file_name("branch.bin"),
                Arm::Ecount,
            )?
    {
        return Err("replay or learning state changed".into());
    }
    Ok((m, traces.into_values().collect()))
}

#[derive(Default)]
struct Balance {
    sum: f64,
    signed: f64,
    bounds: f64,
    positive: usize,
    above: usize,
}

// Use the original first input and update the very same single-contact filter
// for every cyclic displacement. Average evidence at each time before testing
// the constant-residual identity. Weights do not enter the stored histories.
fn shifts(
    samples: &[(f32, f32)],
    expected: Weight,
    filter: &CenteredDynamics,
    totals: &mut [Balance],
) -> Result<(f64, f64)> {
    let n = samples.len();
    let mut displaced_sum = 0.;
    if n < 2 || totals.len() != n {
        return Err("missing histories".into());
    }
    let avg = samples.iter().map(|s| f64::from(s.1)).sum::<f64>() / n as f64;
    let mut means = vec![0f64; n];
    for (shift, result) in totals.iter_mut().enumerate() {
        let mut state = Contact::new(samples[0].0)?;
        let mut w = Weight::new(0.)?;
        for (t, &(x, _)) in samples.iter().enumerate() {
            let next = filter.advance(
                &mut state,
                x,
                samples[(t + shift) % n].1,
                Polarity::Excitatory,
                1.,
                w,
            )?;
            let e = f64::from(state.evidence());
            means[t] += e;
            result.signed += f64::from(ETA) * e;
            result.bounds += f64::from(ETA) * e.abs() * (1. - f64::from(w.get()));
            w = next;
        }
        if shift == 0 && w != expected {
            return Err("failed to reproduce unshifted weight".into());
        }
        if shift > 0 {
            displaced_sum += f64::from(w.get());
        }
        result.positive += usize::from(w.get() > 0.);
        result.above += usize::from(w.get() >= 0.01);
        result.sum += f64::from(w.get());
    }
    let mut control = Contact::new(samples[0].0)?;
    let mut residual = 0f64;
    for (t, &(x, _)) in samples.iter().enumerate() {
        filter.advance(
            &mut control,
            x,
            avg as f32,
            Polarity::Excitatory,
            0.,
            Weight::new(0.)?,
        )?;
        residual = residual.max((means[t] / n as f64 - f64::from(control.evidence())).abs());
    }
    Ok((residual, displaced_sum / (n - 1) as f64))
}

fn main() -> Result<()> {
    let plan: Plan = serde_json::from_reader(io::stdin().lock())?;
    let filter = rule()?;
    let (m, traces) = replay(&plan, &filter)?;
    let mut totals: Vec<_> = (0..N).map(|_| Balance::default()).collect();
    let mut error = 0f64;
    let mut cohort = vec![];
    let mut displaced = vec![];
    for trace in traces {
        let w = m
            .network()
            .synapse(trace.id)
            .ok_or("lost contact")?
            .weight();
        cohort.push((trace.id.0, w.get()));
        let (diff, avg) = shifts(&trace.samples, w, &filter, &mut totals)?;
        displaced.push((trace.id.0, avg));
        error = error.max(diff);
    }
    let values: Vec<_> = totals
        .iter()
        .map(|r| (r.sum, r.signed, r.bounds, r.positive, r.above))
        .collect();
    println!(
        "{}",
        json!({"framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),"cohort":cohort,"max_error":error,"shifts":values,"displaced":displaced})
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_a_timed_positive_product_opens_a_zero_contact() -> Result<()> {
        let mut totals = [Balance::default(), Balance::default()];
        let filter = rule()?;
        let (err, avg) = shifts(
            &[(0., 1.), (1., 0.)],
            Weight::new(0.)?,
            &filter,
            &mut totals,
        )?;
        assert!(err < 1e-6);
        assert_eq!(avg, totals[1].sum);
        assert_eq!(totals[0].positive, 0);
        assert!(totals[1].sum > 0.);
        assert!(
            shifts(
                &[(0., 0.), (1., 1.)],
                Weight::new(0.)?,
                &filter,
                &mut totals
            )
            .is_err()
        );
        Ok(())
    }
}
