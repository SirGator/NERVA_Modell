//! Validate the binned model against NERVA's serial scheduler. Only the visual
//! and copy impulses are supplied externally to the reference core. NERVA owns
//! all recurrent transmissions, simultaneous arrivals and learning order.
use super::*;
use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network as Graph, SynapseId},
    learning::PairStdp,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use std::fs;

const N: usize = 4096;
const WIDTH: usize = N / AREAS;
const SEED: u64 = 71;

fn reference(initial: &[Cell]) -> Result<Simulation<PairStdp>> {
    let mut graph = Graph::new();
    for i in 0..N {
        graph.add_neuron(Neuron::new(
            NeuronId(i as u64),
            Position3D::ORIGIN,
            if i % 5 == 0 {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            },
            None,
            NeuronConfig {
                resting_potential: 0.,
                reset_potential: 0.,
                threshold: 1.,
                membrane_tau_us: 20_000.,
                refractory_period_us: 5_000,
                activity_trace_tau_us: 50_000.,
                intrinsic: Default::default(),
            },
            SimTime::ZERO,
        )?)?;
    }
    // Independent circular indexing. Coincident positions make attenuation 1.
    let long = WIDTH + 17;
    for (i, cell) in initial.iter().enumerate() {
        for (k, offset) in [N - 1, 1, N - long, long].into_iter().enumerate() {
            graph.add_synapse(Synapse::new(
                SynapseId((4 * i + k) as u64),
                NeuronId(((i + offset) % N) as u64),
                NeuronId(i as u64),
                Weight::new(cell.plastic.weights[k])?,
                10_000,
                true,
            )?)?;
        }
    }
    let rule = PairStdp::new(&LearningConfig {
        a_plus: 0.0001,
        a_minus: 0.00012,
        tau_plus_us: 20_000.,
        tau_minus_us: 20_000.,
        min_weight: 0.,
        max_weight: 2.,
        ..LearningConfig::default()
    });
    Ok(Simulation::new(graph, rule, RuntimeConfig::default(), 1.)?)
}

fn check_core(
    sim: &mut Simulation<PairStdp>,
    compact: &mut Network,
    tick: u32,
    vision: [u8; V],
    copy: [bool; 2],
    bin: &Value,
) -> Result<Vec<u8>> {
    let at = SimTime(u64::from(tick) * 10_000);
    for i in 0..N {
        let bits = code(i, SEED);
        let gain = 0.65 + ((bits >> 8) & 65535) as f32 * (0.7 / 65536.);
        for _ in 0..vision[(bits & 255) as usize] {
            sim.schedule_external_input(at, NeuronId(i as u64), gain)?;
        }
        if i % WIDTH < 32 && copy[i % 2] {
            sim.schedule_external_input(at, NeuronId(i as u64), 0.9)?;
        }
    }
    let previous: Vec<_> = sim
        .network()
        .neurons()
        .map(|n| n.numerical_state().last_spike_time)
        .collect();
    sim.run_until(at)?;
    let mut spikes = vec![0u8; N];
    let mut routes = [0u32; AREAS * AREAS];
    let (mut up, mut down, mut movement) = (0u32, 0u32, 0f64);
    for event in sim.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(spike) => {
                assert_eq!(spike.time, at);
                spikes[spike.neuron_id.0 as usize] += 1;
            }
            ObservationEvent::SynapticArrival { source, target, .. } => {
                routes[(source.0 as usize / WIDTH) * AREAS + target.0 as usize / WIDTH] += 1;
            }
            ObservationEvent::WeightChanged {
                old_weight,
                new_weight,
                ..
            } => {
                let delta = f64::from(new_weight.get()) - f64::from(old_weight.get());
                up += u32::from(delta > 0.);
                down += u32::from(delta < 0.);
                movement += delta.abs();
            }
            _ => {}
        }
    }
    assert_eq!(bin["increase"], up);
    assert_eq!(bin["decrease"], down);
    assert_eq!(bin["movement"], movement);
    assert_eq!(bin["traffic"], json!(routes.as_slice()));
    for (r, slice) in spikes.chunks_exact(WIDTH).enumerate() {
        assert_eq!(
            bin["core"][r],
            slice.iter().copied().map(u32::from).sum::<u32>()
        );
    }
    let batch = Batch {
        model: &compact.kernel,
        tick,
        seed: SEED,
        previous: &compact.previous,
        vision: &vision,
        copy,
    };
    thread::scope(|s| {
        for (r, (cells, out)) in compact
            .cells
            .chunks_mut(WIDTH)
            .zip(compact.next.chunks_mut(WIDTH))
            .enumerate()
        {
            let b = &batch;
            s.spawn(move || integrate_region(r * WIDTH, cells, out, b));
        }
    });
    std::mem::swap(&mut compact.previous, &mut compact.next);
    let mut edges = sim.network().synapses();
    for (i, neuron) in sim.network().neurons().enumerate() {
        let cell = compact.cells[i];
        let state = neuron.numerical_state();
        assert_eq!(compact.previous[i], spikes[i], "spike at {tick}/{i}");
        let actual = [cell.voltage, cell.activity, cell.input];
        let expected = [
            state.membrane_potential,
            state.activity_trace,
            state.input_trace,
        ];
        assert_eq!(
            actual.map(f32::to_bits),
            expected.map(f32::to_bits),
            "traces at {tick}/{i}"
        );
        assert_eq!(u64::from(cell.count), state.spike_count);
        assert_eq!(u64::from(cell.updated) * DT, state.last_update.0);
        assert_eq!(u64::from(cell.last) * DT, state.last_spike_time);
        assert_eq!(u32::from(cell.last != 0), state.last_spike_valid);
        let age = |last: u64, delay: u64| {
            if last == 0 {
                10
            } else {
                (1 + (at.0 - last - delay) / DT).min(10) as u32
            }
        };
        assert_eq!(cell.plastic.clock() >> 20, age(state.last_spike_time, 0));
        for (k, weight) in cell.plastic.weights.into_iter().enumerate() {
            let edge = edges.next().unwrap();
            assert_eq!(edge.post(), neuron.id());
            let source = edge.pre().0 as usize;
            let latest = if source % 5 == 0 { 0 } else { previous[source] };
            assert_eq!(
                (cell.plastic.clock() >> (k * 5)) & 31,
                age(latest, edge.delay_us())
            );
            assert_eq!(
                weight.to_bits(),
                edge.weight().get().to_bits(),
                "weight at {tick}/{i}/{k}"
            );
        }
    }
    assert!(edges.next().is_none());
    Ok(spikes)
}

#[test]
fn serial_nerva_matches_parallel_batches() -> Result<()> {
    let mut runner = Network::start(N, SEED, None)?;
    let mut compact = Network::start(N, SEED, None)?;
    let mut sim = reference(&runner.cells)?;
    let mut poisson = PoissonSensoryTransducer::new(SEED);
    let mut sensory = (0..V).map(neuron).collect::<Result<Vec<_>>>()?;
    let mut copies = [neuron(V + N + 2)?, neuron(V + N + 3)?];
    let mut motor = [neuron(V + N)?, neuron(V + N + 1)?];
    let mut changes = [0u64; 2];
    let path = std::env::temp_dir().join(format!("nv100-reference-{}.ppm", std::process::id()));
    // Synthetic camera images and known feedback copies exercise the real
    // encoder, transducer and receptors. These fixtures are not VM results.
    for (window, key) in [Some(0), Some(1), None, Some(0)].into_iter().enumerate() {
        let rgb = (0..1280 * 800)
            .flat_map(|i| {
                let c = (i / 80 + i / 1280 * 13 + window * 43) as u8;
                if window == 2 {
                    [0; 3]
                } else {
                    [c, c.rotate_left(2), 255 - c]
                }
            })
            .collect();
        let frame = Frame::new(1280, 800, rgb)?;
        let mut ppm = fs::File::create_new(&path)?;
        ppm.write_all(b"P6\n1280 800\n255\n")?;
        ppm.write_all(frame.rgb())?;
        drop(ppm);
        let row = runner.step(Input {
            frame: path.clone(),
            feedback: key.map(|k| ["a", "d"][k].to_owned()).into_iter().collect(),
        });
        fs::remove_file(&path)?;
        let row = row?;
        for v in VisionEncoder::new(16, 16, 120., Encoding::Brightness)?.encode(&frame)? {
            poisson.push(ReceptorSignal {
                channel: ChannelId(v.channel),
                at: SimTime(window as u64 * 40_000 + 1),
                value: v.rate_hz,
            })?;
        }
        for sub in 0..4 {
            let tick = (window * 4 + sub + 1) as u32;
            let at = SimTime(u64::from(tick) * DT);
            let mut events = Vec::new();
            poisson.advance_until(at, &mut events)?;
            let mut vision = [0u8; V];
            for event in events {
                let i = event.channel.0 as usize;
                vision[i] += u8::from(
                    sensory[i]
                        .integrate_input(event.at, event.amplitude)?
                        .is_some(),
                );
            }
            let mut copy = [false; 2];
            if let Some(k) = key
                && sub == 0
            {
                copy[k] = copies[k].integrate_input(at, 1.05)?.is_some();
                assert!(copy[k]);
            }
            let bin = &row["bins"][sub];
            assert_eq!(bin["copy"], json!(copy));
            let spikes = check_core(&mut sim, &mut compact, tick, vision, copy, bin)?;
            for (k, cell) in motor.iter_mut().enumerate() {
                let arrivals: u32 = (0..64)
                    .map(|p| {
                        let center = 32 + p * 64;
                        u32::from(spikes[center / 5 * 5 + 1 + k])
                    })
                    .sum();
                assert_eq!(bin["motor_arrivals"][k], arrivals);
                let fired =
                    arrivals > 0 && cell.integrate_input(at, arrivals as f32 * 0.075)?.is_some();
                assert_eq!(bin["motor"][k], u32::from(fired));
            }
            changes[0] += bin["increase"].as_u64().unwrap();
            changes[1] += bin["decrease"].as_u64().unwrap();
        }
        assert_eq!(runner.previous, compact.previous);
        assert_eq!(runner.cells, compact.cells);
        assert_eq!(runner.h.sensory, sensory);
        assert_eq!(runner.h.copies, copies);
        assert_eq!(runner.h.motor, motor);
    }
    assert!(changes.into_iter().all(|n| n > 0));
    Ok(())
}

/// Count structural ancestors using the actual H100 source iterators. At
/// tick one only the directly sampled core cells can affect the motors.
#[test]
fn bounded_motor_reach_matches_diamond_enumeration() {
    use std::collections::BTreeSet;
    for (n, six) in [
        (100_000, 42_017),
        (1_000_000, 41_750),
        (5_000_000, 41_750),
        (10_000_000, 43_008),
        (25_000_000, 41_750),
        (50_000_000, 43_008),
        (100_000_000, 43_008),
    ] {
        let mut seen: BTreeSet<_> = (0..2).flat_map(|k| motor_sources(n, k)).collect();
        let mut frontier: Vec<_> = seen.iter().copied().collect();
        assert_eq!(seen.len(), 128);
        for tick in 2..=24 {
            frontier = frontier
                .into_iter()
                .flat_map(|i| sources(i, n))
                .filter(|&j| seen.insert(j))
                .collect();
            if tick == 4 {
                assert_eq!(seen.len(), 2048);
            }
        }
        assert_eq!(seen.len(), six);
    }
}
