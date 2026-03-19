import json
from pathlib import Path

from src.parser.sas_splitter import SasSplitter
from src.parser.step_parser import StepParser
from src.ir.nodes import ast_to_dict


def read_sas_file(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


# --- helper: skriv split output ---
def write_split_output(blocks, output_path: Path):
    data = [
        {
            "step_type": b.step_type,
            "raw_text": b.raw_text,
            "source_file": b.source_file
        }
        for b in blocks
    ]

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# --- NEW: debug helper ---
def debug_print_blocks(blocks):
    for i, b in enumerate(blocks):
        print(f"\n--- Block {i+1} ({b.step_type}) ---")
        print(b.raw_text[:200], "...")


def main():

    sas_folder = Path("examples")

    splitter = SasSplitter()
    parser = StepParser()

    all_ast = []

    sas_files = list(sas_folder.glob("*.sas"))

    if not sas_files:
        print("⚠️ No SAS files found in 'examples' folder")
        return

    for sas_file in sas_files:

        print(f"\n📄 Parsing file: {sas_file}")

        sas_code = read_sas_file(sas_file)

        # ---------------------------
        # 1. Split
        # ---------------------------
        blocks = splitter.split(sas_code, sas_file.name)
        print(f"🔹 Found {len(blocks)} blocks")

        # debug (kan slås fra)
        # debug_print_blocks(blocks)

        # skriv split output
        split_output_path = Path(f"output/{sas_file.stem}_split.json")
        split_output_path.parent.mkdir(exist_ok=True)

        write_split_output(blocks, split_output_path)
        print(f"💾 Split output skrevet til: {split_output_path}")

        # ---------------------------
        # 2. Parse (HER bruges din nye statement parser indirekte)
        # ---------------------------
        ast_nodes = parser.parse(blocks)
        print(f"🔹 Generated {len(ast_nodes)} AST nodes")

        # ---------------------------
        # 3. Convert to dict
        # ---------------------------
        ast_dict = ast_to_dict(ast_nodes)
        all_ast.extend(ast_dict)

        # skriv per-fil AST (NEW – meget nyttigt)
        file_output_path = Path(f"output/{sas_file.stem}_ast.json")
        with open(file_output_path, "w", encoding="utf-8") as f:
            json.dump(ast_dict, f, indent=2)

        print(f"💾 File AST skrevet til: {file_output_path}")

    # ---------------------------
    # 4. samlet AST
    # ---------------------------
    output_path = Path("output/sas_ast.json")
    output_path.parent.mkdir(exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_ast, f, indent=2)

    print(f"\n✅ Samlet AST output skrevet til: {output_path}")


if __name__ == "__main__":
    main()