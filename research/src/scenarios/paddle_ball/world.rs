use nerva_qemu::{Result, capture::Frame, keyboard::Key};
use serde::Serialize;

pub const SIZE: usize = 16;
pub const FRAMES_PER_SERVE: usize = 48;
pub(super) const PIXEL: i32 = 64;
const SUBSTEPS: usize = 8;
const WALL_LEFT: i32 = PIXEL;
const WALL_RIGHT: i32 = (SIZE as i32 - 2) * PIXEL;
const CEILING: i32 = PIXEL;
const PADDLE_ROW: i32 = 14;
const PADDLE_HALF: i32 = 2;

#[derive(Clone, Copy, Debug, Serialize)]
pub struct Ball {
    pub x: i32,
    pub y: i32,
    pub vx: i32,
    pub vy: i32,
}

#[derive(Clone, Copy, Debug, Serialize)]
pub struct Serve {
    pub ball: Ball,
    pub paddle: i32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub struct Crossing {
    pub x: i32,
    pub caught: bool,
}

#[derive(Clone, Copy)]
pub(super) enum Return {
    Mirror,
    Angled,
}

pub fn covered(paddle: i32, ball_x: i32) -> bool {
    (ball_x - paddle * PIXEL).abs() <= PADDLE_HALF * PIXEL
}

#[derive(Clone, Copy, Debug, Serialize)]
pub struct Court {
    pub ball: Option<Ball>,
    // Paddle centers are whole pixels. Ball positions and velocities use 1/64 pixels.
    pub paddle: i32,
}

impl Court {
    pub fn new(serve: Serve) -> Self {
        Self {
            ball: Some(serve.ball),
            paddle: serve.paddle,
        }
    }

    pub fn observe(self) -> Result<Frame> {
        let mut rgb = vec![0; SIZE * SIZE * 3];
        let mut pixel = |x: i32, y: i32, brightness: u8| {
            let at = (y as usize * SIZE + x as usize) * 3;
            rgb[at..at + 3].fill(brightness);
        };
        for x in self.paddle - PADDLE_HALF..=self.paddle + PADDLE_HALF {
            pixel(x, PADDLE_ROW, 255);
        }
        if let Some(ball) = self.ball {
            let x = ball.x / PIXEL;
            let y = ball.y / PIXEL;
            for (dx, dy) in [(-1, 0), (0, -1), (0, 0), (0, 1), (1, 0)] {
                pixel(x + dx, y + dy, 255);
            }
        }
        Frame::new(SIZE, SIZE, rgb)
    }

    pub fn advance(&mut self, action: Option<Key>) -> Result<Option<Crossing>> {
        self.advance_with_return(action, Return::Mirror)
    }

    pub(super) fn advance_with_return(
        &mut self,
        action: Option<Key>,
        bounce: Return,
    ) -> Result<Option<Crossing>> {
        let dx = match action {
            Some(Key::A) => -1,
            Some(Key::D) => 1,
            None => 0,
            _ => return Err("paddle accepts A, D or idle".into()),
        };
        self.paddle = (self.paddle + dx).clamp(PADDLE_HALF, SIZE as i32 - PADDLE_HALF - 1);
        let Some(mut ball) = self.ball else {
            return Ok(None);
        };
        let plane = PADDLE_ROW * PIXEL;
        let mut impact = None;
        for _ in 0..SUBSTEPS {
            ball.x += ball.vx;
            ball.y += ball.vy;
            if ball.x < WALL_LEFT {
                ball.x = 2 * WALL_LEFT - ball.x;
                ball.vx = -ball.vx;
            } else if ball.x > WALL_RIGHT {
                ball.x = 2 * WALL_RIGHT - ball.x;
                ball.vx = -ball.vx;
            }
            if ball.y < CEILING {
                ball.y = 2 * CEILING - ball.y;
                ball.vy = -ball.vy;
            } else if ball.y >= plane && ball.vy > 0 {
                let caught = covered(self.paddle, ball.x);
                impact = Some(Crossing { x: ball.x, caught });
                if !caught {
                    self.ball = None;
                    return Ok(impact);
                }
                if matches!(bounce, Return::Angled) {
                    // A hit away from the paddle centre adds a horizontal impulse.
                    let offset = ball.x - self.paddle * PIXEL;
                    ball.vx = (ball.vx + offset / (PIXEL / 2)).clamp(-14, 14);
                }
                ball.y = 2 * plane - ball.y;
                ball.vy = -ball.vy;
            }
        }
        self.ball = Some(ball);
        Ok(impact)
    }
}

pub struct Draw(pub u64);

impl Draw {
    pub fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        z ^ (z >> 31)
    }

    pub fn serve(&mut self) -> Serve {
        let x = 1 + (self.next() % 14) as i32;
        let y = 2 + (self.next() % 6) as i32;
        let vx = 3 + (self.next() % 9) as i32;
        let vy = 6 + (self.next() % 7) as i32;
        let vx = if self.next().is_multiple_of(2) {
            vx
        } else {
            -vx
        };
        let paddle = 3 + (self.next() % 10) as i32;
        Serve {
            ball: Ball {
                x: x * PIXEL,
                y: y * PIXEL,
                vx,
                vy,
            },
            paddle,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_motor_pulse_can_replace_a_miss_with_a_reflection() {
        let serve = Serve {
            ball: Ball {
                x: 10 * PIXEL,
                y: PADDLE_ROW * PIXEL - 1,
                vx: 0,
                vy: 8,
            },
            paddle: 7,
        };
        let mut idle = Court::new(serve);
        let mut moved = idle;
        assert!(!idle.advance(None).unwrap().unwrap().caught);
        assert!(moved.advance(Some(Key::D)).unwrap().unwrap().caught);
        assert!(idle.ball.is_none());
        assert!(moved.ball.unwrap().vy < 0);
        assert_ne!(idle.observe().unwrap(), moved.observe().unwrap());
    }

    #[test]
    fn both_side_walls_reflect_and_keep_the_raster_in_bounds() {
        for (x, vx) in [(WALL_LEFT, -11), (WALL_RIGHT, 11)] {
            let mut court = Court::new(Serve {
                ball: Ball {
                    x,
                    y: CEILING,
                    vx,
                    vy: -12,
                },
                paddle: PADDLE_HALF,
            });
            assert!(court.advance(Some(Key::A)).unwrap().is_none());
            let ball = court.ball.unwrap();
            assert_eq!(ball.vx, -vx);
            assert_eq!(ball.vy, 12);
            assert_eq!(court.paddle, PADDLE_HALF);
            court.observe().unwrap();
        }
    }
}
