"""Store bounded recovery state for exact tonic input sequences."""

from collections import OrderedDict

from ..adaptive_layout_replay.recovery import Recovery


class IndexedRecovery:
    def __init__(self, capacity=2):
        if capacity < 1:
            raise ValueError("context capacity must be positive")
        self.capacity = capacity
        self.entries = OrderedDict()

    def for_tonic(self, tonic):
        key = tuple(map(tuple, tonic))
        if key in self.entries:
            self.entries.move_to_end(key)
        else:
            if len(self.entries) == self.capacity:
                self.entries.popitem(last=False)
            self.entries[key] = Recovery()
        return self.entries[key]
