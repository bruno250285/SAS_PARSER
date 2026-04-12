import json
from pathlib import Path

from src.parser.sas_splitter import SasSplitter
from src.parser.step_parser import StepParser
from src.ast.nodes import ast_to_dict, DataStepNode
from src.enrichment.merge_transformer import enrich_merge_nodes
from src.transform.ast_to_ir import ast_to_ir
from src.ir.serialize import save_ir
from src.generator.ir_to_sql import ir_list_to_sql
from src.dbt.ast_to_dbt_plan import ast_to_dbt_plan
from src.dbt.serialize import save_dbt_plan


def read_sas_file(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_json(data, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def write_text(text: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(text)


def write_split_output(blocks, output_path: Path) -> None:
    data = [
        {
            "step_type": b.step_type,
            "raw_text": b.raw_text,
            "source_file": b.source_file,
        }
        for b in blocks
    ]
    write_json(data, output_path)


def debug_print_blocks(blocks) -> None:
    for i, b in enumerate(blocks, start=1):
        print(f"\n--- Block {i} ({b.step_type}) ---")
        print(b.raw_text[:200], "...")


def main() -> None:
    sas_folder = Path("examples")
    output_folder = Path("output")
    output_folder.mkdir(parents=True, exist_ok=True)

    splitter = SasSplitter()
    parser = StepParser()

    all_ast_dicts = []
    all_ir_nodes = []
    all_sql_statements = []
    all_dbt_plan_dicts = []

    sas_files = sorted(sas_folder.glob("*.sas"))

    if not sas_files:
        print("⚠️ No SAS files found in 'examples' folder")
        return

    for sas_file in sas_files:
        print(f"\n📄 Parsing file: {sas_file}")

        sas_code = read_sas_file(sas_file)

        # 1. Split SAS into step blocks
        blocks = splitter.split(sas_code, sas_file.name)
        print(f"🔹 Found {len(blocks)} blocks")

        split_output_path = output_folder / f"{sas_file.stem}_split.json"
        write_split_output(blocks, split_output_path)
        print(f"💾 Split output skrevet til: {split_output_path}")

        # 2. Parse blocks into AST nodes
        ast_nodes = parser.parse(blocks)
        print(f"🔹 Generated {len(ast_nodes)} AST nodes")

        # 3. Enrich merge semantics on DATA steps
        for node in ast_nodes:
            if isinstance(node, DataStepNode):
                enrich_merge_nodes(node)

        # 4. Save AST for this file
        ast_dict = ast_to_dict(ast_nodes)
        all_ast_dicts.extend(ast_dict)

        ast_output_path = output_folder / f"{sas_file.stem}_ast.json"
        write_json(ast_dict, ast_output_path)
        print(f"💾 AST skrevet til: {ast_output_path}")

        # 5. Transform AST -> IR
        ir_nodes = ast_to_ir(ast_nodes)
        all_ir_nodes.extend(ir_nodes)
        print(f"🔹 Generated {len(ir_nodes)} IR nodes")

        # 6. Save IR for this file
        ir_output_path = output_folder / f"{sas_file.stem}_ir.json"
        save_ir(ir_nodes, ir_output_path)
        print(f"💾 IR skrevet til: {ir_output_path}")

        # 7. Build dbt plan from AST
        dbt_plan = ast_to_dbt_plan(ast_nodes)
        dbt_plan_output_path = output_folder / f"{sas_file.stem}_dbt_plan.json"
        save_dbt_plan(dbt_plan, dbt_plan_output_path)
        print(f"💾 dbt plan skrevet til: {dbt_plan_output_path}")

        # Keep combined dbt plan output as plain dicts for one shared file
        all_dbt_plan_dicts.append(
            {
                "source_file": sas_file.name,
                "plan": {
                    "nodes": [
                        {
                            "step_index": node.step_index,
                            "output_table": {
                                "libname": node.output_table.libname,
                                "name": node.output_table.name,
                                "full_name": node.output_table.full_name,
                            },
                            "input_tables": [
                                {
                                    "libname": ref.libname,
                                    "name": ref.name,
                                    "full_name": ref.full_name,
                                }
                                for ref in node.input_tables
                            ],
                            "materialization": node.materialization,
                        }
                        for node in dbt_plan.nodes
                    ]
                },
            }
        )

        # 8. Generate SQL from IR
        sql_statements = ir_list_to_sql(ir_nodes)
        all_sql_statements.extend(sql_statements)

        sql_output_path = output_folder / f"{sas_file.stem}.sql"
        write_text("\n\n".join(sql_statements), sql_output_path)
        print(f"💾 SQL skrevet til: {sql_output_path}")

    # 9. Save combined AST
    combined_ast_output = output_folder / "sas_ast.json"
    write_json(all_ast_dicts, combined_ast_output)
    print(f"\n💾 Samlet AST skrevet til: {combined_ast_output}")

    # 10. Save combined IR
    combined_ir_output = output_folder / "sas_ir.json"
    save_ir(all_ir_nodes, combined_ir_output)
    print(f"💾 Samlet IR skrevet til: {combined_ir_output}")

    # 11. Save combined dbt plan
    combined_dbt_plan_output = output_folder / "sas_dbt_plan.json"
    write_json(all_dbt_plan_dicts, combined_dbt_plan_output)
    print(f"💾 Samlet dbt plan skrevet til: {combined_dbt_plan_output}")

    # 12. Save combined SQL
    combined_sql_output = output_folder / "all.sql"
    write_text("\n\n".join(all_sql_statements), combined_sql_output)
    print(f"💾 Samlet SQL skrevet til: {combined_sql_output}")

    print("\n✅ Færdig: split, AST, IR, dbt plan og SQL genereret")


if __name__ == "__main__":
    main()