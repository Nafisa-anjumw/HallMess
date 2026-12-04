from collections import defaultdict

class EventBus:
    """OBSERVER pattern (behavioral): services publish, subscribers react."""
    def __init__(self):
        self._subs = defaultdict(list)

    def subscribe(self, event, handler):
        self._subs[event].append(handler)

    def publish(self, event, payload):
        for handler in list(self._subs[event]):
            handler(payload)
