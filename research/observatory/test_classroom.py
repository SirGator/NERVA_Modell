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

    def recording(self, teaching, stage, *, count=5, fallback=None):
        log = self.root/'journal.jsonl'
        log.write_text(''.join(json.dumps(dict(i=i, t=5+10*i))+'\n' for i in range(count)))
        turns = self.root/'dialogue.jsonl'
        mode = 'free_conversation' if teaching == 'human' else 'external_ad_scaffold'
        text = 'Lab card.' if stage != 'contradiction' else 'A ●● D ▲▲. Unequal.'
        events = [dict(t=8, type='request', text='aadd', mode=mode, id=1, stage=stage,
                       choices=[] if teaching == 'human' else [text, 'Unused choice.']),
                  dict(t=18, type='reply', text='Unavailable.' if fallback else text,
                       mode=mode, id=1, fallback=fallback),
                  dict(t=26, type='shown', id=1)]
        turns.write_text(''.join(json.dumps(e)+'\n' for e in events))
        meta = dict(completed=True, observations=count, mode='tap', config=dict(keyboard='ad'),
                    journal_sha256=journal.fingerprint(log), dialogue_sha256=journal.fingerprint(turns),
                    social=dict(arm='interactive', teaching=teaching, auto_send=4))
        journal.store(self.root/'meta.json', meta)
        return serve.Log(log), meta

    def test_only_sent_replies_expose_the_recorded_teaching_stage(self):
        for teaching, stage, source in [('demo','demo','demo'), ('human','human','human'),
                ('combined','demo','selection'), ('combined','compare','selection'),
                ('correct','repeat','selection'), ('correct','vary','selection'),
                ('conflict','contradiction','selection'), ('conflict','revision','selection')]:
            with self.subTest(teaching=teaching, stage=stage):
                log, _ = self.recording(teaching, stage)
                pending = serve.dialogue(self.root, log, 1)
                self.assertNotIn('stage', json.dumps(pending))
                self.assertNotIn('reply', pending['turns'][0])
                sent = serve.dialogue(self.root, log, 2)['turns'][0]
                self.assertEqual(sent['reply']['source'], source)
                self.assertEqual(sent['reply']['stage'], stage)
                self.assertNotIn('Unused choice', json.dumps(sent))
                self.assertNotIn('shown', sent)
                self.assertEqual(serve.dialogue(self.root, log, 1), pending)

    def test_fallback_does_not_report_planned_false_claim(self):
        log, _ = self.recording('conflict', 'contradiction', fallback='timeout')
        turn = serve.dialogue(self.root, log, 3)['turns'][0]
        self.assertEqual(turn['reply']['source'], 'fallback')
        self.assertIsNone(turn['reply']['stage'])
        self.assertNotIn('Unequal', json.dumps(turn))

    def test_pixel_evidence_is_cached_and_filtered_separately_from_acknowledgement(self):
        from . import reply_pixels
        log, _ = self.recording('correct', 'compare', count=96)
        evidence = dict(turns=[dict(id=1, journal_index=4, frame_t=45)])
        with patch.object(reply_pixels, 'audit', return_value=evidence) as audit:
            serve.dialogue(self.root, log, 1)
            audit.assert_not_called()
            shown = serve.dialogue(self.root, log, 3)['turns'][0]
            self.assertIn('shown', shown)
            self.assertNotIn('display', shown)
            self.assertEqual(serve.dialogue(self.root, log, 4)['turns'][0]['display'], dict(step=4,t=45))
            self.assertEqual(serve.dialogue(self.root, log, 3)['turns'][0], shown)
            audit.assert_called_once_with(self.root)

    def test_unmatched_reply_is_reported_only_at_end_and_other_profiles_skip_scan(self):
        from . import reply_pixels
        log, meta = self.recording('dialogue', 'dialogue', count=96)
        evidence = dict(turns=[dict(id=1, journal_index=None, frame_t=None)])
        with patch.object(reply_pixels, 'audit', return_value=evidence) as audit:
            for change in (dict(completed=False), dict(config=dict(keyboard='full')),
                           dict(observations=64), dict(mode='desktop')):
                journal.store(self.root/'meta.json', dict(meta, **change))
                self.assertNotIn('display', serve.dialogue(self.root, log, 3)['turns'][0])
            audit.assert_not_called()
            journal.store(self.root/'meta.json', meta)
            self.assertNotIn('display', serve.dialogue(self.root, log, 94)['turns'][0])
            self.assertIsNone(serve.dialogue(self.root, log, 95)['turns'][0]['display'])
