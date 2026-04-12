from dataclasses import dataclass, field
from typing import List, Any, Optional


class AstNode:
    def to_dict(self) -> dict:
        raise NotImplementedError


class StatementNode(AstNode):
    pass


# =========================
# EXPRESSIONS
# =========================

class ExpressionNode(AstNode):
    pass


@dataclass
class LiteralNode(ExpressionNode):
    value: str

    def to_dict(self):
        return {"type": "literal", "value": self.value}


@dataclass
class VariableNode(ExpressionNode):
    name: str

    def to_dict(self):
        return {"type": "variable", "name": self.name}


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
# TABLE REF
# =========================

@dataclass
class TableRef:
    name: str
    options: dict = field(default_factory=dict)

    def to_dict(self):
        return {
            "name": self.name,
            "options": self.options
        }


# =========================
# STATEMENTS
# =========================

@dataclass
class AssignmentNode(StatementNode):
    target: str
    expression: ExpressionNode

    def to_dict(self):
        return {
            "type": "assignment",
            "target": self.target,
            "expression": self.expression.to_dict()
        }


@dataclass
class OutputNode(StatementNode):
    def to_dict(self):
        return {"type": "output"}


@dataclass
class DeleteNode(StatementNode):
    def to_dict(self):
        return {"type": "delete"}


@dataclass
class DropNode(StatementNode):
    variables: List[str]

    def to_dict(self):
        return {"type": "drop", "variables": self.variables}


@dataclass
class SubsettingIfNode(StatementNode):
    condition: str

    def to_dict(self):
        return {
            "type": "subsetting_if",
            "condition": self.condition
        }


@dataclass
class IncrementNode(StatementNode):
    target: str
    value: str

    def to_dict(self):
        return {"type": "increment", "target": self.target, "value": self.value}


@dataclass
class RetainNode(StatementNode):
    variables: List[str]

    def to_dict(self):
        return {"type": "retain", "variables": self.variables}


@dataclass
class ByNode(StatementNode):
    variables: List[str]

    def to_dict(self):
        return {"type": "by", "variables": self.variables}


@dataclass
class IfNode(StatementNode):
    condition: str
    body: List[StatementNode] = field(default_factory=list)
    else_body: Optional[List[StatementNode]] = None

    def to_dict(self):
        data = {
            "type": "if",
            "condition": self.condition,
            "body": [s.to_dict() for s in self.body]
        }
        if self.else_body:
            data["else_body"] = [s.to_dict() for s in self.else_body]
        return data


@dataclass
class LoopNode(StatementNode):
    variable: str
    start: str
    end: str
    body: List[StatementNode] = field(default_factory=list)

    def to_dict(self):
        return {
            "type": "loop",
            "variable": self.variable,
            "start": self.start,
            "end": self.end,
            "body": [s.to_dict() for s in self.body]
        }


# =========================
# MERGE NODE
# =========================

@dataclass
class MergeNode(StatementNode):
    tables: List[TableRef]
    by: List[str]
    join_type: str = "unknown"

    def to_dict(self):
        return {
            "type": "merge",
            "tables": [t.to_dict() for t in self.tables],
            "by": self.by,
            "join_type": self.join_type
        }


# =========================
# STEPS
# =========================

@dataclass
class DataStepNode(AstNode):
    source_file: str
    output_tables: List[TableRef]
    input_tables: List[TableRef]
    statements: List[StatementNode]

    def to_dict(self):
        return {
            "source_file": self.source_file,
            "type": "data_step",
            "output_tables": [t.to_dict() for t in self.output_tables],
            "input_tables": [t.to_dict() for t in self.input_tables],
            "statements": [s.to_dict() for s in self.statements]
        }


@dataclass
class ProcStepNode(AstNode):
    source_file: str
    proc_name: str
    body: str

    def to_dict(self):
        return {
            "source_file": self.source_file,
            "type": "proc_step",
            "proc_name": self.proc_name,
            "body": self.body
        }


def ast_to_dict(ast_nodes):
    return [n.to_dict() for n in ast_nodes]