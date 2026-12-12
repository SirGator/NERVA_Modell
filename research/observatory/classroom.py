"""Lab control for predeclared learning environments. Never receives model outputs."""
from contextlib import contextmanager
from pathlib import Path
import subprocess
import sys
import time

from . import journal, partner
from .rig import now, request

KEYS = dict(free='f1', static='f2', interactive='f3', mixed='f3')


def configuration(args, state):
    if (args.resume or args.carry_model or args.apps or args.task or args.glyph_session
            or args.mode != 'tap' or args.act_every != 1 or args.checkpoint
            or args.steps % 2 or not (state/'classroom.sha256').is_file()):
        raise ValueError("use a classroom lab, fresh tap model and even number of windows")
    if args.keyboard != 'ad':
        raise ValueError("this pilot connects only A and D, outside the mode controls")
    app = Path(__file__).parent / 'social'
    files = {f: journal.fingerprint(app/f) for f in ('build.sh', 'guest.py')}
    if (state/'classroom.sha256').read_text() != ''.join(f'{v}  {k}\n' for k,v in files.items()):
        raise ValueError("classroom snapshot uses another version")
    args.apps = ['continue']
    args.save_model = True
    return dict(arm=args.social, image=files, auto_send=4, midpoint=args.steps//2,
                controller=journal.fingerprint(Path(__file__)),
                bridge=journal.fingerprint(Path(partner.__file__)),
                model=args.partner_model if KEYS[args.social]=='f3' else None)


def check_device(stream, state, *, training):
    devices = [d['label'] for d in request(stream, 'query-chardev')]
    found = ['dialog' in devices, (state/'partner.sock').exists(),
             (state/'classroom.sha256').is_file()]
    if found != [training]*3:
        raise ValueError("wrong guest or unexpected conversation device")
    return devices


class Classroom:
    def __init__(self, state, folder, device, args):
        self.state, self.folder, self.device, self.args = state, folder, device, args
        self.log = folder/'dialogue.jsonl'
        self.child = None

    def choose(self, label, key):
        self.device.log(dict(t=now(), origin='extern', type='classroom', values=[label]))
        self.device.tap([key])

    def stop(self):
        if self.child is not None:
            proc, self.child = self.child, None
            if proc.poll() is not None:
                raise RuntimeError("partner exited early")
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
            if proc.returncode:
                raise RuntimeError("unexpected partner exit")

    def start(self):
        arm = self.args.social
        if KEYS[arm] == 'f3':
            # Only these two paths, a loopback port and the model name. No
            # inherited descriptors to QMP or the neural model.
            self.child = subprocess.Popen(
                [sys.executable, '-I', str(Path(partner.__file__).resolve()),
                 str(self.state/'partner.sock'), str(self.log), '--model', self.args.partner_model,
                 '--port', str(self.args.partner_port)], env={'LANG':'C.UTF-8'},
                stdin=subprocess.DEVNULL, close_fds=True, cwd='/')
        time.sleep(1.0)
        if self.child is not None and (self.child.poll() is not None or not self.log.exists()):
            raise RuntimeError("local bridge did not start")
        self.choose(arm, KEYS[arm])
        time.sleep(1.5)

    def half(self):
        # Same clock break in all four conditions. In M the facilitator
        # closes the bridge and switches the visible room to solo practice.
        time.sleep(2.0)
        if self.args.social == 'mixed':
            self.stop()
            self.choose('solo', 'f1')
        time.sleep(1.0)


@contextmanager
def session(state, folder, device, args):
    room = Classroom(state, folder, device, args) if args.social else None
    try:
        if room:
            room.start()
        yield room
    finally:
        if room:
            room.stop()
