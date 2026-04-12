import json
from dataclasses import asdict, is_dataclass
from pathlib import Path


def ir_to_dict(ir_obj):
    if isinstance(ir_obj, list):
        return [ir_to_dict(item) for item in ir_obj]

    if not is_dataclass(ir_obj):
        raise TypeError(f"Expected dataclass instance, got {type(ir_obj).__name__}")

    return asdict(ir_obj)


def save_ir(ir_obj, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as f:
        json.dump(ir_to_dict(ir_obj), f, indent=2, ensure_ascii=False)