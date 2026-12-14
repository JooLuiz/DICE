"""The table value passed between table builders and writers."""
from dataclasses import dataclass, field
from typing import Any, List


@dataclass
class Table:
    name: str  # used for the sheet name and the inner CSV file name
    header: List[str]
    rows: List[List[Any]] = field(default_factory=list)
