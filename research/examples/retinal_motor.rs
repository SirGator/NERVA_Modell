//! H274. Replay a frozen motor bank one window at a time.
//! No images, trial numbers, text, target channels or expected outcomes.
use nerva::core::{Neuron, SimTime};
use nerva_qemu::Result;
use serde::Deserialize;
use std::io::{self, BufRead, Write};

const P: usize = 29;
const STEPS: usize = 32;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Start {
    tick: u64,
    motor: Vec<Neuron>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Window {
    arrivals: [[u32; P]; STEPS],
    enabled: [bool; P],
    inhibited: bool,
}

fn motor_input(
    cell: &mut Neuron,
    at: SimTime,
    arrivals: u32,
    relay: u32,
    inhibition: u32,
) -> Result<bool> {
    let pos = arrivals as f32 * 0.01875 + relay as f32 * 0.65;
    if inhibition != 0 {
        // Preserve the full inhibitory arrival even when excitation cancels it.
        let neg = 0.65;
        Ok(cell
            .integrate_input_with_components(at, pos - neg, pos + neg, neg)?
            .is_some())
    } else {
        Ok(arrivals + relay > 0 && cell.integrate_input(at, pos)?.is_some())
    }
}

fn main() -> Result<()> {
    let mut lines = io::stdin().lock().lines();
    let mut output = io::stdout().lock();
    while let Some(line) = lines.next() {
        let Start {
            mut tick,
            mut motor,
        } = serde_json::from_str(&line?)?;
        assert_eq!(motor.len(), P);
        for packet in lines.by_ref() {
            let text = packet?;
            if text.is_empty() {
                break;
            }
            let w: Window = serde_json::from_str(&text)?;
            let mut spikes = [[0u8; P]; STEPS];
            for (step, row) in spikes.iter_mut().enumerate() {
                tick += 1;
                for (i, cell) in motor.iter_mut().enumerate() {
                    let relay = u32::from(w.enabled[i] && (1..=8).contains(&step));
                    let arrivals = w.arrivals[step][i];
                    assert!(arrivals <= 256);
                    row[i] = u8::from(motor_input(
                        cell,
                        SimTime(tick * 10_000),
                        arrivals,
                        relay,
                        u32::from(w.inhibited),
                    )?);
                }
            }
            serde_json::to_writer(&mut output, &spikes)?;
            writeln!(output)?;
            output.flush()?;
        }
    }
    Ok(())
}
