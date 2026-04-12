import re
from typing import List

from src.ast.nodes import (
    StatementNode,
    AssignmentNode,
    IfNode,
    LoopNode,
    OutputNode,
    IncrementNode,
    RetainNode,
    ByNode,
    DeleteNode,
    SubsettingIfNode,
    DropNode  # ✅ NEW
)

from src.parser.expression_parser import ExpressionParser


class SASStatementParser:

    def __init__(self, code: str):
        self.code = code
        self.expr_parser = ExpressionParser()

    def parse(self) -> List[StatementNode]:
        statements = self._split_statements()

        root: List[StatementNode] = []
        stack: List[List[StatementNode]] = [root]

        for stmt in statements:
            stmt = stmt.strip()
            if not stmt:
                continue

            if self._is_data(stmt) or self._is_set(stmt) or self._is_run(stmt):
                continue

            # SUBSETTING IF (if cond;)
            m = re.match(r"^if\s+(.+)$", stmt, re.IGNORECASE)
            if m and "then" not in stmt.lower():
                stack[-1].append(SubsettingIfNode(condition=m.group(1)))
                continue

            # BY
            by = self._parse_by(stmt)
            if by:
                stack[-1].append(by)
                continue

            # RETAIN
            retain = self._parse_retain(stmt)
            if retain:
                stack[-1].append(retain)
                continue

            # ✅ DROP (NEW)
            drop = self._parse_drop(stmt)
            if drop:
                stack[-1].append(drop)
                continue

            # IF ... DO
            if_node = self._parse_if_do(stmt)
            if if_node:
                stack[-1].append(if_node)
                stack.append(if_node.body)
                continue

            # END
            if self._is_end(stmt):
                if len(stack) > 1:
                    stack.pop()
                continue

            # SINGLE LINE IF
            single_if = self._parse_single_if(stmt)
            if single_if:
                stack[-1].append(single_if)
                continue

            # ELSE
            else_stmt = self._parse_else(stmt)
            if else_stmt:
                last_if = self._find_last_if(stack[-1])
                if last_if:
                    if last_if.else_body is None:
                        last_if.else_body = []
                    last_if.else_body.append(else_stmt)
                continue

            # LOOP
            loop = self._parse_loop(stmt)
            if loop:
                stack[-1].append(loop)
                stack.append(loop.body)
                continue

            # INCREMENT
            inc = self._parse_increment(stmt)
            if inc:
                stack[-1].append(inc)
                continue

            # OUTPUT
            if stmt.lower() == "output":
                stack[-1].append(OutputNode())
                continue

            # DELETE
            if stmt.lower() == "delete":
                stack[-1].append(DeleteNode())
                continue

            # ASSIGNMENT
            assign = self._parse_assignment(stmt)
            if assign:
                stack[-1].append(assign)
                continue

            print(f"⚠️ Unknown: {stmt}")

        return root

    # ---------------------------
    # PARSERS
    # ---------------------------

    def _parse_drop(self, stmt):  # ✅ NEW
        m = re.match(r"^drop\s+(.+)$", stmt, re.IGNORECASE)
        if m:
            return DropNode([v.strip() for v in m.group(1).split()])
        return None

    def _parse_by(self, stmt):
        m = re.match(r"^by\s+(.+)$", stmt, re.IGNORECASE)
        if m:
            return ByNode([v.strip() for v in m.group(1).split()])
        return None

    def _parse_retain(self, stmt):
        m = re.match(r"^retain\s+(.+)$", stmt, re.IGNORECASE)
        if m:
            return RetainNode([v.strip() for v in m.group(1).split()])
        return None

    def _parse_if_do(self, stmt):
        m = re.match(r"^if\s+(.+?)\s+then\s+do$", stmt, re.IGNORECASE)
        if m:
            return IfNode(condition=m.group(1))
        return None

    def _parse_single_if(self, stmt):
        m = re.match(r"^if\s+(.+?)\s+then\s+(.+)$", stmt, re.IGNORECASE)
        if not m:
            return None

        cond = m.group(1)
        action = m.group(2).strip()

        body_node = self._parse_inline(action)

        if body_node:
            return IfNode(condition=cond, body=[body_node])

        return IfNode(condition=cond, body=[])

    def _parse_else(self, stmt):
        m = re.match(r"^else\s+(.+)$", stmt, re.IGNORECASE)
        if not m:
            return None
        return self._parse_inline(m.group(1))

    def _parse_inline(self, stmt):
        stmt = stmt.strip()

        if stmt.lower() == "delete":
            return DeleteNode()

        nested_if = self._parse_single_if(stmt)
        if nested_if:
            return nested_if

        m = re.match(r"^if\s+(.+)$", stmt, re.IGNORECASE)
        if m:
            return SubsettingIfNode(condition=m.group(1))

        if stmt.lower() == "output":
            return OutputNode()

        inc = self._parse_increment(stmt)
        if inc:
            return inc

        return self._parse_assignment(stmt)

    def _parse_increment(self, stmt):
        m = re.match(r"^(\w+)\s*\+\s*(.+)$", stmt)
        if m:
            return IncrementNode(m.group(1), m.group(2))
        return None

    def _parse_loop(self, stmt):
        m = re.match(r"^do\s+(\w+)\s*=\s*(.+?)\s+to\s+(.+)$", stmt, re.IGNORECASE)
        if m:
            return LoopNode(m.group(1), m.group(2), m.group(3))
        return None

    def _parse_assignment(self, stmt):
        m = re.match(r"^(\w+)\s*=\s*(.+)$", stmt, re.DOTALL)
        if m:
            return AssignmentNode(m.group(1), self.expr_parser.parse(m.group(2)))
        return None

    # ---------------------------
    # HELPERS
    # ---------------------------

    def _split_statements(self):
        return [s.strip() for s in self.code.split(";") if s.strip()]

    def _is_end(self, stmt):
        return stmt.lower() == "end"

    def _is_data(self, stmt):
        return stmt.lower().startswith("data ")

    def _is_set(self, stmt):
        return stmt.lower().startswith("set ")

    def _is_run(self, stmt):
        return stmt.lower() == "run"

    def _find_last_if(self, statements):
        for s in reversed(statements):
            if isinstance(s, IfNode):
                return s
        return None