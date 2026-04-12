from pathlib import Path
from src.llm.prompt_builder import build_prompt_for_stem


def main():
    project_root = Path(".")
    stem = "merge_left"  # skift til navnet på en rigtig .sas fil uden endelse

    output_file = build_prompt_for_stem(project_root, stem)
    print(f"Prompt written to: {output_file}")


if __name__ == "__main__":
    main()