from collections import Counter

from src.ast.nodes import DataStepNode, ProcStepNode
from src.dbt.plan_nodes import DbtPlan, DbtPlanNode, DbtTableRef


def split_libname_table(table_name: str):
    if "." in table_name:
        libname, name = table_name.split(".", 1)
        return libname.lower(), name
    return None, table_name


def table_ref_to_dbt_ref(table_ref) -> DbtTableRef:
    libname, name = split_libname_table(table_ref.name)
    return DbtTableRef(libname=libname, name=name)


def normalize_output_ref(ref: DbtTableRef) -> DbtTableRef:
    """
    In SAS, output tables without explicit libname are typically WORK tables.
    Example:
        data out;
    should be treated like:
        data work.out;
    """
    if ref.libname is None:
        return DbtTableRef(libname="work", name=ref.name)
    return ref


def normalize_input_ref_for_matching(ref: DbtTableRef) -> DbtTableRef:
    """
    For dependency matching, treat bare input references as WORK references.
    Example:
        set out;
    should match:
        data out;
    and:
        data work.out;
    """
    if ref.libname is None:
        return DbtTableRef(libname="work", name=ref.name)
    return ref


def canonical_name(ref: DbtTableRef) -> str:
    if ref.libname:
        return f"{ref.libname}.{ref.name}".lower()
    return ref.name.lower()


def make_versioned_name(ref: DbtTableRef, step_index: int) -> str:
    return f"{canonical_name(ref)}__s{step_index}"


def ast_to_dbt_plan(ast_nodes) -> DbtPlan:
    plan = DbtPlan()

    # Keep only DATA steps with outputs, preserving order
    data_steps = []
    for idx, node in enumerate(ast_nodes):
        if isinstance(node, ProcStepNode):
            continue
        if isinstance(node, DataStepNode) and node.output_tables:
            data_steps.append((idx, node))

    # Symbol table: canonical table name -> latest produced versioned name
    latest_version_for_table = {}

    # Intermediate representation of steps before materialization decision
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

            # Bind to the latest earlier produced version if present.
            # Otherwise keep the canonical input key as an external/upstream dependency.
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

        # After resolving this step's inputs, register this step's output as the latest version
        latest_version_for_table[output_key] = output_versioned_name

    # Count downstream usage by resolved versioned input
    usage_counter = Counter()
    for record in step_records:
        for resolved_input in record["resolved_inputs"]:
            usage_counter[resolved_input] += 1

    # Build final plan nodes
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
                    f"WORK table version reused {reuse_count} time downstream"
                )
        else:
            materialization = "model"
            planning_reason = "Non-WORK output is materialized as model"

        plan.nodes.append(
            DbtPlanNode(
                step_index=record["step_index"],
                output_table=output_ref,
                output_versioned_name=output_versioned_name,
                input_tables=record["input_refs"],
                resolved_input_versioned_names=record["resolved_inputs"],
                materialization=materialization,
                reuse_count=reuse_count,
                planning_reason=planning_reason,
            )
        )

    return plan