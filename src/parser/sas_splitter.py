from dataclasses import dataclass
from typing import List
import re

@dataclass
class SasStepBlock:
    step_type: str   # DATA eller PROC
    raw_text: str
    source_file: str


class SasSplitter:

    DATA_START = re.compile(r"^\s*data\b", re.IGNORECASE)
    PROC_START = re.compile(r"^\s*proc\b", re.IGNORECASE)

    RUN = re.compile(r"^\s*run\s*;\s*$", re.IGNORECASE)
    QUIT = re.compile(r"^\s*quit\s*;\s*$", re.IGNORECASE)

    def split(self, sas_code: str, source_file: str) -> List[SasStepBlock]:

        lines = sas_code.splitlines()

        blocks: List[SasStepBlock] = []
        current_lines = []
        current_type = None

        for line in lines:

            # hvis vi ikke er inde i et step endnu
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

                # DATA step slutter altid ved RUN;
                if current_type == "DATA" and self.RUN.match(line):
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

                # PROC step kan slutte ved RUN eller QUIT
                if current_type == "PROC" and (self.RUN.match(line) or self.QUIT.match(line)):
                    blocks.append(
                        SasStepBlock(
                            step_type="PROC",
                            raw_text="\n".join(current_lines),
                            source_file=source_file
                        )
                    )
                    current_lines = []
                    current_type = None
                    continue

        return blocks
