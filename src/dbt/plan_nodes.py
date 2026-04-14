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
class DbtDependencyRef:
    dependency_type: str   # "ref" | "source" | "cte"
    target: str
    rendered: str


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

    # Model / ownership
    model_name: Optional[str] = None
    owning_model_name: Optional[str] = None
    downstream_versioned_names: List[str] = field(default_factory=list)

    # Naming suggestions
    suggested_file_name: Optional[str] = None
    suggested_ref_name: Optional[str] = None
    suggested_cte_name: Optional[str] = None

    # Upstream rendering suggestions
    rendered_dependencies: List[DbtDependencyRef] = field(default_factory=list)


@dataclass
class DbtModelCte:
    cte_name: str
    output_table: DbtTableRef
    step_index: int
    depends_on_versioned_names: List[str] = field(default_factory=list)
    rendered_dependencies: List[DbtDependencyRef] = field(default_factory=list)
    planning_reason: str = ""


@dataclass
class DbtModelPlan:
    model_name: str
    model_file_name: str
    ref_name: str
    output_table: DbtTableRef
    step_index: int
    output_versioned_name: str

    depends_on_models: List[str] = field(default_factory=list)
    depends_on_sources: List[str] = field(default_factory=list)
    external_sources: List[str] = field(default_factory=list)

    rendered_model_dependencies: List[DbtDependencyRef] = field(default_factory=list)
    ctes: List[DbtModelCte] = field(default_factory=list)

    planning_reason: str = ""


@dataclass
class DbtSourceSuggestion:
    source_name: str
    table_name: str
    rendered_source_call: str


@dataclass
class DbtPlan:
    nodes: List[DbtPlanNode] = field(default_factory=list)
    models: List[DbtModelPlan] = field(default_factory=list)
    source_suggestions: List[DbtSourceSuggestion] = field(default_factory=list)
    unassigned_ctes: List[str] = field(default_factory=list)