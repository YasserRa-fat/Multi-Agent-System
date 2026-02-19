"""
message_bus.py
--------------
A simple in-memory publish/subscribe message bus.

Agents post structured messages to named "channels".
Other agents read from those channels.

This keeps agents loosely coupled — they don't hold
direct references to each other, only to the bus.
"""

from typing import Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Message:
    sender: str
    channel: str
    content: Any
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class MessageBus:
    def __init__(self):
        self._channels: dict[str, list[Message]] = {}

    def publish(self, sender: str, channel: str, content: Any) -> None:
        """Post a message to a channel."""
        msg = Message(sender=sender, channel=channel, content=content)
        if channel not in self._channels:
            self._channels[channel] = []
        self._channels[channel].append(msg)
        print(f"  [Bus] {sender} → channel '{channel}' ({len(str(content))} chars)")

    def read_latest(self, channel: str) -> Message | None:
        """Read the most recent message from a channel."""
        messages = self._channels.get(channel, [])
        return messages[-1] if messages else None

    def read_all(self, channel: str) -> list[Message]:
        """Read all messages from a channel."""
        return self._channels.get(channel, [])

    def channel_summary(self) -> dict:
        """Debug: show how many messages are on each channel."""
        return {ch: len(msgs) for ch, msgs in self._channels.items()}