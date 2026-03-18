import json
from pathlib import Path
from src.parser.sas_splitter import SasSplitter


def read_sas_file(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def block_to_dict(block, step_number):
    return {
        "step": step_number,
        "source_file": block.source_file,
        "step_type": block.step_type,
        "raw_text": block.raw_text
    }


def main():

    sas_folder = Path("examples")

    splitter = SasSplitter()
    all_blocks = []

    # find alle .sas filer
    sas_files = sas_folder.glob("*.sas")

    for sas_file in sas_files:

        print(f"Parsing file: {sas_file}")

        sas_code = read_sas_file(sas_file)

        blocks = splitter.split(sas_code, sas_file.name)

        for i, block in enumerate(blocks, start=1):
            all_blocks.append(block_to_dict(block, i))

    # skriv json
    output_path = Path("output/split_steps.json")
    output_path.parent.mkdir(exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_blocks, f, indent=4)

    print(f"\nOutput skrevet til: {output_path}")


if __name__ == "__main__":
    main()
