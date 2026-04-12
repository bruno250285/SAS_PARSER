from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class IRExpression:
    sql: str


@dataclass
class IRAssignment:
    target: str
    expression: IRExpression


@dataclass
class IRJoin:
    right_table: str
    join_type: str
    on: List[str] = field(default_factory=list)


@dataclass
class IRQuery:
    target_table: str
    source_table: Optional[str] = None
    joins: List[IRJoin] = field(default_factory=list)
    assignments: List[IRAssignment] = field(default_factory=list)
    filters: List[IRExpression] = field(default_factory=list)
    drop_columns: List[str] = field(default_factory=list)