from argparse import Namespace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import classroom, journal, serve


class ClassroomTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.args = Namespace(resume=None, carry_model=None, apps=None, task=None,
                              glyph_session=False, act_every=1, checkpoint=False,
                              social='interactive', mode='tap', steps=64, partner_model='local')

    def test_sending_depends_on_actual_inherited_hardware(self):
        folder = Path(classroom.__file__).parent/'social'
        (self.root/'classroom.sha256').write_text(''.join(
            f"{journal.fingerprint(folder/name)}  {name}\n" for name in ('build.sh','guest.py')))
        setup = classroom.configuration(self.args, self.root, {'keyboard':'ad'})
        self.assertEqual(setup['auto_send'], 4)
        self.assertEqual(self.args.apps, ['continue'])
        self.assertTrue(self.args.save_model)
        self.args.apps = None
        self.args.carry_model = self.root
        self.args.mode = 'desktop-peak'
        setup = classroom.configuration(self.args, self.root, {'keyboard':'full'})
        self.assertIsNone(setup['auto_send'])
        self.args.apps = None
        self.args.task = 'Do something'
        with self.assertRaises(ValueError):
            classroom.configuration(self.args, self.root, {'keyboard':'full'})

    @patch.object(classroom, 'request')
    def test_blind_room_requires_all_indicators_absent(self, request):
        request.return_value = [{'label':'other'}]
        self.assertEqual(classroom.check_device(None, self.root, training=False), ['other'])
        for name in ['classroom.sha256','partner.sock']:
            (self.root/name).touch()
            with self.assertRaises(ValueError):
                classroom.check_device(None, self.root, training=False)
            (self.root/name).unlink()
        request.return_value.append({'label':'dialog'})
        with self.assertRaises(ValueError):
            classroom.check_device(None, self.root, training=False)

    def test_receipt_not_projected_into_an_earlier_observation(self):
        log = self.root/'journal.jsonl'
        log.write_text(''.join(json.dumps(dict(i=i, t=t))+'\n' for i,t in enumerate((5,15,25))))
        events = [dict(t=8, type='request', text='Hi', mode='free_conversation', id=1),
                  dict(t=18, type='reply', text='Hello', mode='free_conversation', id=1, fallback=None),
                  dict(t=26, type='shown', id=1)]
        turns = self.root/'dialogue.jsonl'
        turns.write_text(''.join(json.dumps(e)+'\n' for e in events))
        journal.store(self.root/'meta.json', dict(completed=True, observations=3,
                      dialogue_sha256=journal.fingerprint(turns), social={'arm':'interactive'}))
        stream = serve.Log(log)
        self.assertEqual(serve.dialogue(self.root,stream,0)['turns'], [])
        self.assertNotIn('reply',serve.dialogue(self.root,stream,1)['turns'][0])
        last = serve.dialogue(self.root,stream,2)['turns'][0]
        self.assertFalse(last['reply']['after'])
        self.assertTrue(last['shown']['after'])
        self.assertEqual(serve.dialogue(self.root,stream,0)['turns'], [])
        turns.write_text('{}\n')
        with self.assertRaises(ValueError):
            serve.dialogue(self.root,stream,2)
