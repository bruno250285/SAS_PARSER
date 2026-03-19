from dataclasses import dataclass, asdict
from typing import List, Any


# --- Base AST node ---
class AstNode:
    def to_dict(self) -> dict:
        raise NotImplementedError(f"{self.__class__.__name__} must implement to_dict()")


# --- Base class for statements ---
class StatementNode(AstNode):
    pass


# --- Assignment ---
@dataclass
class AssignmentNode(StatementNode):
    target: str
    expression: str

    def to_dict(self) -> dict:
        return {
            "type": "assignment",
            "target": self.target,
            "expression": self.expression
        }


# --- DATA step ---
@dataclass
class DataStepNode(AstNode):
    output_tables: List[str]
    input_tables: List[str]
    statements: List[StatementNode]

    def to_dict(self) -> dict:
        return {
            "type": "data_step",
            "output_tables": self.output_tables,
            "input_tables": self.input_tables,
            "statements": [stmt.to_dict() for stmt in self.statements]
        }


# --- PROC step ---
@dataclass
class ProcStepNode(AstNode):
    proc_name: str
    body: str

    def to_dict(self) -> dict:
        return {
            "type": "proc_step",
            "proc_name": self.proc_name,
            "body": self.body
        }


# --- Helper: serialize whole AST ---
def ast_to_dict(ast_nodes):
    return [node.to_dict() for node in ast_nodes]