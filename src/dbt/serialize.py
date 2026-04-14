import json
from dataclasses import fields, is_dataclass
from pathlib import Path


def _to_dict(obj):
    if isinstance(obj, list):
        return [_to_dict(item) for item in obj]

    if isinstance(obj, dict):
        return {key: _to_dict(value) for key, value in obj.items()}

    if is_dataclass(obj):
        data = {}
        for field in fields(obj):
            data[field.name] = _to_dict(getattr(obj, field.name))

        full_name = getattr(obj, "full_name", None)
        if callable(full_name):
            data["full_name"] = full_name()
        elif isinstance(full_name, str):
            data["full_name"] = full_name

        return data

    return obj


def plan_to_dict(plan_obj):
    return _to_dict(plan_obj)


def save_dbt_plan(plan_obj, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as f:
        json.dump(plan_to_dict(plan_obj), f, indent=2, ensure_ascii=False)