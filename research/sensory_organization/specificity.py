"""Evaluate the final graph on the same initial, untrained responses to unseen pictures."""

import numpy as np


def scores(traces):
    """For each target/source, compare the same character across two views with different ones.
    Every active target is counted once per other view. Different characters in the same other
    view are the counterfactual, so uniform activity and fixed latencies cannot suffice.
    """
    if len(traces) != 12:
        raise ValueError("need three new views of four characters each")
    times = np.zeros((12, 240), dtype=np.int32)
    for i, spikes in enumerate(traces):
        for cell, t in spikes:
            if cell >= 240:
                times[i, cell - 240] = t
    count = int((times != 0).sum())
    if not count:
        raise ValueError("no response in either additional region")
    indices = np.arange(12)
    same = (indices[:, None] % 4) == (indices[None, :] % 4)
    different_view = (indices[:, None] // 4) != (indices[None, :] // 4)
    coefficient = np.where(different_view, np.where(same, 3, -1), 0)
    # Each source can have more than one spike time across images. Count all pairs
    # within the temporal tolerance, excluding absence of a response on either side.
    result = np.zeros((240, 240), dtype=np.int32)
    for y in np.unique(times[times > 0]):
        target = (times == y).astype(np.int32)
        source = ((times != 0) & (np.abs(times - y) <= 200)).astype(np.int32)
        result += target.T @ coefficient.astype(np.int32) @ source
    # Two other views per active cell, three alternatives in each, six incoming contacts.
    return result / (count * 2 * 3 * 6)


def measure(matrix, rows):
    sources = np.asarray(rows)[240:, :6] - 240
    if sources.shape != (240, 6) or np.any(sources < 0) or np.any(sources >= 240):
        raise ValueError("wrong membership for local inputs")
    return float(matrix[np.arange(240)[:, None], sources].sum())
