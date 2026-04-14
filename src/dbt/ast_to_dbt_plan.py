from collections import Counter, defaultdict
from typing import Dict, Set, List, Tuple

from src.ast.nodes import DataStepNode, ProcStepNode
from src.dbt.plan_nodes import (
    DbtPlan,
    DbtPlanNode,
    DbtTableRef,
    DbtModelCte,
    DbtModelPlan,
    DbtSourceSuggestion,
    DbtDependencyRef,
)


def split_libname_table(table_name: str):
    if "." in table_name:
        libname, name = table_name.split(".", 1)
        return libname.lower(), name.lower()
    return None, table_name.lower()


def table_ref_to_dbt_ref(table_ref) -> DbtTableRef:
    libname, name = split_libname_table(table_ref.name)
    return DbtTableRef(libname=libname, name=name)


def normalize_output_ref(ref: DbtTableRef) -> DbtTableRef:
    """
    I SAS er outputtabeller uden eksplicit libname typisk WORK-tabeller.
    Eksempel:
        data out;
    behandles som:
        data work.out;
    """
    if ref.libname is None:
        return DbtTableRef(libname="work", name=ref.name.lower())
    return DbtTableRef(
        libname=ref.libname.lower() if ref.libname else None,
        name=ref.name.lower(),
    )


def normalize_input_ref_for_matching(ref: DbtTableRef) -> DbtTableRef:
    """
    For dependency matching behandles bare input references som WORK.
    Eksempel:
        set out;
    matcher både:
        data out;
    og:
        data work.out;
    """
    if ref.libname is None:
        return DbtTableRef(libname="work", name=ref.name.lower())
    return DbtTableRef(
        libname=ref.libname.lower() if ref.libname else None,
        name=ref.name.lower(),
    )


def canonical_name(ref: DbtTableRef) -> str:
    if ref.libname:
        return f"{ref.libname}.{ref.name}".lower()
    return ref.name.lower()


def make_versioned_name(ref: DbtTableRef, step_index: int) -> str:
    return f"{canonical_name(ref)}__s{step_index}"


def sanitize_identifier(name: str) -> str:
    chars = []
    prev_was_underscore = False

    for ch in name.lower():
        if ch.isalnum():
            chars.append(ch)
            prev_was_underscore = False
        else:
            if not prev_was_underscore:
                chars.append("_")
                prev_was_underscore = True

    cleaned = "".join(chars).strip("_")
    return cleaned or "unnamed"


def make_model_name(ref: DbtTableRef, materialization: str) -> str:
    """
    Navngivning:
    - non-work outputs -> stg_<libname>__<table>
    - work outputs som bliver model -> int_<table>
    """
    table_part = sanitize_identifier(ref.name)

    if ref.libname and ref.libname != "work":
        lib_part = sanitize_identifier(ref.libname)
        return f"stg_{lib_part}__{table_part}"

    if materialization == "model":
        return f"int_{table_part}"

    return table_part


def make_cte_name(ref: DbtTableRef, step_index: int, duplicate_count: int) -> str:
    base = f"cte_{sanitize_identifier(ref.name)}"
    if duplicate_count > 1:
        return f"{base}__s{step_index}"
    return base


def render_ref(model_name: str) -> str:
    return "{{ ref('" + model_name + "') }}"


def render_source(source_name: str, table_name: str) -> str:
    return "{{ source('" + source_name + "', '" + table_name + "') }}"


def ast_to_dbt_plan(ast_nodes) -> DbtPlan:
    plan = DbtPlan()

    # Kun DATA steps med output beholdes, i original rækkefølge
    data_steps = []
    for idx, node in enumerate(ast_nodes):
        if isinstance(node, ProcStepNode):
            continue
        if isinstance(node, DataStepNode) and node.output_tables:
            data_steps.append((idx, node))

    # Symbol table:
    # canonical table name -> senest producerede version
    latest_version_for_table: Dict[str, str] = {}

    # Midlertidige step-records før vi afgør model/cte
    step_records = []

    for step_index, node in data_steps:
        raw_output_ref = table_ref_to_dbt_ref(node.output_tables[0])
        output_ref = normalize_output_ref(raw_output_ref)
        output_key = canonical_name(output_ref)
        output_versioned_name = make_versioned_name(output_ref, step_index)

        input_refs = [table_ref_to_dbt_ref(t) for t in node.input_tables]

        resolved_inputs = []
        for input_ref in input_refs:
            normalized_input = normalize_input_ref_for_matching(input_ref)
            input_key = canonical_name(normalized_input)

            # Bind input til seneste tidligere producerede version hvis den findes.
            # Ellers behold canonical input key som external/upstream dependency.
            resolved_version = latest_version_for_table.get(input_key, input_key)
            resolved_inputs.append(resolved_version)

        step_records.append(
            {
                "step_index": step_index,
                "output_ref": output_ref,
                "output_key": output_key,
                "output_versioned_name": output_versioned_name,
                "input_refs": input_refs,
                "resolved_inputs": resolved_inputs,
            }
        )

        latest_version_for_table[output_key] = output_versioned_name

    # Tæl downstream usage og byg adjacency map
    usage_counter = Counter()
    downstream_map = defaultdict(list)
    cte_base_name_counter = Counter()

    for record in step_records:
        consumer_version = record["output_versioned_name"]
        for resolved_input in record["resolved_inputs"]:
            usage_counter[resolved_input] += 1
            downstream_map[resolved_input].append(consumer_version)

    # Først: afgør materialization
    model_name_counter = Counter()

    for record in step_records:
        output_ref = record["output_ref"]
        output_versioned_name = record["output_versioned_name"]
        reuse_count = usage_counter[output_versioned_name]

        if output_ref.libname == "work":
            if reuse_count > 1:
                materialization = "model"
                planning_reason = (
                    f"WORK table version reused {reuse_count} times downstream"
                )
            else:
                materialization = "cte"
                planning_reason = (
                    f"WORK table version reused {reuse_count} time(s) downstream"
                )
        else:
            materialization = "model"
            planning_reason = "Non-WORK output is materialized as model"

        record["materialization"] = materialization
        record["reuse_count"] = reuse_count
        record["planning_reason"] = planning_reason
        record["downstream_versioned_names"] = sorted(
            downstream_map.get(output_versioned_name, [])
        )

        if materialization == "model":
            base_model_name = make_model_name(output_ref, materialization)
            model_name_counter[base_model_name] += 1

            if model_name_counter[base_model_name] == 1:
                model_name = base_model_name
            else:
                model_name = f"{base_model_name}__s{record['step_index']}"

            suggested_file_name = f"{model_name}.sql"
            suggested_ref_name = model_name
            suggested_cte_name = None
        else:
            model_name = None
            suggested_file_name = None
            suggested_ref_name = None

            cte_base_name = f"cte_{sanitize_identifier(output_ref.name)}"
            cte_base_name_counter[cte_base_name] += 1
            suggested_cte_name = make_cte_name(
                output_ref,
                record["step_index"],
                cte_base_name_counter[cte_base_name],
            )

        record["model_name"] = model_name
        record["suggested_file_name"] = suggested_file_name
        record["suggested_ref_name"] = suggested_ref_name
        record["suggested_cte_name"] = suggested_cte_name

    # Byg lookup til senere
    node_by_version = {}
    model_name_by_version = {}
    cte_name_by_version = {}

    for record in step_records:
        node = DbtPlanNode(
            step_index=record["step_index"],
            output_table=record["output_ref"],
            output_versioned_name=record["output_versioned_name"],
            input_tables=record["input_refs"],
            resolved_input_versioned_names=record["resolved_inputs"],
            materialization=record["materialization"],
            reuse_count=record["reuse_count"],
            planning_reason=record["planning_reason"],
            model_name=record["model_name"],
            owning_model_name=None,
            downstream_versioned_names=record["downstream_versioned_names"],
            suggested_file_name=record["suggested_file_name"],
            suggested_ref_name=record["suggested_ref_name"],
            suggested_cte_name=record["suggested_cte_name"],
            rendered_dependencies=[],
        )

        plan.nodes.append(node)
        node_by_version[node.output_versioned_name] = node

        if node.materialization == "model" and node.model_name:
            model_name_by_version[node.output_versioned_name] = node.model_name

        if node.materialization == "cte" and node.suggested_cte_name:
            cte_name_by_version[node.output_versioned_name] = node.suggested_cte_name

    source_suggestions_map: Dict[Tuple[str, str], DbtSourceSuggestion] = {}
    assigned_cte_versions: Set[str] = set()

    def classify_dependency(version_name: str) -> DbtDependencyRef:
        producer = node_by_version.get(version_name)

        # Ekstern source / ikke produceret i pipeline
        if producer is None:
            if "." in version_name:
                libname, table_name = version_name.split(".", 1)
            else:
                libname, table_name = "unknown", version_name

            source_name = sanitize_identifier(libname)
            source_table_name = sanitize_identifier(table_name)
            rendered = render_source(source_name, source_table_name)

            key = (source_name, source_table_name)
            if key not in source_suggestions_map:
                source_suggestions_map[key] = DbtSourceSuggestion(
                    source_name=source_name,
                    table_name=source_table_name,
                    rendered_source_call=rendered,
                )

            return DbtDependencyRef(
                dependency_type="source",
                target=f"{source_name}.{source_table_name}",
                rendered=rendered,
            )

        if producer.materialization == "model":
            model_name = producer.model_name or producer.output_versioned_name
            return DbtDependencyRef(
                dependency_type="ref",
                target=model_name,
                rendered=render_ref(model_name),
            )

        cte_name = producer.suggested_cte_name or producer.output_versioned_name
        return DbtDependencyRef(
            dependency_type="cte",
            target=cte_name,
            rendered=cte_name,
        )

    def collect_for_model(version_name: str, state: dict):
        """
        Samler alle upstream CTE'er til en given model.
        CTE'er lægges i dependency-rækkefølge:
        først deres egne dependencies, derefter CTE'en selv.
        """
        producer = node_by_version.get(version_name)

        # Ekstern source / ikke produceret i pipeline
        if producer is None:
            dep = classify_dependency(version_name)
            state["external_sources"].append(dep.target)
            state["rendered_model_dependencies"].append(dep)
            return

        # Upstream model -> dbt ref dependency
        if producer.materialization == "model":
            model_name = producer.model_name or producer.output_versioned_name
            if model_name != state["model_name"]:
                state["depends_on_models"].append(model_name)
                state["rendered_model_dependencies"].append(
                    DbtDependencyRef(
                        dependency_type="ref",
                        target=model_name,
                        rendered=render_ref(model_name),
                    )
                )
            return

        # Kun CTE path herfra
        if version_name in state["visited_ctes"]:
            return

        state["visited_ctes"].add(version_name)

        for upstream in producer.resolved_input_versioned_names:
            collect_for_model(upstream, state)

        rendered_dependencies = [
            classify_dependency(upstream)
            for upstream in producer.resolved_input_versioned_names
        ]

        state["ctes"].append(
            DbtModelCte(
                cte_name=producer.suggested_cte_name or producer.output_versioned_name,
                output_table=producer.output_table,
                step_index=producer.step_index,
                depends_on_versioned_names=list(
                    producer.resolved_input_versioned_names
                ),
                rendered_dependencies=rendered_dependencies,
                planning_reason=producer.planning_reason,
            )
        )

        assigned_cte_versions.add(version_name)
        producer.owning_model_name = state["model_name"]

    # Render dependencies pr. node
    for node in plan.nodes:
        node.rendered_dependencies = [
            classify_dependency(dep)
            for dep in node.resolved_input_versioned_names
        ]

    # Byg modelplaner
    for node in plan.nodes:
        if node.materialization != "model":
            continue

        state = {
            "model_name": node.model_name or node.output_versioned_name,
            "depends_on_models": [],
            "external_sources": [],
            "rendered_model_dependencies": [],
            "ctes": [],
            "visited_ctes": set(),
        }

        for upstream in node.resolved_input_versioned_names:
            collect_for_model(upstream, state)

        # de-dup med stable order
        dedup_dep_models = []
        seen_dep_models = set()
        for item in state["depends_on_models"]:
            if item not in seen_dep_models:
                seen_dep_models.add(item)
                dedup_dep_models.append(item)

        dedup_external = []
        seen_external = set()
        for item in state["external_sources"]:
            if item not in seen_external:
                seen_external.add(item)
                dedup_external.append(item)

        dedup_rendered = []
        seen_rendered = set()
        for dep in state["rendered_model_dependencies"]:
            key = (dep.dependency_type, dep.target, dep.rendered)
            if key not in seen_rendered:
                seen_rendered.add(key)
                dedup_rendered.append(dep)

        depends_on_sources = [
            dep.target
            for dep in dedup_rendered
            if dep.dependency_type == "source"
        ]

        plan.models.append(
            DbtModelPlan(
                model_name=state["model_name"],
                model_file_name=f"{state['model_name']}.sql",
                ref_name=state["model_name"],
                output_table=node.output_table,
                step_index=node.step_index,
                output_versioned_name=node.output_versioned_name,
                depends_on_models=dedup_dep_models,
                depends_on_sources=depends_on_sources,
                external_sources=dedup_external,
                rendered_model_dependencies=dedup_rendered,
                ctes=state["ctes"],
                planning_reason=node.planning_reason,
            )
        )

        node.owning_model_name = state["model_name"]

    # CTE'er som ikke ender under nogen model
    for node in plan.nodes:
        if (
            node.materialization == "cte"
            and node.output_versioned_name not in assigned_cte_versions
        ):
            plan.unassigned_ctes.append(node.output_versioned_name)

    plan.source_suggestions = sorted(
        source_suggestions_map.values(),
        key=lambda x: (x.source_name, x.table_name),
    )

    return plan