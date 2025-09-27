from dataclasses import dataclass, field
from typing import Dict
import datetime

@dataclass
class BAMarket:
    market_name: str
    market_id: int
    start_time: datetime
    opened: bool = False
    closed: bool = False
