"""Align external turns, neural decisions and physical presses after classroom runs.

Input and decision indices are one-based, camera frames are zero-based. A shown
acknowledgement records GUI acceptance. The next sampled frame can still precede
the corresponding repaint. Use the images to confirm visibility independently.
"""
import argparse
from bisect import bisect_left
from collections import Counter
import json
from pathlib import Path

from . import classroom, journal, partner
from .rate_audit import CONFIG, frame


def read(path):
    events = [json.loads(line) for line in path.read_bytes().splitlines()]
    if any(a['t'] > b['t'] for a, b in zip(events, events[1:]) if 't' in a):
        raise ValueError(f'non-monotone {path.name}')
    return events


def keyboard(arm, rows, events):
    """Match both edges of every physical key and the actual next-window copy."""
    expected = []
    actual = []
    for a in events:
        actual.append((a['type'], a['origin'], a['values']))
    cursor = []
    previous = []
    for i, row in enumerate(rows):
        if i == 0 or i == 32 and arm == 'mixed':
            marker, key = (arm, classroom.KEYS[arm]) if not i else ('solo', 'f1')
            expected.extend([('classroom', 'extern', [marker]), ('keys', 'extern', [key]),
                             ('keys', 'extern', [])])
        sent = row['sent']
        if (row['executed'] != previous or row['keys'] != sent or sent not in ([], ['a'], ['d'])
                or row['start'] != i*50000+1 or row['end'] != (i+1)*50000
                or row['t'] > row['decided'] or row['identical'] is not True):
            raise ValueError(f'invalid decision at {i+1}')
        cursor.append(len(expected))
        expected.append(('keys', 'neuronal', sent))
        if sent:
            expected.append(('keys', 'neuronal', []))
        previous = sent
    if expected != actual:
        raise ValueError('external mode changes or physical key events differ')
    presses = []
    for i, (row, pos) in enumerate(zip(rows, cursor, strict=True)):
        if not events[pos-1]['t'] <= row['t'] <= row['decided'] <= events[pos]['t']:
            raise ValueError('keyboard outside its observation interval')
        if row['sent']:
            presses.append(dict(step=i+1, down=events[pos]['t'], up=events[pos+1]['t'],
                                key=row['sent'][0]))
    return presses


def align(arm, events, presses, rows, camera):
    """A four-character packet can only come from transmitted neural keys."""
    cutoff = 32 if arm == 'mixed' else len(rows)
    text = ''.join(p['key'] for p in presses if p['step'] <= cutoff)
    packets = [text[i:i+4] for i in range(0, len(text)-3, 4)]
    if not events or events[0]['type'] != 'start' or events[-1]['type'] != 'stop':
        raise ValueError('missing bridge lifetime')
    if len(events) != 2 + 3*len(packets):
        raise ValueError('incomplete or unexpected turn, retain original log for diagnosis')
    observations = [r['t'] for r in rows[:cutoff]]
    captures = [c['captured'] for c in camera]
    turns = []
    for i, message in enumerate(packets):
        ask, reply, shown = events[1+3*i:4+3*i]
        if (any(e['id'] != i+1 for e in (ask, reply, shown))
                or [e['type'] for e in (ask, reply, shown)] != ['request', 'reply', 'shown']
                or ask['text'] != message or ask['choices'] != partner.scaffold(message)
                or ask['mode'] != 'external_ad_scaffold' or ask['mode'] != reply['mode']
                or not presses[4*i+3]['down'] <= ask['t'] <= reply['t'] <= shown['t']
                or reply['text'] not in ([partner.REFUSAL] if reply['fallback'] else ask['choices'])):
            raise ValueError(f'dialogue turn {i+1} is inconsistent')
        next_frame = bisect_left(captures, shown['t'])
        next_step = bisect_left(observations, shown['t'])
        turns.append(dict(id=i+1, from_step=presses[4*i]['step'], through=presses[4*i+3]['step'],
                          request=message, answer=reply['text'], fallback=reply['fallback'],
                          requested=ask['t'], replied=reply['t'], accepted=shown['t'],
                          camera=camera[next_frame]['frame'] if next_frame < len(camera) else None,
                          next_input=next_step+1 if next_step < len(observations) else None))
    return turns


def trial(path, arm):
    meta = journal.validated(path)
    social = meta['social']
    linked = arm in ('interactive', 'mixed')
    state = meta['native']
    if (social['arm'] != arm or social['midpoint'] != 32 or social['auto_send'] != 4
            or meta['config'] != dict(CONFIG, seed=71, rate_correction=True)
            or bool(social['model']) != linked or 'dialog' not in meta['guest_devices']
            or meta['observations'] != 64 or meta['parent'] or 'document' in meta or 'task' in meta
            or meta['mode'] != 'tap' or meta['act_every'] != 1 or meta['delay'] != .68
            or journal.fingerprint(path/'model.nvm') != state['sha256']):
        raise ValueError('unexpected pilot settings or modified checkpoint')
    rows = list(journal.entries(path))
    if len(rows) != 64 or state['offset'] != 64 or state['last_sent'] != rows[-1]['sent']:
        raise ValueError('incomplete pilot')
    for key in set(r['image'] for r in rows):
        if frame(path, key).size != (1280, 800):
            raise ValueError('incomplete desktop')
    actions = read(path/'actions.jsonl')
    presses = keyboard(arm, rows, actions)
    camera = read(path/'clock.jsonl')
    if (camera[0]['start'] != meta['clock'] or actions[0]['t'] < meta['clock']
            or actions[-1]['t'] > camera[-1]['captured']
            or any(a['captured'] >= b['captured'] for a,b in zip(camera, camera[1:]))):
        raise ValueError('inconsistent camera clock')
    log = path/'dialogue.jsonl'
    if linked != log.exists() or linked and meta['dialogue_sha256'] != journal.fingerprint(log):
        raise ValueError('missing, unexpected or modified transcript')
    turns = []
    if linked:
        events = read(log)
        if (events[0]['model'] != social['model'] or events[0]['t'] < meta['clock']
                or arm == 'mixed' and events[-1]['t'] >= rows[32]['t']):
            raise ValueError('wrong partner or late shutdown')
        turns = align(arm, events, presses, rows, camera)
    return dict(binary=meta['binary'], iso=meta['iso'], image=social['image'],
                header=journal.fingerprint(path/'header.json.gz'), journal=meta['journal_sha256'],
                checkpoint=state['sha256'], pending=state['last_sent'], turns=turns,
                fallbacks=sum(bool(t['fallback']) for t in turns),
                camera_frames=camera[-1]['frame']+1, repeated=sum(c['repeated'] for c in camera),
                presses=presses, counts=Counter(p['key'] for p in presses),
                movement=sum(r['movement'] for r in rows), formed=sum(r['formed'] for r in rows),
                removed=sum(r['removed'] for r in rows), spikes=sum(r['spikes'] for r in rows)), rows


def audit(folders):
    results, rows = {}, {}
    if len(set(p.resolve() for p in folders)) != 4:
        raise ValueError('expected four separate sessions')
    for arm, path in zip(classroom.KEYS, folders, strict=True):
        results[arm], rows[arm] = trial(path, arm)
        if any(results[arm][k] != results['free'][k] for k in ('binary', 'iso', 'header', 'image')):
            raise ValueError('different initial model or guest build')
    pairs = list(zip(rows['interactive'], rows['mixed'], strict=True))
    first = {k: next((i for i,(l,r) in enumerate(pairs,1) if l[k] != r[k]), None)
             for k in ('image', 'executed', 'motor', 'sent')}
    return dict(arms=results, first_interactive_mixed_difference=first)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', type=Path, nargs=4, help='free, static, interactive, mixed')
    print(json.dumps(audit(parser.parse_args().folders), indent=2, allow_nan=False))
