import json
from dataclasses import asdict, is_dataclass
from pathlib import Path


def plan_to_dict(plan_obj):
    if isinstance(plan_obj, list):
        return [plan_to_dict(item) for item in plan_obj]

    if not is_dataclass(plan_obj):
        raise TypeError(f"Expected dataclass instance, got {type(plan_obj).__name__}")

    return asdict(plan_obj)


def save_dbt_plan(plan_obj, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as f:
        json.dump(plan_to_dict(plan_obj), f, indent=2, ensure_ascii=False)