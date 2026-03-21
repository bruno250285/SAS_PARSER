from typing import List
import re

from src.ir.nodes import (
    DataStepNode,
    ProcStepNode,
    TableRef
)

from src.parser.sas_splitter import SasStepBlock
from src.parser.patterns import (
    DATA_START,
    PROC_START
)

from src.parser.statement_parser import SASStatementParser


class StepParser:

    def parse(self, steps: List[SasStepBlock]):

        ast_nodes = []

        for step in steps:

            if step.step_type == "DATASTEP":
                node = self.parse_data_step(step)
                ast_nodes.append(node)

            elif step.step_type == "PROC":
                node = self.parse_proc_step(step)
                ast_nodes.append(node)

            else:
                print(f"⚠️ Unknown step type: {step.step_type}")

        return ast_nodes

    # =========================
    # DATASET OPTIONS PARSER
    # =========================

    def _parse_dataset_options(self, text: str) -> dict:
        options = {}

        matches = re.findall(r"\((.*?)\)", text)

        for match in matches:
            key_match = re.match(r"(\w+)\s*=\s*(.+)", match)
            if not key_match:
                continue

            key = key_match.group(1).lower()
            value = key_match.group(2).strip()

            # --- RENAME ---
            if key == "rename":
                rename_map = {}
                pairs = value.split()

                for pair in pairs:
                    if "=" in pair:
                        left, right = pair.split("=", 1)
                        rename_map[left.strip()] = right.strip()

                options[key] = rename_map

            # --- KEEP / DROP ---
            elif key in ["keep", "drop"]:
                options[key] = [v.strip() for v in value.split()]

            # --- fallback ---
            else:
                options[key] = value

        return options

    # =========================
    # TABLE EXTRACTION (ROBUST)
    # =========================

    def _extract_table_refs(self, raw: str):
        table_refs = []

        tokens = re.findall(r"\w+(?:\.\w+)?\s*(?:\([^)]*\))?", raw)

        for token in tokens:
            token = token.strip()

            # navn (fx lib.table)
            name_match = re.match(r"^(\w+(?:\.\w+)?)", token)
            if not name_match:
                continue

            name = name_match.group(1)

            options = self._parse_dataset_options(token)

            table_refs.append(TableRef(name=name, options=options))

        return table_refs

    # =========================
    # DATA STEP
    # =========================

    def parse_data_step(self, step: SasStepBlock):

        text = step.raw_text

        outputs: List[TableRef] = []
        inputs: List[TableRef] = []

        lines = text.splitlines()
        i = 0

        while i < len(lines):

            line = lines[i].strip()

            if not line:
                i += 1
                continue

            # --- DATA ---
            m = DATA_START.match(line)
            if m:
                raw_outputs = m.group(1)
                outputs = self._extract_table_refs(raw_outputs)
                i += 1
                continue

            # --- SET ---
            if line.lower().startswith("set "):

                set_lines = [line]

                while not line.strip().endswith(";") and i + 1 < len(lines):
                    i += 1
                    line = lines[i].strip()
                    set_lines.append(line)

                full_set = " ".join(set_lines)

                raw_inputs = re.sub(
                    r"^\s*set\s+",
                    "",
                    full_set,
                    flags=re.IGNORECASE
                )

                inputs = self._extract_table_refs(raw_inputs)

                i += 1
                continue

            i += 1

        # --- statements ---
        stmt_parser = SASStatementParser(text)
        statements = stmt_parser.parse()

        return DataStepNode(
            source_file=step.source_file,
            output_tables=outputs,
            input_tables=inputs,
            statements=statements
        )

    # =========================
    # PROC STEP
    # =========================

    def parse_proc_step(self, step: SasStepBlock):

        text = step.raw_text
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
            source_file=step.source_file,
            proc_name=proc_name,
            body=text
        )