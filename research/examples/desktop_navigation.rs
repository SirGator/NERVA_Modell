//! Run the calibrated two-key circuit against the GTK task in a live VM.
use nerva_qemu::{
    Result,
    keyboard::{Key, Keyboard},
    qmp::Qmp,
};
use nerva_research::scenarios::gui_navigation::Effect;
use std::{env, fs, io::Write, path::PathBuf, thread::sleep, time::Duration};

mod desktop;
use desktop::{camera, pulse};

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
