from __future__ import annotations

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

try:
    from dsl_pipeline.dsl.interpreter import execute_rules
    from dsl_pipeline.dsl.parser import RULES_PATH, parse_dsl, read_rules
    from dsl_pipeline.reports.evaluator import evaluate_all
    from dsl_pipeline.reports.result import generate_report
    from dsl_pipeline.treesitter.extractor import extract_info
    from dsl_pipeline.treesitter.parser import parse_source, read_source
except ModuleNotFoundError:
    from dsl.interpreter import execute_rules
    from dsl.parser import RULES_PATH, parse_dsl, read_rules
    from reports.evaluator import evaluate_all
    from reports.result import generate_report
    from treesitter.extractor import extract_info
    from treesitter.parser import parse_source, read_source


def _resolve_file_path(file_path: str | Path) -> Path:
    candidate = Path(file_path)
    if candidate.exists():
        return candidate

    alt_from_base = BASE_DIR / candidate
    if alt_from_base.exists():
        return alt_from_base

    alt_from_parent = BASE_DIR.parent / candidate
    if alt_from_parent.exists():
        return alt_from_parent

    raise FileNotFoundError(f"File tidak ditemukan: {file_path}")


def run_pipeline(py_path: str | Path, dsl_path: str | Path) -> list[dict]:
    resolved_py = _resolve_file_path(py_path)
    resolved_dsl = _resolve_file_path(dsl_path)

    # 1. Parse Python
    source = read_source(resolved_py)
    cst = parse_source(source)

    # 2. Extract information
    program_info = extract_info(cst, source)

    # 3. Read and parse DSL
    dsl_code = read_rules(str(resolved_dsl))
    dsl_tree = parse_dsl(dsl_code)

    # 4. Interpret and evaluate
    rules = execute_rules(dsl_tree)
    results = evaluate_all(rules, program_info)

    # 5. Generate report
    generate_report(results)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pipeline Static Code Analysis: Tree-sitter + Lark DSL"
    )
    parser.add_argument(
        "py_file",
        nargs="?",
        default="order_management.py",
        help="Path file sumber Python (.py)",
    )
    parser.add_argument(
        "dsl_file",
        nargs="?",
        default=str(RULES_PATH),
        help="Path file aturan DSL (.dsl)",
    )
    args = parser.parse_args()
    run_pipeline(args.py_file, args.dsl_file)


if __name__ == "__main__":
    main()