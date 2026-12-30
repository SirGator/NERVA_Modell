//! Minimal spatial scaffold. No task-specific action wiring or internal layers.
use super::random::{next_random, shuffle};
use super::*;
use std::collections::BTreeSet;

pub(crate) struct Topology {
    pub network: Network,
    pub mapping: Mapping,
    pub sensory_root: SensoryRoot,
    pub motor_root: MotorRoot,
    pub processing: Vec<NeuronId>,
    pub action_copies: Vec<NeuronId>,
    pub next_synapse: u64,
}

pub(crate) fn build(
    config: &ModelConfig,
    sensor: &SensorConfig,
    layout: Option<&hemispheres::Hemispheres>,
) -> Result<Topology> {
    let sensors = sensor.channels() as u64;
    let mut network = Network::new();
    let mut mapping = Mapping::new();
    let keys = config.keyboard.keys();
    let core_count = config.processing_neurons as u64;
    let motors = sensors + core_count;
    let copies = motors + keys.len() as u64;
    let sensory_root = SensoryRoot::new(
        RootId(1),
        "visual pixels",
        (0..sensors)
            .map(|id| RootChannel {
                channel: ChannelId(id),
            })
            .collect(),
    )?;
    let motor_root = MotorRoot::new(
        RootId(2),
        "keyboard",
        keys.iter()
            .map(|key| RootChannel {
                channel: ChannelId(key.channel()),
            })
            .collect(),
    )?;
    let mut rng = config.seed;
    let mut identities: Vec<_> = (0..core_count).collect();
    shuffle(&mut identities, &mut rng);
    let inhibitory: BTreeSet<_> = identities[..(core_count as usize / 5)]
        .iter()
        .copied()
        .collect();
    let side = (core_count as f64).cbrt().ceil() as u64;
    for id in 0..sensors + core_count + keys.len() as u64 * 2 {
        let (position, role, polarity, refractory) = if id < sensors {
            (
                sensor.position(id),
                NeuronRole::Sensory,
                Polarity::Excitatory,
                1_000,
            )
        } else if id < motors {
            let index = id - sensors;
            let center = (side - 1) as f32 / 2.0;
            let mut jitter = || (next_random(&mut rng) % 10_000) as f32 * 0.000002 - 0.01;
            (
                Position3D::new(
                    (index % side) as f32 * 0.12 - center * 0.12 + jitter(),
                    ((index / side) % side) as f32 * 0.12 - center * 0.12 + jitter(),
                    (index / (side * side)) as f32 * 0.12 - center * 0.12 + jitter(),
                ),
                NeuronRole::Processing,
                if inhibitory.contains(&index) {
                    Polarity::Inhibitory
                } else {
                    Polarity::Excitatory
                },
                5_000,
            )
        } else {
            let (index, role, z) = if id < copies {
                (id - motors, NeuronRole::Motor, 1.5)
            } else {
                (id - copies, NeuronRole::Sensory, 1.2)
            };
            (
                Position3D::new(index as f32 / keys.len().max(2) as f32 - 0.5, 0.0, z),
                role,
                Polarity::Excitatory,
                if role == NeuronRole::Motor {
                    config.motor_refractory_us
                } else {
                    10_000
                },
            )
        };
        let base = NeuronConfig {
            resting_potential: 0.0,
            reset_potential: 0.0,
            threshold: if role == NeuronRole::Processing {
                config.core_threshold
            } else {
                1.0
            },
            membrane_tau_us: if role == NeuronRole::Processing {
                config.core_membrane_tau_us
            } else {
                20_000.0
            },
            refractory_period_us: refractory,
            activity_trace_tau_us: 50_000.0,
            intrinsic: Default::default(),
        };
        let weights = if config.architecture == Architecture::Hippocampal {
            area::field_for_config(config)
                .at(position)
                .expect("validated position")
        } else {
            AreaWeights::CORTICAL
        };
        let params =
            if role == NeuronRole::Processing && config.architecture == Architecture::Hippocampal {
                area::electrical_profile(base, weights, polarity)?
            } else {
                base
            };
        let mut neuron = Neuron::new(
            NeuronId(id),
            position,
            polarity,
            Some(role),
            params,
            SimTime::ZERO,
        )?;
        if role == NeuronRole::Processing
            && (config.neuromodulation || config.architecture == Architecture::Hippocampal)
        {
            let (receptors, release) = area::chemical_profiles(weights, id - sensors, config.seed);
            neuron.set_receptor_profile(receptors)?;
            neuron.set_release_profile(release)?;
        }
        if role == NeuronRole::Processing {
            // Uniform local startup demand, no preselected future endpoints.
            neuron.set_structural_drive_clamped(
                config.initial_structural_drive,
                MIN_STRUCTURAL_DRIVE,
                MAX_STRUCTURAL_DRIVE,
            )?;
        }
        network.add_neuron(neuron)?;
        if id < sensors || (motors..copies).contains(&id) {
            let sensory = id < sensors;
            mapping
                .add_fiber(Fiber::new(
                    FiberId(id),
                    if sensory {
                        FiberDirection::Sensory
                    } else {
                        FiberDirection::Motor
                    },
                    NeuronId(id),
                    1,
                    1.05,
                )?)
                .map_err(|error| format!("fiber: {error:?}"))?;
            if sensory {
                mapping.map_sensory(sensory_root.root(), ChannelId(id), FiberId(id))
            } else {
                mapping.map_motor(
                    motor_root.root(),
                    ChannelId(keys[(id - motors) as usize].channel()),
                    FiberId(id),
                )
            }
            .map_err(|error| format!("mapping: {error:?}"))?;
        }
    }
    let processing: Vec<_> = (sensors..motors).map(NeuronId).collect();
    let index = spatial::SpatialIndex::new(
        processing
            .iter()
            .map(|&id| (id, network.neuron(id).expect("processing cell").position())),
    );
    let field = area::field_for_config(config);
    let mut next_id = 0;
    // Keep the original RNG stream, weights and recurrent/motor wiring paired.
    // In the balanced control only the visual endpoints change. The two
    // independently shuffled orders implement Research.GuiScaling.targetRank.
    let balanced = (config.balanced_visual_inputs || config.distributed_io).then(|| {
        let mut projection_rng = config.seed ^ 0x5649_5349_4f4e;
        let mut ranks: Vec<_> = (0..sensors as usize).collect();
        let mut cells = processing.clone();
        shuffle(&mut ranks, &mut projection_rng);
        shuffle(&mut cells, &mut projection_rng);
        (ranks, cells)
    });
    // Research.GuiRouting.offset splits the budget into consecutive ranges.
    // The distributed profile spends at least one contact per processing cell.
    let channels = sensors as usize;
    let contacts = (4 * channels).max(processing.len());
    let offset = |rank: usize| rank * (contacts / channels) + rank.min(contacts % channels);
    let mut extra_rng = config.seed ^ 0x5649_535f_4558;
    let mut readout = Vec::new();
    let mut selected = BTreeSet::new();
    for sensor in 0..sensors {
        if let Some((ranks, cells)) = &balanced {
            // Consume the same shuffle draws as the nearest-neighbour control.
            // Its sorted list is never used here. Avoid a full scan per pixel.
            for _ in 1..processing.len().min(24) {
                next_random(&mut rng);
            }
            let rank = ranks[sensor as usize];
            let range = if config.distributed_io {
                offset(rank)..offset(rank + 1)
            } else {
                4 * rank..4 * rank + 4
            };
            let mut represented = false;
            for (slot, i) in range.enumerate() {
                let target = cells[i % cells.len()];
                let stream = if slot < 4 { &mut rng } else { &mut extra_rng };
                let weight = 0.55 + (next_random(stream) % 10_000) as f32 * 0.00002;
                connect(
                    &mut network,
                    &mut next_id,
                    NeuronId(sensor),
                    target,
                    weight * config.sensory_weight_scale,
                    1_000,
                    true,
                )?;
                // One distinct excitatory representative per channel where
                // possible, before assigning any representative to a key.
                if config.distributed_io
                    && !represented
                    && network.neuron(target).unwrap().polarity() == Polarity::Excitatory
                    && selected.insert(target)
                {
                    readout.push(target);
                    represented = true;
                }
            }
            continue;
        }
        let position = network.neuron(NeuronId(sensor)).expect("sensor").position();
        let mut nearby = processing.clone();
        let by_distance = |a: &NeuronId, b: &NeuronId| {
            network
                .neuron(*a)
                .unwrap()
                .position()
                .distance_to(position)
                .total_cmp(&network.neuron(*b).unwrap().position().distance_to(position))
                .then(a.cmp(b))
        };
        if nearby.len() > 24 {
            nearby.select_nth_unstable_by(24, by_distance);
            nearby.truncate(24);
        }
        nearby.sort_by(by_distance);
        nearby.truncate(24.min(nearby.len()));
        shuffle(&mut nearby, &mut rng);
        for &target in nearby.iter().take(4) {
            let weight = 0.55 + (next_random(&mut rng) % 10_000) as f32 * 0.00002;
            connect(
                &mut network,
                &mut next_id,
                NeuronId(sensor),
                target,
                weight * config.sensory_weight_scale,
                1_000,
                true,
            )?;
        }
    }
    // At most four initial recurrent edges per cell, selected locally at random.
    for &source in &processing {
        let pos = network.neuron(source).unwrap().position();
        let mut nearby = index.within(pos, 0.25);
        nearby.retain(|&target| target != source);
        if config.architecture == Architecture::Hippocampal {
            area::order_candidates(&network, source, &mut nearby, field, &mut rng);
        } else {
            shuffle(&mut nearby, &mut rng);
        }
        for &target in nearby.iter().take(4) {
            let weight = 0.18 + (next_random(&mut rng) % 10_000) as f32 * 0.00001;
            let delay = 500 + next_random(&mut rng) % 1501;
            connect(
                &mut network,
                &mut next_id,
                source,
                target,
                weight * config.core_weight_scale,
                config.core_delay_us.unwrap_or(delay),
                true,
            )?;
        }
    }
    let excitatory: Vec<_> = processing
        .iter()
        .copied()
        .filter(|id| network.neuron(*id).unwrap().polarity() == Polarity::Excitatory)
        .collect();
    if config.distributed_io {
        // Every processing cell has visual input. Fill small/overlapping
        // pools without duplicating a cell. Keep a nonempty disjoint pool
        // for every channel, including layouts larger than the sensor grid.
        let desired = channels
            .clamp(16, 256)
            .max(keys.len())
            .min(excitatory.len());
        if readout.len() < desired {
            let mut rest = excitatory.clone();
            shuffle(&mut rest, &mut extra_rng);
            readout.extend(
                rest.into_iter()
                    .filter(|id| !selected.contains(id))
                    .take(desired - readout.len()),
            );
        }
        shuffle(&mut readout, &mut extra_rng);
        readout.truncate(desired - desired % keys.len());
    }
    for (index, _) in keys.iter().enumerate() {
        let motor = NeuronId(motors + index as u64);
        let mut sources = excitatory.clone();
        shuffle(&mut sources, &mut rng);
        let sources = if config.distributed_io {
            // Research.GuiRouting.Readout.bounded / disjoint
            let slots = readout.len() / keys.len();
            &readout[index * slots..(index + 1) * slots]
        } else {
            &sources[..8.min(sources.len())]
        };
        for (slot, &source) in sources.iter().enumerate() {
            let stream = if slot < 8 { &mut rng } else { &mut extra_rng };
            let weight = 1.0 + (next_random(stream) % 10_000) as f32 * 0.00004;
            connect(
                &mut network,
                &mut next_id,
                source,
                motor,
                weight * config.motor_weight_scale,
                1_000,
                true,
            )?;
        }
        let mut targets = processing.clone();
        shuffle(&mut targets, &mut rng);
        for &target in targets.iter().take(3) {
            if config.feedback {
                connect(
                    &mut network,
                    &mut next_id,
                    motor,
                    target,
                    0.35,
                    1_500,
                    false,
                )?;
                connect(
                    &mut network,
                    &mut next_id,
                    NeuronId(copies + index as u64),
                    target,
                    config.action_copy_weight,
                    1_500,
                    false,
                )?;
            }
        }
    }
    if config.motor_competition {
        // Dale-consistent competition: each excitatory motor recruits a local
        // inhibitory cell targeting the other motor. Existing cells/edges/RNG
        // are unchanged; no goal or preferred action enters this symmetric motif.
        for index in 0..2u64 {
            let inhibitory = NeuronId(copies + keys.len() as u64 + index);
            let motor = NeuronId(motors + index);
            let opposite = NeuronId(motors + (1 - index));
            let position = network.neuron(motor).expect("motor").position();
            network.add_neuron(Neuron::new(
                inhibitory,
                Position3D::new(position.x, position.y, position.z + 0.1),
                Polarity::Inhibitory,
                None,
                NeuronConfig {
                    resting_potential: 0.0,
                    reset_potential: 0.0,
                    threshold: 1.0,
                    membrane_tau_us: 20_000.0,
                    refractory_period_us: 1_000,
                    activity_trace_tau_us: 50_000.0,
                    intrinsic: Default::default(),
                },
                SimTime::ZERO,
            )?)?;
            connect(
                &mut network,
                &mut next_id,
                motor,
                inhibitory,
                1.2,
                500,
                false,
            )?;
            connect(
                &mut network,
                &mut next_id,
                inhibitory,
                opposite,
                config.motor_inhibition_weight,
                500,
                false,
            )?;
        }
    }
    // Additional local edges use their own random stream after the original
    // scaffold. Existing cells, visual/motor/copy wiring and RNG draws stay
    // identical when only recurrent density changes. No action/outcome labels.
    if config.core_fanout > 4 {
        let mut extra_rng = config.seed ^ 0xa68b712e5c934df0;
        for &source in &processing {
            let position = network.neuron(source).unwrap().position();
            let mut nearby: Vec<_> = index
                .within(position, 0.25)
                .into_iter()
                .filter(|&target| {
                    target != source
                        && network
                            .neuron(target)
                            .unwrap()
                            .position()
                            .distance_to(position)
                            <= 0.25
                        && !network
                            .outgoing_synapses(source)
                            .unwrap()
                            .any(|s| s.post() == target)
                })
                .collect();
            if config.architecture == Architecture::Hippocampal {
                area::order_candidates(&network, source, &mut nearby, field, &mut extra_rng);
            } else {
                shuffle(&mut nearby, &mut extra_rng);
            }
            for target in nearby.into_iter().take(config.core_fanout - 4) {
                let weight = (0.18 + (next_random(&mut extra_rng) % 10_000) as f32 * 0.00001)
                    * config.core_weight_scale;
                let delay = 500 + next_random(&mut extra_rng) % 1501;
                connect(
                    &mut network,
                    &mut next_id,
                    source,
                    target,
                    weight,
                    config.core_delay_us.unwrap_or(delay),
                    true,
                )?;
            }
        }
    }
    // Alter only the destination of existing recurrent slots. Weight,
    // propagation delay, sensory and readout draws have already been made.
    if let Some(layout) = layout {
        layout.wire(&mut network, &processing, config.seed)?;
    }
    if config.architecture == Architecture::Hippocampal {
        let ids: Vec<_> = network
            .synapses()
            .filter(|edge| {
                (sensors..motors).contains(&edge.pre().0)
                    && (sensors..motors).contains(&edge.post().0)
            })
            .map(Synapse::id)
            .collect();
        for id in ids {
            let mut edge = network.synapse(id).unwrap().clone();
            area::configure_synapse(&mut edge, &network, field)?;
            *network.synapse_mut(id).unwrap() = edge;
        }
    }
    Ok(Topology {
        network,
        mapping,
        sensory_root,
        motor_root,
        processing,
        action_copies: (copies..copies + keys.len() as u64).map(NeuronId).collect(),
        next_synapse: next_id,
    })
}

fn connect(
    network: &mut Network,
    cursor: &mut u64,
    source: NeuronId,
    target: NeuronId,
    weight: f32,
    delay: u64,
    plastic: bool,
) -> Result<()> {
    network.add_synapse(Synapse::new(
        SynapseId(*cursor),
        source,
        target,
        Weight::new(weight)?,
        delay,
        plastic,
    )?)?;
    *cursor += 1;
    Ok(())
}
