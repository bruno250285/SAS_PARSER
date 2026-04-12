# parser/expression_parser.py

import re
from src.ast.nodes import (
    LiteralNode,
    VariableNode,
    BinaryOpNode,
    FunctionCallNode
)


class ExpressionParser:

    def parse(self, expr: str):
        expr = expr.strip()

        # ---------------------------
        # Binary ops
        # ---------------------------
        for op in ["+", "-", "*", "/"]:
            parts = self._split_outside_parentheses(expr, op)
            if len(parts) == 2:
                return BinaryOpNode(
                    left=self.parse(parts[0]),
                    op=op,
                    right=self.parse(parts[1])
                )

        # ---------------------------
        # Function call
        # ---------------------------
        match = re.match(r"(\w+)\((.*)\)", expr)
        if match:
            name = match.group(1)
            args = self._split_args(match.group(2))
            return FunctionCallNode(
                name=name,
                args=[self.parse(a) for a in args]
            )

        # ---------------------------
        # Literal
        # ---------------------------
        if expr.isdigit():
            return LiteralNode(expr)

        # ---------------------------
        # Variable fallback
        # ---------------------------
        return VariableNode(expr)

    # ---------------------------
    # Helpers
    # ---------------------------
    def _split_outside_parentheses(self, expr, op):
        depth = 0
        for i in range(len(expr)):
            if expr[i] == "(":
                depth += 1
            elif expr[i] == ")":
                depth -= 1
            elif expr[i] == op and depth == 0:
                return [expr[:i], expr[i+1:]]
        return [expr]

    def _split_args(self, args_str):
        args = []
        depth = 0
        current = ""

        for c in args_str:
            if c == "," and depth == 0:
                args.append(current.strip())
                current = ""
            else:
                if c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                current += c

        if current:
            args.append(current.strip())

        return args