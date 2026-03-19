import json
from pathlib import Path

from src.parser.sas_splitter import SasSplitter
from src.parser.step_parser import StepParser
from src.ir.nodes import ast_to_dict


def read_sas_file(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def main():

    sas_folder = Path("examples")

    splitter = SasSplitter()
    parser = StepParser()

    all_ast = []

    sas_files = sas_folder.glob("*.sas")

    for sas_file in sas_files:

        print(f"\nParsing file: {sas_file}")

        sas_code = read_sas_file(sas_file)

        # 1. Split
        blocks = splitter.split(sas_code, sas_file.name)
        print(f"Found {len(blocks)} blocks")

        # 2. Parse
        ast_nodes = parser.parse(blocks)
        print(f"Generated {len(ast_nodes)} AST nodes")

        # 3. Convert to dict (FIX)
        all_ast.extend(ast_to_dict(ast_nodes))

    # skriv json
    output_path = Path("output/sas_ast.json")
    output_path.parent.mkdir(exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_ast, f, indent=2)

    print(f"\n✅ Output skrevet til: {output_path}")


if __name__ == "__main__":
    main()