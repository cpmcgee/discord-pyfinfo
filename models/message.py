from datetime import datetime
from dataclasses import dataclass


@dataclass
class Message:
    sender: str
    content: str
    timestamp: datetime
    is_user: bool