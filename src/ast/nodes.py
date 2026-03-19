# ast/nodes.py

from dataclasses import dataclass, field
from typing import List, Any


# --- Base AST node ---
class AstNode:
    def to_dict(self) -> dict:
        raise NotImplementedError(f"{self.__class__.__name__} must implement to_dict()")


# --- Base class for statements ---
class StatementNode(AstNode):
    pass


# =========================
# EXPRESSIONS (NYT)
# =========================

class ExpressionNode(AstNode):
    pass


@dataclass
class LiteralNode(ExpressionNode):
    value: str

    def to_dict(self):
        return {
            "type": "literal",
            "value": self.value
        }


@dataclass
class VariableNode(ExpressionNode):
    name: str

    def to_dict(self):
        return {
            "type": "variable",
            "name": self.name
        }


@dataclass
class BinaryOpNode(ExpressionNode):
    left: ExpressionNode
    op: str
    right: ExpressionNode

    def to_dict(self):
        return {
            "type": "binary_op",
            "left": self.left.to_dict(),
            "op": self.op,
            "right": self.right.to_dict()
        }


@dataclass
class FunctionCallNode(ExpressionNode):
    name: str
    args: List[ExpressionNode]

    def to_dict(self):
        return {
            "type": "function_call",
            "name": self.name,
            "args": [a.to_dict() for a in self.args]
        }


# =========================
# STATEMENTS
# =========================

@dataclass
class AssignmentNode(StatementNode):
    target: str
    expression: Any   # 👈 OPDATERET (var tidligere str)

    def to_dict(self) -> dict:
        if hasattr(self.expression, "to_dict"):
            expr = self.expression.to_dict()
        else:
            expr = self.expression

        return {
            "type": "assignment",
            "target": self.target,
            "expression": expr
        }


@dataclass
class OutputNode(StatementNode):
    def to_dict(self) -> dict:
        return {
            "type": "output"
        }


@dataclass
class IfNode(StatementNode):
    condition: str
    body: List[StatementNode] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "type": "if",
            "condition": self.condition,
            "body": [stmt.to_dict() for stmt in self.body]
        }


@dataclass
class LoopNode(StatementNode):
    variable: str
    start: str
    end: str
    body: List[StatementNode] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "type": "loop",
            "variable": self.variable,
            "start": self.start,
            "end": self.end,
            "body": [stmt.to_dict() for stmt in self.body]
        }


# =========================
# STEPS
# =========================

@dataclass
class DataStepNode(AstNode):
    source_file: str
    output_tables: List[str]
    input_tables: List[str]
    statements: List[StatementNode]

    def to_dict(self) -> dict:
        return {
            "source_file": self.source_file,
            "type": "data_step",
            "output_tables": self.output_tables,
            "input_tables": self.input_tables,
            "statements": [stmt.to_dict() for stmt in self.statements]
        }


@dataclass
class ProcStepNode(AstNode):
    source_file: str
    proc_name: str
    body: str

    def to_dict(self) -> dict:
        return {
            "source_file": self.source_file,
            "type": "proc_step",
            "proc_name": self.proc_name,
            "body": self.body
        }


# --- Helper ---
def ast_to_dict(ast_nodes):
    return [node.to_dict() for node in ast_nodes]