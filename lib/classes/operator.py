from typing import List
from dataclasses import dataclass
import enum

class Associativity(enum.Enum):
    """
    ...
    """

    LEFT = 1
    RIGHT = 2
    NONE = 3

@dataclass
class Operator:
    """
    ...
    """
    
    op_name: str
    operands: List[str]
    associativity: Associativity
    priority: int
