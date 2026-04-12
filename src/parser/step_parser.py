from typing import List
import re

from src.ast.nodes import (
    DataStepNode,
    ProcStepNode,
    TableRef,
    MergeNode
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
    # LOW-LEVEL HELPERS
    # =========================

    def _split_table_refs(self, raw: str) -> List[str]:
        parts = []
        i = 0
        n = len(raw)

        while i < n:
            while i < n and raw[i].isspace():
                i += 1

            if i >= n:
                break

            start = i

            # read table name
            while i < n and (raw[i].isalnum() or raw[i] in "._"):
                i += 1

            if start == i:
                i += 1
                continue

            # allow whitespace between table name and dataset options
            while i < n and raw[i].isspace():
                i += 1

            # attach one parenthesized dataset-option block if present
            if i < n and raw[i] == "(":
                depth = 0
                while i < n:
                    if raw[i] == "(":
                        depth += 1
                    elif raw[i] == ")":
                        depth -= 1
                        if depth == 0:
                            i += 1
                            break
                    i += 1

            parts.append(raw[start:i].strip())

        return parts

    def _extract_parenthesized_content(self, token: str):
        token = token.strip()

        first_paren = token.find("(")
        if first_paren == -1:
            return token.strip(), ""

        name = token[:first_paren].strip()

        depth = 0
        content_chars = []
        started = False

        for ch in token[first_paren:]:
            if ch == "(":
                depth += 1
                if not started:
                    started = True
                    continue
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break

            if started:
                content_chars.append(ch)

        return name, "".join(content_chars).strip()

    def _read_balanced_parentheses(self, text: str, start_idx: int):
        depth = 0
        chars = []
        i = start_idx

        while i < len(text):
            ch = text[i]
            chars.append(ch)

            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return "".join(chars), i

            i += 1

        return "".join(chars), i

    # =========================
    # DATASET OPTIONS PARSER
    # =========================

    def _parse_dataset_options(self, text: str) -> dict:
        options = {}

        _, options_text = self._extract_parenthesized_content(text)
        if not options_text:
            return options

        i = 0
        n = len(options_text)

        while i < n:
            while i < n and options_text[i].isspace():
                i += 1

            if i >= n:
                break

            # read key
            key_start = i
            while i < n and (options_text[i].isalnum() or options_text[i] == "_"):
                i += 1

            key = options_text[key_start:i].strip().lower()

            while i < n and options_text[i].isspace():
                i += 1

            if i >= n or options_text[i] != "=":
                # skip malformed fragment
                while i < n and not options_text[i].isspace():
                    i += 1
                continue

            i += 1  # skip '='

            while i < n and options_text[i].isspace():
                i += 1

            if i >= n:
                options[key] = ""
                break

            # value can be parenthesized or plain token
            if options_text[i] == "(":
                raw_value, end_idx = self._read_balanced_parentheses(options_text, i)
                value = raw_value
                i = end_idx + 1
            else:
                value_start = i
                while i < n and not options_text[i].isspace():
                    i += 1
                value = options_text[value_start:i].strip()

            if key == "rename":
                inner = value.strip()
                if inner.startswith("(") and inner.endswith(")"):
                    inner = inner[1:-1].strip()

                rename_map = {}
                for pair in inner.split():
                    if "=" in pair:
                        left, right = pair.split("=", 1)
                        rename_map[left.strip()] = right.strip()

                options[key] = rename_map

            elif key in ["keep", "drop"]:
                inner = value.strip()
                if inner.startswith("(") and inner.endswith(")"):
                    inner = inner[1:-1].strip()
                options[key] = [v.strip() for v in inner.split() if v.strip()]

            else:
                options[key] = value.strip()

        return options

    # =========================
    # TABLE EXTRACTION
    # =========================

    def _extract_table_refs(self, raw: str):
        table_refs = []
        tokens = self._split_table_refs(raw)

        for token in tokens:
            token = token.strip()
            if not token:
                continue

            name, _ = self._extract_parenthesized_content(token)
            if not name:
                continue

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

        merge_tables: List[TableRef] = []
        by_vars: List[str] = []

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
                ).rstrip(";").strip()

                inputs = self._extract_table_refs(raw_inputs)

                i += 1
                continue

            # --- MERGE ---
            if line.lower().startswith("merge "):
                merge_lines = [line]

                while not line.strip().endswith(";") and i + 1 < len(lines):
                    i += 1
                    line = lines[i].strip()
                    merge_lines.append(line)

                full_merge = " ".join(merge_lines)

                raw_inputs = re.sub(
                    r"^\s*merge\s+",
                    "",
                    full_merge,
                    flags=re.IGNORECASE
                ).rstrip(";").strip()

                inputs = self._extract_table_refs(raw_inputs)
                merge_tables = inputs.copy()

                i += 1
                continue

            # --- BY ---
            if line.lower().startswith("by "):
                by_vars = [v.strip() for v in line[3:].replace(";", "").split()]
                i += 1
                continue

            i += 1

        stmt_parser = SASStatementParser(text)
        statements = stmt_parser.parse()

        if merge_tables:
            statements.insert(
                0,
                MergeNode(
                    tables=merge_tables,
                    by=by_vars,
                    join_type="unknown"
                )
            )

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