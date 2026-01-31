from dataclasses import dataclass
from typing import Optional


@dataclass
class SendResult:
    status: str
    error: Optional[str] = None
    info: Optional[str] = None
    article_url: Optional[str] = None
