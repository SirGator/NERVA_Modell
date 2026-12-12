"""Lab control for predeclared learning environments. Never receives model outputs."""
from contextlib import contextmanager
from pathlib import Path
import subprocess
import sys
import time

from . import journal, partner
from .rig import now, request

KEYS = dict(free='f1', static='f2', interactive='f3', mixed='f3')


def configuration(args, state, config):
    if (args.resume or args.apps or args.task or args.glyph_session
            or args.act_every != 1 or args.checkpoint
            or not (state/'classroom.sha256').is_file()):
        raise ValueError("use a classroom snapshot with no assignment or application script")
    if args.social == 'mixed' and args.steps % 2:
        raise ValueError("the two mixed stages need equal numbers of observations")
    if config['keyboard'] == 'ad' and args.mode == 'tap':
        auto_send = 4
    elif config['keyboard'] == 'full' and args.mode in ('tap', 'desktop', 'desktop-peak'):
        auto_send = None
    else:
        raise ValueError("choose two-key tap practice or a full physical keyboard")
    teaching = getattr(args, "teaching", "dialogue")
    if teaching != "dialogue":
        if (teaching not in partner.TEACHING or KEYS[args.social] != 'f3'
                or teaching != 'human' and (not auto_send or
                                            (teaching == 'combined') != (args.social == 'mixed'))):
            raise ValueError("lessons need the interactive two-key room, combined needs mixed")
        if teaching == "human" and not sys.stdin.isatty():
            raise ValueError("start the human partner from a local terminal")
    app = Path(__file__).parent / 'social'
    files = {f: journal.fingerprint(app/f) for f in ('build.sh', 'guest.py')}
    if (state/'classroom.sha256').read_text() != ''.join(f'{v}  {k}\n' for k,v in files.items()):
        raise ValueError("classroom snapshot uses another version")
    args.apps = ['continue']
    args.save_model = True
    teacher = dict(human='human-teacher', demo='illustrated-examples').get(teaching, args.partner_model)
    return dict(arm=args.social, image=files, auto_send=auto_send, midpoint=args.steps//2, teaching=teaching,
                min_reply_ms=getattr(args, 'min_reply_ms', 0),
                controller=journal.fingerprint(Path(__file__)),
                bridge=journal.fingerprint(Path(partner.__file__)),
                model=teacher if KEYS[args.social]=='f3' else None)


def check_device(stream, state, *, training):
    devices = [d['label'] for d in request(stream, 'query-chardev')]
    found = ['dialog' in devices, (state/'partner.sock').exists(),
             (state/'classroom.sha256').is_file()]
    if found != [training]*3:
        raise ValueError("wrong guest or unexpected conversation device")
    return devices


class Classroom:
    def __init__(self, state, folder, device, args, setup):
        self.state, self.folder, self.device, self.args = state, folder, device, args
        self.auto_send = setup['auto_send']
        self.teacher = setup['model']
        self.teaching = setup['teaching']
        self.log = folder/'dialogue.jsonl'
        self.child = None

    def choose(self, label, key):
        self.device.log(dict(t=now(), origin='extern', type='classroom', values=[label]))
        self.device.tap([key])
        if self.auto_send is None:
            # The lab toggles the visible GTK switch before the first
            # decision. Only the learner may submit text from then on.
            time.sleep(.65)
            self.device.move(round(64*32767/1279), round(750*32767/799), 'extern', True)
            time.sleep(.25)
            self.device.click('left', 'extern')
            time.sleep(.3)
            self.device.move(32400,31900,'extern',True)
            self.device.pointer = [32400,31900]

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
                 str(self.state/'partner.sock'), str(self.log), '--model', self.teacher,
                 '--port', str(self.args.partner_port), '--min-reply-ms', str(self.args.min_reply_ms),
                 '--teaching', self.teaching],
                env={'LANG':'C.UTF-8'},
                stdin=None if self.teaching == 'human' else subprocess.DEVNULL, close_fds=True, cwd='/')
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
def session(state, folder, device, args, setup):
    room = Classroom(state, folder, device, args, setup) if setup else None
    try:
        if room:
            room.start()
        yield room
    finally:
        if room:
            room.stop()
