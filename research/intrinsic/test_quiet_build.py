"""Generator guards. The private Rust build also runs the numerical and state tests."""
import unittest

from . import quiet_build as build


# Only sites edited in the H217 program. The generator rejects ambiguous edits.
HOLD = """const LOCAL_LEARN: bool = false;
    motor: Vec<Neuron>,
        let frame = Frame::read_ppm(&input.frame)?;
        let mut info = Value::Null;
                (fired,info) = local.integrate(&patterns, &copied, at, LOCAL_LEARN, COUPLED)?;
        for sub in 0..STEPS {
            if arrivals[i]+relay[i] > 0
                    && self.h.motor[i]
                        .integrate_input(at, arrivals[i] as f32 * 0.01875 + relay[i] as f32 * 0.65)?
                        .is_some()
            "relay":relay,"current":current,
        }
        let chosen = decode(&motor, &first, &totals);
        "local":info,
"""


class TestQuietBuild(unittest.TestCase):
    def test_only_route_changes_between_tests(self):
        src = build.previous.variant(HOLD, "tolerant")
        open_program = build.variant(src, "open")
        for program,route in (("open","None"),("local","Some(0)"),("shifted","Some(1)")):
            code = build.variant(src,program)
            self.assertIn(f"fired, false, true, 8, {route});",code)
            self.assertEqual(open_program,code.replace(f"8, {route});","8, None);"))
            self.assertIn("decode(&motor, &first, &totals)",code)
            self.assertIn('"inhibition":inhibition',code)
            self.assertIn('"prediction":prediction,"quiet":quiet',code)
            self.assertNotIn("!input.feedback.is_empty()",code)

    def test_passive_course(self):
        teach = build.previous.variant(HOLD,"teach")
        code = build.variant(teach,"teach")
        self.assertIn("fired, true, false, 0, None);",code)
        self.assertIn("!input.feedback.is_empty()",code)
        with self.assertRaises(ValueError):
            build.variant(teach,"open")
        with self.assertRaises(ValueError):
            build.variant(teach,"unknown")

    def test_read_before_learning_and_trace_change(self):
        code = build.field(build.previous.FIELD)
        self.assertLess(code.index("self.silence(&codes"),code.index("self.learn_silence(x)"))
        self.assertLess(code.index("self.learn_silence(x)"),code.index("self.learn(codes"))
        self.assertEqual(code.count("std::mem::replace(&mut self.prior, current)"),1)
        for field in ("quiet","shifted","older"):
            self.assertIn("#[serde(default)]\n    "+field+":",code)


if __name__=="__main__":
    unittest.main()
