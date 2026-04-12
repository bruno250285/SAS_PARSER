from src.ast.nodes import (
    DataStepNode,
    ProcStepNode,
    AssignmentNode,
    DropNode,
    SubsettingIfNode,
    MergeNode,
    LiteralNode,
    VariableNode,
    BinaryOpNode,
    FunctionCallNode,
)
from src.ir.nodes import IRQuery, IRAssignment, IRExpression, IRJoin


def expression_to_sql(expr) -> str:
    if isinstance(expr, LiteralNode):
        return expr.value

    if isinstance(expr, VariableNode):
        return expr.name

    if isinstance(expr, BinaryOpNode):
        left = expression_to_sql(expr.left)
        right = expression_to_sql(expr.right)
        return f"({left} {expr.op} {right})"

    if isinstance(expr, FunctionCallNode):
        args_sql = ", ".join(expression_to_sql(arg) for arg in expr.args)
        return f"{expr.name.upper()}({args_sql})"

    raise TypeError(f"Unsupported expression node: {type(expr).__name__}")


def data_step_to_ir(node: DataStepNode) -> IRQuery:
    target_table = node.output_tables[0].name if node.output_tables else "UNKNOWN_TARGET"
    source_table = node.input_tables[0].name if node.input_tables else None

    query = IRQuery(
        target_table=target_table,
        source_table=source_table,
    )

    for stmt in node.statements:
        if isinstance(stmt, AssignmentNode):
            query.assignments.append(
                IRAssignment(
                    target=stmt.target,
                    expression=IRExpression(sql=expression_to_sql(stmt.expression)),
                )
            )

        elif isinstance(stmt, DropNode):
            query.drop_columns.extend(stmt.variables)

        elif isinstance(stmt, SubsettingIfNode):
            query.filters.append(IRExpression(sql=stmt.condition))

        elif isinstance(stmt, MergeNode):
            if stmt.tables:
                query.source_table = stmt.tables[0].name

                for right in stmt.tables[1:]:
                    on_conditions = [
                        f"{stmt.tables[0].name}.{by_var} = {right.name}.{by_var}"
                        for by_var in stmt.by
                    ]

                    query.joins.append(
                        IRJoin(
                            right_table=right.name,
                            join_type=stmt.join_type,
                            on=on_conditions,
                        )
                    )

    return query


def ast_to_ir(ast_nodes):
    ir_nodes = []

    for node in ast_nodes:
        if isinstance(node, DataStepNode):
            ir_nodes.append(data_step_to_ir(node))
        elif isinstance(node, ProcStepNode):
            continue

    return ir_nodes