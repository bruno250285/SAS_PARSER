from dataclasses import dataclass
from typing import List
import re


@dataclass
class SasStepBlock:
    step_type: str
    raw_text: str
    source_file: str


class SasSplitter:

    DATA_START = re.compile(r"^\s*data\b", re.IGNORECASE)
    PROC_START = re.compile(r"^\s*proc\b", re.IGNORECASE)

    RUN = re.compile(r"^\s*run\s*;\s*$", re.IGNORECASE)
    QUIT = re.compile(r"^\s*quit\s*;\s*$", re.IGNORECASE)

    def split(self, sas_code: str, source_file: str) -> List[SasStepBlock]:

        statements = re.split(r";\s*", sas_code)

        blocks: List[SasStepBlock] = []
        current_lines = []
        current_type = None

        for stmt in statements:

            stmt = stmt.strip()
            if not stmt:
                continue

            line = stmt + ";"

            if current_type is None:

                if self.DATA_START.match(line):
                    current_type = "DATA"
                    current_lines = [line]
                    continue

                if self.PROC_START.match(line):
                    current_type = "PROC"
                    current_lines = [line]
                    continue

            else:

                current_lines.append(line)

                if current_type == "DATA" and "run;" in line.lower():
                    blocks.append(
                        SasStepBlock(
                            step_type="DATA",
                            raw_text="\n".join(current_lines),
                            source_file=source_file
                        )
                    )
                    current_lines = []
                    current_type = None
                    continue

                if current_type == "PROC" and ("run;" in line.lower() or "quit;" in line.lower()):
                    blocks.append(
                        SasStepBlock(
                            step_type="PROC",
                            raw_text="\n".join(current_lines),
                            source_file=source_file
                        )
                    )
                    current_lines = []
                    current_type = None

        return blocks
