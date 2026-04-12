from pathlib import Path


def read_text_file(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def build_prompt(
    sas_file: Path,
    ast_file: Path,
    ir_file: Path,
    ir_design_file: Path,
    sql_guide_file: Path,
    task_prompt_file: Path,
) -> str:
    sas_text = read_text_file(sas_file)
    ast_text = read_text_file(ast_file)
    ir_text = read_text_file(ir_file)
    ir_design_text = read_text_file(ir_design_file)
    sql_guide_text = read_text_file(sql_guide_file)
    task_prompt_text = read_text_file(task_prompt_file)

    prompt = (
        "# SYSTEM CONTEXT\n\n"
        "You are helping generate SQL from SAS using structured intermediate artifacts.\n\n"
        "# ARCHITECTURE NOTES\n\n"
        f"{ir_design_text}\n\n"
        "# SQL GENERATION GUIDE\n\n"
        f"{sql_guide_text}\n\n"
        "# TASK PROMPT\n\n"
        f"{task_prompt_text}\n\n"
        "# ORIGINAL SAS SOURCE\n\n"
        "```sas\n"
        f"{sas_text}\n"
        "```\n\n"
        "# AST JSON\n\n"
        "```json\n"
        f"{ast_text}\n"
        "```\n\n"
        "# IR JSON\n\n"
        "```json\n"
        f"{ir_text}\n"
        "```\n"
    )

    return prompt


def write_prompt(prompt_text: str, output_file: Path) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(prompt_text)


def build_prompt_for_stem(project_root: Path, stem: str) -> Path:
    sas_file = project_root / "examples" / f"{stem}.sas"
    ast_file = project_root / "output" / f"{stem}_ast.json"
    ir_file = project_root / "output" / f"{stem}_ir.json"

    ir_design_file = project_root / "docs" / "IR_DESIGN.md"
    sql_guide_file = project_root / "docs" / "SQL_GENERATION_GUIDE.md"
    task_prompt_file = project_root / "prompts" / "generate_sql.md"

    output_file = project_root / "output" / f"{stem}_prompt.txt"

    prompt_text = build_prompt(
        sas_file=sas_file,
        ast_file=ast_file,
        ir_file=ir_file,
        ir_design_file=ir_design_file,
        sql_guide_file=sql_guide_file,
        task_prompt_file=task_prompt_file,
    )

    write_prompt(prompt_text, output_file)
    return output_file