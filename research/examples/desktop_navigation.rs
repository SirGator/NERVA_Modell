//! Run the calibrated two-key circuit against the GTK task in a live VM.
use nerva_qemu::{
    Result,
    capture::Frame,
    keyboard::{Key, Keyboard},
    qmp::Qmp,
};
use nerva_research::scenarios::gui_navigation::Effect;
use std::{env, fs, io::Write, path::PathBuf, thread::sleep, time::Duration};

/// Register on the orange three-bar logo and sample a fixed 64x64 view.
/// The neural circuit reads the same two scanlines as in MiniWorld.
fn camera(screen: &Frame) -> Result<Frame> {
    let w = screen.width();
    let (rgb, _) = screen.rgb().as_chunks::<3>();
    let orange = [255, 113, 72];
    let index = rgb
        .iter()
        .enumerate()
        .find_map(|(i, color)| {
            let (x, y) = (i % w, i / w);
            (*color == orange
                && x >= 50
                && y >= 20
                && x + 910 <= w
                && y + 492 <= screen.height()
                && rgb[i + 6 * w - 10] == orange
                && rgb[i + 12 * w + 10] == orange
                && rgb[i - w] != orange
                && rgb[i - 1] != orange)
                .then_some(i)
        })
        .ok_or("navigation window missing or obscured")?;
    let origin = index - 20 * w - 50;
    let mut image = Vec::with_capacity(64 * 64 * 3);
    for y in 0..64 {
        for x in 0..64 {
            image.extend_from_slice(&rgb[origin + (66 + 7 * y) * w + 32 + 14 * x]);
        }
    }
    Frame::new(64, 64, image)
}

fn pulse(keyboard: &mut Keyboard, key: Key) -> Result<()> {
    keyboard.set_keys([key])?;
    sleep(Duration::from_millis(70));
    keyboard.set_keys([])
}

fn main() -> Result<()> {
    let [socket, output]: [PathBuf; 2] = env::args_os()
        .skip(1)
        .map(PathBuf::from)
        .collect::<Vec<_>>()
        .try_into()
        .map_err(|_| "expected QMP_SOCKET NEW_DIRECTORY")?;
    fs::create_dir(&output)?;
    let output = output.canonicalize()?;
    let path = output.join("screen.ppm");
    let mut kb = Keyboard::new(Qmp::connect(&socket)?);
    let mut log = fs::File::create_new(output.join("trace.csv"))?;
    writeln!(log, "phase,episode,step,key,weight_changes")?;
    let mut learning = Effect::new(false)?;
    camera(&kb.capture(&path)?)?;
    // Reset and advance are experiment controls, outside the two motor ports.
    pulse(&mut kb, Key::R)?;
    for episode in 0..12 {
        let training = episode < 4;
        let phase = if training { "explore" } else { "test" };
        let mut probe = if training {
            None
        } else {
            Some(learning.frozen_fork()?)
        };
        sleep(Duration::from_millis(950));
        for step in 0..12 {
            let image = camera(&kb.capture(&path)?)?;
            let mut file =
                fs::File::create_new(output.join(format!("{episode:02}-{step:02}.ppm")))?;
            file.write_all(b"P6\n64 64\n255\n")?;
            file.write_all(image.rgb())?;
            let (action, changes) = if let Some(model) = &mut probe {
                let action = model.probe(&image)?;
                if let Some(key) = action {
                    pulse(&mut kb, key)?;
                }
                (action, 0)
            } else {
                let action = (step < 3).then_some(if episode % 2 == 0 { Key::A } else { Key::D });
                if let Some(key) = action {
                    pulse(&mut kb, key)?;
                }
                (action, learning.explore(&image, action)?)
            };
            let key = action.map(Key::qcode).unwrap_or("none");
            writeln!(log, "{phase},{episode},{step},{key},{changes}")?;
            sleep(Duration::from_millis(750));
            if action.is_none() {
                break;
            }
        }
        if episode < 11 {
            pulse(&mut kb, Key::Space)?;
        }
    }
    Ok(())
}
