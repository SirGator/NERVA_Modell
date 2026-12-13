//! A local inhibitory relay network. Inputs are four voltages only.
//! Bits 0 and 1 are emitted motor spikes, bit 2 is the inhibitory spike.
use super::{Result, id};
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, Polarity, SimTime, Synapse, SynapseId},
    learning::NoPlasticity,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use std::io::{self, BufRead, Write};

fn circuit(coupled: bool) -> Result<Simulation<NoPlasticity>> {
    let mut net = Network::new();
    for i in 0..7 {
        let cfg = NeuronConfig {
            threshold: if (1..=4).contains(&i) { 0.00001 } else { 0.5 },
            resting_potential: 0.,
            reset_potential: 0.,
            membrane_tau_us: 300.,
            refractory_period_us: 100,
            ..Default::default()
        };
        net.add_neuron(Neuron::new(
            id(i),
            Position3D::ORIGIN,
            if i == 0 {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            },
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
    }
    for i in 0..4 {
        net.add_synapse(Synapse::new(
            SynapseId(i as u64),
            id(1 + i),
            id(5 + i % 2),
            Weight::new(1.)?,
            10,
            false,
        )?)?;
    }
    if coupled {
        for j in 0..2 {
            net.add_synapse(Synapse::new(
                SynapseId((4 + j) as u64),
                id(0),
                id(1 + j),
                Weight::new(4.)?,
                10,
                false,
            )?)?;
        }
    }
    Ok(Simulation::new(
        net,
        NoPlasticity,
        RuntimeConfig::default(),
        1024.,
    )?)
}

fn choose(measurements: &[[f32; 4]], coupled: bool) -> Result<Vec<u8>> {
    if measurements.is_empty() || measurements.len() > 4096 {
        return Err("invalid length".into());
    }
    let mut sim = circuit(coupled)?;
    let mut result = Vec::new();
    for (i, &[a, b, c, d]) in measurements.iter().enumerate() {
        if [a, b, c, d].iter().any(|v| !(0.0..=2.0).contains(v)) {
            return Err("invalid voltage".into());
        }
        let at = (i as u64 + 1) * 50_000;
        sim.schedule_external_input(SimTime(at), id(0), c + d)?;
        for (j, pulse) in [a - b, b - a, c - d, d - c].into_iter().enumerate() {
            sim.schedule_external_input(SimTime(at + 10), id(j + 1), pulse)?;
        }
        sim.run_until(SimTime(at + 20))?;
        let fired =
            |j, t| u8::from(sim.network().neuron(id(j)).unwrap().last_spike() == Some(SimTime(t)));
        result.push(fired(5, at + 20) + 2 * fired(6, at + 20) + 4 * fired(0, at));
    }
    Ok(result)
}

pub(crate) fn run() -> Result<()> {
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let inputs: Vec<[f32; 4]> = serde_json::from_str(&line?)?;
        let result = [choose(&inputs, true)?, choose(&inputs, false)?];
        serde_json::to_writer(&mut out, &result)?;
        writeln!(out)?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn inhibition_preserves_the_exception_and_releases_the_next_rule() -> Result<()> {
        let v = [
            [1., 0., 0., 0.],
            [1., 0., 0.4, 0.6],
            [1., 0., 0., 0.],
            [0., 0., 0., 0.],
        ];
        assert_eq!(choose(&v, true)?, [1, 6, 1, 0]);
        assert_eq!(choose(&v, false)?, [1, 7, 1, 0]);
        Ok(())
    }
    #[test]
    fn supports_other_polarity_and_exact_ties() -> Result<()> {
        let v = [
            [0.125, 1., 0.9, 0.1],
            [0., 1., 0., 0.],
            [1., 1., 0., 0.],
            [1., 0., 0.5, 0.5],
        ];
        assert_eq!(choose(&v, true)?, [5, 2, 0, 4]);
        Ok(())
    }
}
