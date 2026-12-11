//! Camera and keyboard shared by the Debian GTK navigation experiments.
use nerva_qemu::{
    Result,
    capture::Frame,
    keyboard::{Key, Keyboard},
};
use std::{thread::sleep, time::Duration};

/// Register on the orange three-bar logo and sample a fixed 64x64 view.
pub(super) fn camera(screen: &Frame) -> Result<Frame> {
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

pub(super) fn pulse(keyboard: &mut Keyboard, key: Key) -> Result<()> {
    keyboard.set_keys([key])?;
    sleep(Duration::from_millis(70));
    keyboard.set_keys([])
}
