from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class DbtTableRef:
    libname: Optional[str]
    name: str

    @property
    def full_name(self) -> str:
        if self.libname:
            return f"{self.libname}.{self.name}"
        return self.name


@dataclass
class DbtPlanNode:
    step_index: int
    output_table: DbtTableRef
    output_versioned_name: str
    input_tables: List[DbtTableRef] = field(default_factory=list)
    resolved_input_versioned_names: List[str] = field(default_factory=list)
    materialization: str = "model"   # "model" eller "cte"
    reuse_count: int = 0
    planning_reason: str = ""


@dataclass
class DbtPlan:
    nodes: List[DbtPlanNode] = field(default_factory=list)