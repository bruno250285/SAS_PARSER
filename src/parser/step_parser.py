from typing import List

from src.ir.nodes import (
    DataStepNode,
    ProcStepNode,
    AssignmentNode
)

from src.parser.sas_splitter import SasStepBlock
from src.parser.patterns import (
    DATA_START,
    SET_SOURCE,
    PROC_START,
    ASSIGNMENT
)


class StepParser:

    def parse(self, steps: List[SasStepBlock]):

        ast_nodes = []

        for step in steps:

            if step.step_type == "DATASTEP":
                node = self.parse_data_step(step.raw_text)
                ast_nodes.append(node)

            elif step.step_type == "PROC":
                node = self.parse_proc_step(step.raw_text)
                ast_nodes.append(node)

        return ast_nodes

    def parse_data_step(self, text: str):

        outputs = []
        inputs = []
        statements = []

        for line in text.splitlines():

            line = line.strip()

            if not line:
                continue

            # --- DATA outputs ---
            m = DATA_START.match(line)
            if m:
                outputs = m.group(1).split()
                continue

            # --- SET inputs ---
            m = SET_SOURCE.match(line)
            if m:
                inputs = m.group(1).split()
                continue

            # --- Assignment ---
            m = ASSIGNMENT.match(line)
            if m:
                statements.append(
                    AssignmentNode(
                        target=m.group(1),
                        expression=m.group(2).strip()
                    )
                )

        return DataStepNode(
            output_tables=outputs,
            input_tables=inputs,
            statements=statements
        )

    def parse_proc_step(self, text: str):

        proc_name = "UNKNOWN"

        for line in text.splitlines():

            line = line.strip()

            if not line:
                continue

            m = PROC_START.match(line)
            if m:
                proc_name = m.group(1)
                break

        return ProcStepNode(
            proc_name=proc_name,
            body=text
        )