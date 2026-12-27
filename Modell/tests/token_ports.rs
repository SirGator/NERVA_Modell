use nerva::{core::NeuronId, runtime::ObservationEvent};
use nerva_qemu::capture::Frame;
use nerva_vm::model::{KeyboardLayout, Model, ModelConfig, WINDOW_US};

fn model() -> nerva_vm::Result<Model> {
    Model::with_pixel_resolution(
        ModelConfig {
            processing_neurons: 64,
            keyboard: KeyboardLayout::Ad,
            distributed_io: true,
            ..Default::default()
        },
        8,
    )
}

#[test]
fn rejected_ports_and_stimuli_leave_running_graph_untouched() -> nerva_vm::Result<()> {
    let mut m = model()?;
    let same = m.diagnostic_fork()?;
    let v = m.processing_ids();
    assert!(m.bind_token_ports(vec![v[0]], vec![v[0]]).is_err());
    assert!(m.bind_token_ports(vec![NeuronId(0)], vec![v[2]]).is_err());
    let ports = m.bind_token_ports(vec![v[4], v[1]], vec![v[3], v[2]])?;
    for (token, off, a) in [
        (2, 0, 1.),
        (1, WINDOW_US, 2.),
        (0, 0, f32::NAN),
        (0, 0, 0.),
        (0, 0, -1.),
    ] {
        assert!(m.schedule_token(&ports, token, off, a).is_err());
    }
    assert_eq!(m.token_activities(&ports)?, vec![0., 0.]);
    assert!(m.same_replay_state(&same));
    Ok(())
}

#[test]
fn held_visual_frame_and_tokens_share_the_same_event_history() -> nerva_vm::Result<()> {
    let mut m = model()?;
    let ids = m.processing_ids();
    let ports = m.bind_token_ports(vec![ids[5], ids[2]], vec![ids[3], ids[1]])?;
    let start = m.next_observation_us();
    m.schedule_token(&ports, 0, 100, 1.5)?;
    m.schedule_token(&ports, 1, 25_000, 1.75)?;
    let mut external = Vec::new();
    let frame = Frame::new(8, 8, vec![255; 8 * 8 * 3])?;
    for elapsed in [25_000, 50_000] {
        m.step_observed(&frame, 25_000, |event| {
            if let ObservationEvent::ExternalInput {
                time,
                target,
                amplitude,
            } = event
            {
                external.push((time.0, *target, *amplitude));
            }
        })?;
        let same = m.diagnostic_fork()?;
        let observed = m.token_activities(&ports)?;
        assert_eq!(m.token_activities(&ports)?, observed);
        assert!(m.same_replay_state(&same));
        let now = nerva::core::SimTime(start + elapsed - 1);
        assert_eq!(observed, ports.spike_traces(m.network(), now)?);
        assert_eq!(m.next_observation_us(), start + elapsed);
        assert_eq!(
            external
                .iter()
                .filter(|(_, id, _)| ports.inputs().contains(id))
                .count(),
            (elapsed / 25000) as usize
        );
    }
    assert!(external.iter().any(|(_, id, _)| id.0 < 64));
    let core: Vec<_> = external
        .into_iter()
        .filter(|(_, id, _)| ports.inputs().contains(id))
        .collect();
    assert_eq!(
        core,
        vec![
            (start + 100, ports.inputs()[0], 1.5),
            (start + 25000, ports.inputs()[1], 1.75)
        ]
    );
    Ok(())
}

#[test]
fn pending_token_and_cell_order_survive_sensory_checkpoint() -> nerva_vm::Result<()> {
    let mut m = model()?;
    let ids = m.processing_ids();
    let ports = m.bind_token_ports(vec![ids[9], ids[17]], vec![ids[14], ids[0]])?;
    let frame = Frame::new(8, 8, vec![90; 8 * 8 * 3])?;
    m.schedule_token(&ports, 1, 41_000, 1.6)?;
    m.step_for(&frame, 11_000)?;
    let path = std::env::temp_dir().join(format!(
        "nerva-token-ports-{}.checkpoint",
        std::process::id()
    ));
    m.save_checkpoint(&path)?;
    let copy = Model::load_checkpoint(&path);
    std::fs::remove_file(path)?;
    let mut copy = copy?;
    let rebound = copy.bind_token_ports(ports.inputs().to_vec(), ports.outputs().to_vec())?;
    for _ in 0..5 {
        assert_eq!(m.step(&frame)?, copy.step(&frame)?);
        assert_eq!(
            m.token_activities(&ports)?,
            copy.token_activities(&rebound)?
        );
    }
    assert!(copy.same_replay_state(&m));
    Ok(())
}

#[test]
fn observing_prefixes_is_causal_and_keeps_all_future_events() -> nerva_vm::Result<()> {
    let mut m = model()?;
    m.enable_visual_exposure()?;
    let ids = m.processing_ids();
    let ports = m.bind_token_ports(vec![ids[0], ids[1]], vec![ids[2], ids[3]])?;
    let frame = Frame::new(8, 8, vec![192; 8 * 8 * 3])?;
    let reference = m.diagnostic_fork()?;
    for bad in [
        &[0][..],
        &[5, 5],
        &[1, 200, 150],
        &[1, WINDOW_US],
        &[u64::MAX],
    ] {
        assert!(
            m.step_with_network_prefixes(&frame, bad, |_, _| panic!())
                .is_err()
        );
        assert!(m.same_replay_state(&reference));
    }

    let mut reference = reference;
    for _ in 0..5 {
        let start = m.next_observation_us();
        for model in [&mut m, &mut reference] {
            model.schedule_token(&ports, 0, 0, 1.5)?;
            model.schedule_token(&ports, 1, 25_000, 1.5)?;
            model.schedule_token(&ports, 0, WINDOW_US - 1, 1.5)?;
        }
        let mut events = Vec::new();
        let expected = reference.step_observed(&frame, WINDOW_US, |event| {
            if let ObservationEvent::SpikeEmitted(spike) = event {
                events.push((spike.time.0, spike.neuron_id));
            }
        })?;
        let prior = ports
            .inputs()
            .iter()
            .map(|&id| m.network().neuron(id).unwrap().spike_count())
            .collect::<Vec<_>>();
        let times = [1, 1000, 25_000, 25_001, WINDOW_US - 1];
        let mut callbacks = 0;
        let result = m.step_with_network_prefixes(&frame, &times, |network, now| {
            assert_eq!(now.0, start + times[callbacks] - 1);
            callbacks += 1;
            for (&id, &count) in ports.inputs().iter().zip(&prior) {
                let due = events
                    .iter()
                    .filter(|&&(t, i)| t <= now.0 && i == id)
                    .count() as u64;
                assert_eq!(network.neuron(id).unwrap().spike_count(), count + due);
            }
            assert!(ports.spike_traces(network, now).is_ok());
        })?;
        assert_eq!(callbacks, times.len());
        assert_eq!(result, expected);
        assert!(m.same_replay_state(&reference));
        m.record_executed_keys(&result.keys)?;
        reference.record_executed_keys(&expected.keys)?;
    }
    Ok(())
}
