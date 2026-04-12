from src.ast.nodes import MergeNode, ByNode, SubsettingIfNode, DataStepNode


def detect_join_type(statements, merge_node):
    flags = [t.options.get("in") for t in merge_node.tables if t.options.get("in")]

    subsetting_ifs = [
        stmt for stmt in statements
        if isinstance(stmt, SubsettingIfNode)
    ]

    # No subsetting IF means SAS MERGE BY keeps rows from both sides
    if not subsetting_ifs:
        return "full"

    # If we do not have IN= flags, we cannot safely infer inner/left/right
    if len(flags) < 2:
        return "unknown"

    left_flag = flags[0].lower()
    right_flag = flags[1].lower()

    for stmt in subsetting_ifs:
        cond = stmt.condition.lower().strip()
        cond = " ".join(cond.split())

        if cond == f"{left_flag} and {right_flag}":
            return "inner"

        if cond == f"{right_flag} and {left_flag}":
            return "inner"

        if cond == f"{left_flag} or {right_flag}":
            return "full"

        if cond == f"{right_flag} or {left_flag}":
            return "full"

        if cond == left_flag:
            return "left"

        if cond == right_flag:
            return "right"

    return "unknown"


def enrich_merge_nodes(data_step: DataStepNode):
    statements = data_step.statements

    for i, stmt in enumerate(statements):
        if isinstance(stmt, MergeNode):

            if i + 1 < len(statements) and isinstance(statements[i + 1], ByNode):
                stmt.by = statements[i + 1].variables

            stmt.join_type = detect_join_type(statements, stmt)
