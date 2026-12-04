from abc import ABC, abstractmethod

class Notification(ABC):
    @abstractmethod
    def send(self, recipient, message): ...

class InAppNotification(Notification):
    def __init__(self, db):
        self.db = db
    def send(self, recipient, message):
        self.db.execute("INSERT INTO notices(title,body,channel) VALUES(?,?,?)", (f"To {recipient}", message, "in_app"))
        return "in_app:ok"

class SmsNotification(Notification):
    """`sender` is the external SMS gateway call; injected so tests can mock it."""
    def __init__(self, sender):
        self.sender = sender
    def send(self, recipient, message):
        return self.sender(recipient, message)

class NotificationFactory:
    """FACTORY METHOD pattern (creational): callers ask for a channel by name."""
    @staticmethod
    def create(channel, **deps):
        if channel == "in_app":
            return InAppNotification(deps["db"])
        if channel == "sms":
            return SmsNotification(deps["sender"])
        raise ValueError(f"unknown channel: {channel}")
