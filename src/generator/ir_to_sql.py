from src.ir.nodes import IRQuery


def ir_to_sql(query: IRQuery) -> str:
    if not query.source_table:
        raise ValueError(f"IRQuery for {query.target_table} mangler source_table")

    select_parts = ["*"]

    for assignment in query.assignments:
        select_parts.append(f"{assignment.expression.sql} AS {assignment.target}")

    lines = [
        f"CREATE TABLE {query.target_table} AS",
        "SELECT",
        "  " + ",\n  ".join(select_parts),
        f"FROM {query.source_table}",
    ]

    for join in query.joins:
        join_type = join.join_type.upper() if join.join_type else "INNER"
        if join_type == "UNKNOWN":
            join_type = "INNER"

        join_sql = f"{join_type} JOIN {join.right_table}"
        if join.on:
            join_sql += "\n  ON " + " AND ".join(join.on)

        lines.append(join_sql)

    if query.filters:
        lines.append("WHERE " + " AND ".join(f.sql for f in query.filters))

    return "\n".join(lines) + ";"


def ir_list_to_sql(ir_nodes):
    return [ir_to_sql(node) for node in ir_nodes]