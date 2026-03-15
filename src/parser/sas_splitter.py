import regex as re
from typing import List, Dict

DATA_STEP_PATTERN = re.compile(
    r"\bdata\b.*?\brun\s*;",
    re.IGNORECASE | re.DOTALL
)

PROC_SQL_PATTERN = re.compile(
    r"\bproc\s+sql\s*;.*?\bquit\s*;",
    re.IGNORECASE | re.DOTALL
)


def split_sas_steps(code: str) -> List[Dict]:

    steps = []

    for match in DATA_STEP_PATTERN.finditer(code):
        steps.append({
            "type": "data_step",
            "code": match.group(0)
        })

    for match in PROC_SQL_PATTERN.finditer(code):
        steps.append({
            "type": "proc_sql",
            "code": match.group(0)
        })

    return steps
