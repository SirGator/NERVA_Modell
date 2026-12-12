import unittest

from . import partner, social_train


class SocialTrainingTests(unittest.TestCase):
    def test_timestamps_are_not_visibility(self):
        message = 'ddda'
        choices = partner.scaffold(message)
        events = [dict(type='start'), dict(type='request', text=message, id=1, t=40,
                                          choices=choices, mode='external_ad_scaffold'),
                  dict(type='reply', text=choices[0], id=1, t=46, fallback=None,
                       mode='external_ad_scaffold'), dict(type='shown', t=54, id=1), dict(type='stop')]
        keys = [dict(step=i, key=k, down=10*i) for i,k in enumerate(message, 1)]
        rows = [dict(t=10*i-3) for i in range(1,6)]
        camera = [dict(frame=3, captured=46), dict(frame=6, captured=58)]

        def replay():
            return social_train.align('interactive', events, keys, rows, camera)[0]
        self.assertIsNone(replay()['next_input'])
        self.assertEqual(replay()['camera'], 6)
        rows.append(dict(t=57))
        self.assertEqual(replay()['next_input'], 6)
        events[2]['text'] = 'wrong reply'
        with self.assertRaises(ValueError):
            replay()
        events[2]['text'] = choices[0]
        events[1]['text'] = 'aaad'
        with self.assertRaises(ValueError):
            replay()

    def test_key_ownership_and_previous_copy(self):
        events = [dict(t=i, type=k, origin=owner, values=v) for i,k,owner,v in [
            (1, 'classroom', 'extern', ['free']), (2, 'keys', 'extern', ['f1']),
            (3, 'keys', 'extern', []), (6, 'keys', 'neuronal', ['a']),
            (8, 'keys', 'neuronal', []), (13, 'keys', 'neuronal', [])]]
        rows = [dict(executed=[], keys=['a'], sent=['a'], start=1, end=50000,
                     t=4, decided=5, identical=True),
                dict(executed=['a'], keys=[], sent=[], start=50001, end=100000,
                     t=10, decided=12, identical=True)]
        self.assertEqual(social_train.keyboard('free', rows, events),
                         [dict(step=1, down=6, up=8, key='a')])
        rows[1]['executed'] = []
        with self.assertRaises(ValueError):
            social_train.keyboard('free', rows, events)
        rows[1]['executed'] = ['a']
        events[3]['origin'] = 'extern'
        with self.assertRaises(ValueError):
            social_train.keyboard('free', rows, events)
